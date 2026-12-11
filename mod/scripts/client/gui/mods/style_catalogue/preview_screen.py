# -*- coding: utf-8 -*-
"""
Preview screen - shows a clicked style on the game's own style preview
screen and collects the details the game puts in its style tooltip
(concealment bonus, characteristics, suitable and dressed vehicles).
"""
from __future__ import print_function

import BigWorld

_ICONS = 'customization/'
_MAX_VEHICLE_NAMES = 14

# The breadcrumb over the preview screen says "Style Preview". While the
# screen is ours it says the mod's name instead.
_TITLE = u'Style Catalogue'
_orig_navigation_description = None

_active_style_id = None
_last_style_id = None

# The screen loads a moment after it is asked for, and one preview can
# replace another, so "closed" means: not seen for a few checks in a row.
_OPEN_GRACE = 1.5
_WATCH_STEP = 0.3
_WATCH_MISSES = 2
_opened_at = 0.0
_watch_id = None
_misses = 0


def _log(msg):
    BigWorld.logInfo('StyleCatalogue', msg, '')


def _u(value):
    if value is None:
        return u''
    if isinstance(value, unicode):
        return value
    if isinstance(value, str):
        return value.decode('utf-8', 'replace')
    return unicode(value)


def _items():
    from helpers import dependency
    from skeletons.gui.shared import IItemsCache
    return dependency.instance(IItemsCache).items


def _hangar_vehicle():
    try:
        from CurrentVehicle import g_currentVehicle
        if g_currentVehicle.isPresent():
            return g_currentVehicle.item
    except Exception as e:
        _log('Hangar vehicle lookup failed: %s' % e)
    return None


def get_style_item(style_id):
    from items.vehicles import g_cache
    desc = g_cache.customization20().styles.get(style_id)
    if desc is None:
        return None
    return _items().getItemByCD(desc.compactDescr)


def _pick_vehicle(style):
    """The hangar vehicle when the style fits it, else an owned one, else any."""
    current = _hangar_vehicle()
    if current is not None and style.mayInstall(current):
        return current
    try:
        from gui.shared.utils.requesters import REQ_CRITERIA
        owned = [v for v in _items().getVehicles(REQ_CRITERIA.INVENTORY).itervalues()
                 if style.mayInstall(v)]
        if owned:
            owned.sort(key=lambda v: (-v.level, v.shortUserName))
            return owned[0]
    except Exception as e:
        _log('Owned vehicle lookup failed: %s' % e)
    from gui.Scaleform.daapi.view.lobby.storage.storage_helpers import getVehicleCDForStyle
    return _items().getItemByCD(getVehicleCDForStyle(style))


# -- Details -----------------------------------------------------------------

def _bonus(style, vehicle):
    from helpers import dependency
    from helpers.i18n import makeString as _ms
    from gui.Scaleform.locale.VEHICLE_CUSTOMIZATION import VEHICLE_CUSTOMIZATION
    from gui.shared.gui_items import GUI_ITEM_TYPE
    from items.components.c11n_constants import SeasonType
    from skeletons.gui.customization import ICustomizationService
    service = dependency.instance(ICustomizationService)
    vehicle_cd = vehicle.descriptor.makeCompactDescr()
    for season in SeasonType.COMMON_SEASONS:
        hull = style.getOutfit(season, vehicleCD=vehicle_cd).hull
        camo_cd = hull.slotFor(GUI_ITEM_TYPE.CAMOUFLAGE).getItemCD()
        if not camo_cd:
            continue
        camo = service.getItemByCD(camo_cd)
        if camo is not None and camo.bonus:
            return {
                'value': u'+' + _u(camo.bonus.getFormattedValue(vehicle)),
                'text': _u(_ms(VEHICLE_CUSTOMIZATION.BONUS_STYLE)),
            }
    return None


def _characteristics(style, vehicle):
    from gui.impl import backport
    from gui.impl.gen import R
    from items.components.c11n_constants import CustomizationDisplayType
    texts = R.strings.vehicle_customization.customization.tooltip.characteristics
    rows = []

    def add(icon, res_id):
        rows.append({'icon': icon, 'text': _u(backport.text(res_id))})

    if style.hasBattleEffect:
        add(_ICONS + 'special_effect.png', texts.specialEffect())
    if style.isAllSeason():
        add(_ICONS + 'items_popover/all16x16.png', texts.map.all())
    elif style.isSummer():
        add(_ICONS + 'items_popover/summer16x16.png', texts.map.summer())
    elif style.isWinter():
        add(_ICONS + 'items_popover/winter16x16.png', texts.map.winter())
    elif style.isDesert():
        add(_ICONS + 'items_popover/desert16x16.png', texts.map.desert())

    display_type = style.customizationDisplayType()
    if display_type == CustomizationDisplayType.HISTORICAL:
        add(_ICONS + 'style_info/historical.png', texts.historicity.historical())
    elif display_type == CustomizationDisplayType.NON_HISTORICAL:
        add(_ICONS + 'style_info/nonhistorical.png', texts.historicity.nonHistorical())
    else:
        add(_ICONS + 'style_info/fantastical.png', texts.historicity.fantastical())

    if style.isRentable:
        add(_ICONS + 'style_info/rentable.png', texts.rentable())

    if style.isEditable:
        if not style.canBeEditedForVehicle(vehicle.intCD):
            add(_ICONS + 'editable_small_disable.png', texts.collapsible.mutableWithDecal())
        elif style.isEditedForVehicle(vehicle.intCD):
            add(_ICONS + 'edited_small.png', texts.collapsible.modified())
        else:
            add(_ICONS + 'editable_small.png', texts.collapsible.mutable())
    else:
        # The game draws this row's icon inside its Flash tooltip and has no
        # image file for it: the greyed-out "adjustable" icon stands in.
        add(_ICONS + 'editable_small_disable.png', texts.collapsible.unmutable())
        rows[-1]['tip'] = u'Non-adjustable: this style cannot be changed'
    return rows


def _vehicle_names(vehicle_cds, current, mark_current):
    from helpers.i18n import makeString as _ms
    from gui.Scaleform.locale.VEHICLE_CUSTOMIZATION import VEHICLE_CUSTOMIZATION
    items = _items()
    names = []
    cds = set(vehicle_cds)
    if current is not None and current.intCD in cds:
        cds.discard(current.intCD)
        name = _u(current.shortUserName)
        if mark_current:
            name += _u(_ms(VEHICLE_CUSTOMIZATION.CUSTOMIZATION_LIMITED_CURRENT_VEHICLE))
        names.append(name)
    rest = []
    for cd in cds:
        try:
            rest.append(_u(items.getItemByCD(cd).shortUserName))
        except Exception:
            pass
    names.extend(sorted(rest))
    extra = len(names) - _MAX_VEHICLE_NAMES
    if extra > 0:
        names = names[:_MAX_VEHICLE_NAMES] + [u'+%d' % extra]
    return u', '.join(names)


def _local(key, fallback):
    from helpers.i18n import makeString as _ms
    text = _u(_ms(key))
    if not text or text.startswith(u'#'):
        return _u(fallback)
    return text


def _suitable(style, current):
    """Which vehicles a style goes on, drawn as the game's own style tooltip
    draws it: nation flags and class icons, then tiers and named vehicles."""
    try:
        return _suitable_icons(style, current)
    except Exception as e:
        _log('Suitable-for icons failed for style %s: %s' % (style.id, e))
        return _suitable_text(style, current)


def _suitable_icons(style, current):
    from gui.impl import backport
    from gui.impl.gen import R
    from helpers import int2roman
    import nations
    from gui import GUI_NATIONS_ORDER_INDICES
    from gui.Scaleform import getNationsFilterAssetPath
    from gui.Scaleform.locale.RES_ICONS import RES_ICONS
    from gui.shared.formatters import icons
    from gui.shared.gui_items.Vehicle import VEHICLE_TYPES_ORDER
    item_filter = style.descriptor.filter
    if not item_filter or not item_filter.include:
        return _u(backport.text(R.strings.vehicle_customization.customization.tooltip.suitable.text.allVehicle()))

    def tag(path, width, height, vspace=-4):
        return _u(icons.makeImageTag(path, width, height, vspace))

    separator = u'&nbsp;&nbsp;' + tag(RES_ICONS.MAPS_ICONS_CUSTOMIZATION_TOOLTIP_SEPARATOR, 3, 21, -6) + u'  '
    parts = []
    for node in item_filter.include:
        if node.nations:
            parts.append(u'  '.join(
                tag(getNationsFilterAssetPath(nations.NAMES[n]), 26, 16)
                for n in sorted(node.nations, key=GUI_NATIONS_ORDER_INDICES.get)))
        if node.tags:
            types = u''.join(tag(RES_ICONS.getFilterVehicleType(t), 27, 17)
                             for t in VEHICLE_TYPES_ORDER if t in node.tags)
            if 'premium' in node.tags:
                types += tag(RES_ICONS.MAPS_ICONS_LIBRARY_PREM_SMALL_ICON, 20, 17)
            if types:
                parts.append(types)
        if node.levels:
            parts.append(_styled('stats', u', '.join(_u(int2roman(level)) for level in sorted(node.levels))))
        if node.vehicles:
            parts.append(_vehicle_names(node.vehicles, current, False))
    return separator.join(parts)


def _suitable_text(style, current):
    from gui.impl import backport
    from gui.impl.gen import R
    from helpers import int2roman
    import nations
    tooltip = R.strings.vehicle_customization.customization.tooltip
    item_filter = style.descriptor.filter
    if not item_filter or not item_filter.include:
        return _u(backport.text(tooltip.suitable.text.allVehicle()))
    try:
        from gui.shared.gui_items.Vehicle import VEHICLE_TYPES_ORDER
    except Exception:
        VEHICLE_TYPES_ORDER = ('lightTank', 'mediumTank', 'heavyTank', 'AT-SPG', 'SPG')
    groups = []
    for node in item_filter.include:
        parts = []
        if node.nations:
            parts.append(u', '.join(
                _local('#nations:%s' % nations.NAMES[n], nations.NAMES[n]) for n in node.nations))
        if node.tags:
            types = [_local('#menu:classes/%s' % t, t) for t in VEHICLE_TYPES_ORDER if t in node.tags]
            if types:
                parts.append(u', '.join(types))
        if node.levels:
            parts.append(u', '.join(_u(int2roman(level)) for level in node.levels))
        if node.vehicles:
            parts.append(_vehicle_names(node.vehicles, current, False))
        if parts:
            groups.append(u' | '.join(parts))
    return u'; '.join(groups)


def build_detail(style, vehicle):
    """Tooltip-style facts about a style, as a JSON-ready dict."""
    from gui.impl import backport
    from gui.impl.gen import R
    from helpers.i18n import makeString as _ms
    from gui.Scaleform.locale.VEHICLE_CUSTOMIZATION import VEHICLE_CUSTOMIZATION
    current = _hangar_vehicle()
    detail = {
        'id': int(style.id),
        'vehicle': _u(vehicle.shortUserName),
        'ownVehicle': current is not None and current.intCD == vehicle.intCD,
        'bonus': None,
        'charsTitle': u'',
        'chars': [],
        'suitableTitle': u'',
        'suitable': u'',
        'appliedTitle': u'',
        'applied': u'',
    }

    def part(name, fn):
        try:
            return fn()
        except Exception as e:
            _log('Detail "%s" failed for style %s: %s' % (name, style.id, e))
            return None

    detail['image'] = part('image', lambda: _style_image(style)) or u''
    detail['heading'] = part('heading', lambda: _heading_info(vehicle))
    detail['bonus'] = part('bonus', lambda: _bonus(style, vehicle))
    detail['chars'] = part('characteristics', lambda: _characteristics(style, vehicle)) or []
    detail['charsTitle'] = part('chars title', lambda: _u(_ms(
        VEHICLE_CUSTOMIZATION.CUSTOMIZATION_TOOLTIP_CHARACTERISTICS_TITLE))) or u''
    detail['suitable'] = part('suitable', lambda: _suitable(style, current)) or u''
    detail['suitableTitle'] = part('suitable title', lambda: _u(backport.text(
        R.strings.vehicle_customization.customization.tooltip.suitable.title()))) or u''
    detail['depot'] = part('depot', lambda: _depot(style, vehicle)) or []
    detail['price'] = part('price', lambda: _price_rows(style)) or []
    detail['apply'] = part('apply', lambda: _apply_info(style, vehicle)) or {
        'can': False, 'reason': u'Apply is unavailable for this style'}
    installed = part('installed', style.getInstalledVehicles) or set()
    if installed:
        detail['applied'] = part('applied', lambda: _vehicle_names(installed, current, True)) or u''
        detail['appliedTitle'] = part('applied title', lambda: _u(_ms(
            VEHICLE_CUSTOMIZATION.CUSTOMIZATION_LIMITED_ON_VEHICLE))) or u''
    return detail


def _depot(style, vehicle):
    """How many the player has, as the game's style tooltip counts them."""
    from helpers.i18n import makeString as _ms
    from gui.Scaleform.locale.VEHICLE_CUSTOMIZATION import VEHICLE_CUSTOMIZATION
    from gui.Scaleform.daapi.view.lobby.customization.shared import getItemInventoryCount
    rows = []
    name = _u(vehicle.shortUserName)
    count = getItemInventoryCount(style) if style.isUnlockedByToken() else 0
    if count > 0:
        if style.isRentable:
            rows.append({'icon': 'library/ClockIcon-1.png', 'count': int(count), 'text': _u(_ms(
                VEHICLE_CUSTOMIZATION.CUSTOMIZATION_TOOLTIP_INVENTORY_RENT_BATTLESLEFT, tankname=name))})
        else:
            rows.append({'icon': _ICONS + 'storage_icon.png', 'count': int(count), 'text': _u(_ms(
                VEHICLE_CUSTOMIZATION.CUSTOMIZATION_TOOLTIP_INVENTORY_AVAILABLE))})
    bound = style.boundInventoryCount(vehicle.intCD) + style.installedCount(vehicle.intCD)
    if bound > 0 and style.isVehicleBound and not style.isProgressionAutoBound and not style.isRentable:
        rows.append({'icon': _ICONS + 'tank.png', 'count': int(bound), 'text': _u(_ms(
            VEHICLE_CUSTOMIZATION.CUSTOMIZATION_BOUND_ON_VEHICLE, tankname=name))})
    return rows


_CURRENCY_ICONS = {
    'gold': 'library/GoldIcon-2.png',
    'credits': 'library/CreditsIcon-2.png',
    'bonds': 'library/CrystalIcon-2.png',
}


def _price_rows(style):
    """The prices of a style the player has none of and can buy."""
    from gui.mods.style_catalogue import shop
    if shop.is_owned(style):
        return []
    rows = []
    for listed in shop.offers(style)[:4]:
        rows.append({'icon': _CURRENCY_ICONS.get(listed['currency'], ''),
                     'count': shop._number(listed['price']),
                     'text': _offer_place(listed)})
    return rows


def _offer_place(listed):
    """'Price in the bond store', 'Price of a bundle in the Store, until 18 Dec'."""
    from gui.mods.style_catalogue import shop
    if listed['kind'] == 'exterior':
        if listed.get('rent'):
            return u'Price for %d battles on the customization screen' % listed['rent']
        return u'Price on the customization screen'
    place = u'the bond store' if listed['currency'] == 'bonds' else u'the Store'
    if listed.get('bundle'):
        text = u'Price of a bundle of %d items in %s' % (listed['bundle'], place)
    else:
        text = u'Price in %s' % place
    if listed.get('full'):
        text += u' (%s before the discount)' % shop._number(listed['full'])
    until = _until(listed.get('ends'))
    if until:
        text += u', until %s' % until
    return text


def _until(ends):
    """'18 Dec' for an offer that ends within the next two months."""
    import time
    try:
        left = int(ends or 0) - time.time()
        if left <= 0 or left > 62 * 86400:
            return u''
        when = time.localtime(int(ends))
        months = (u'Jan', u'Feb', u'Mar', u'Apr', u'May', u'Jun', u'Jul', u'Aug', u'Sep', u'Oct', u'Nov', u'Dec')
        return u'%d %s' % (when.tm_mday, months[when.tm_mon - 1])
    except Exception:
        return u''


# -- Description -------------------------------------------------------------

def _styled(name, text):
    """Text in one of the game's own text styles (Flash HTML)."""
    try:
        from gui.shared.formatters import text_styles
        return _u(getattr(text_styles, name)(text))
    except Exception as e:
        _log('Text style %s failed: %s' % (name, e))
        return _u(text)


def _img(path, size=16):
    if not path:
        return u''
    return u"<img src='img://gui/maps/icons/%s' width='%d' height='%d' vspace='-4' hspace='0'/>  " % (
        path, size, size)


_IMAGE_SIZE = (226, 102)


def _heading_info(vehicle):
    from gui.mods.style_catalogue import heading
    return heading.info(vehicle)


def _style_image(style):
    """Path of the style's picture, as the game's own tooltip shows it."""
    texture = getattr(style, 'texture', None) or getattr(getattr(style, 'descriptor', None), 'texture', None)
    texture = _u(texture or u'').strip()
    if texture.startswith(u'img://'):
        texture = texture[len(u'img://'):]
    return texture


def _detail_html(detail):
    """The details as text for the preview screen's own description, in the
    order of the game's style tooltip."""
    blocks = []
    if detail.get('image'):
        # The style's picture, at the size of the game's style tooltip.
        blocks.append([u"<img src='img://%s' width='%d' height='%d' vspace='0' hspace='0'/>" % (
            (detail['image'],) + _IMAGE_SIZE)])
    head = []
    if detail.get('vehicle') and not detail.get('ownVehicle'):
        head.append(_styled('neutral', u'Shown on: %s' % detail['vehicle']))
    bonus = detail.get('bonus')
    if bonus:
        head.append(_styled('bonusAppliedText', bonus['value']) + u'  ' + _styled('main', bonus['text']))
    if head:
        blocks.append(head)
    rows = []
    for row in detail.get('chars') or []:
        rows.append(_img(row.get('icon')) + _styled('main', row['text']))
    for row in (detail.get('depot') or []) + (detail.get('price') or []):
        rows.append(_img(row.get('icon')) + _styled('stats', row['count']) + u'  ' + _styled('main', row['text']))
    if rows:
        blocks.append([_styled('middleTitle', detail.get('charsTitle') or u'')] + rows)
    if detail.get('suitable'):
        blocks.append([_styled('middleTitle', detail.get('suitableTitle') or u''),
                       _styled('main', detail['suitable'])])
    if detail.get('applied'):
        blocks.append([_styled('middleTitle', detail.get('appliedTitle') or u''),
                       _styled('main', detail['applied'])])
    return u'\n\n'.join(u'\n'.join(lines) for lines in blocks)


def _description(style, detail):
    """The style's own description with the details under it. The game
    runs the text through % formatting, so ours is escaped for it."""
    base = _u(style.getDescription() or u'').strip()
    try:
        extra = _detail_html(detail).replace(u'%', u'%%')
    except Exception as e:
        _log('Detail text failed for style %s: %s' % (style.id, e))
        extra = u''
    if base and extra:
        return base + u'\n\n' + extra
    return base or extra or u' '


# -- Apply -------------------------------------------------------------------

def _apply_info(style, vehicle):
    """Whether Apply can take the player to the customization screen."""
    def no(reason):
        return {'can': False, 'reason': reason}

    from gui.mods.style_catalogue import shop
    in_garage = vehicle is not None and vehicle.isInInventory
    name = _u(vehicle.shortUserName) if vehicle is not None else u''
    if in_garage and vehicle.intCD in (style.getInstalledVehicles() or ()):
        return no(u'Already applied to %s' % name)
    usable = in_garage and vehicle.isCustomizationEnabled()
    if in_garage and _owns(style, vehicle):
        if not usable:
            return no(u'%s cannot be customised right now' % name)
        return {'can': True, 'label': u'Apply',
                'reason': u'Open the customization screen with this style fitted to %s. '
                          u'Nothing is saved until you confirm there.' % name}
    # Not owned: Buy leads to where it is sold, and lists the places when
    # there are several. The game's own screens do the buying.
    infos = []
    blocked = u''
    for index, listed in enumerate(_buy_offers(style, vehicle)):
        price = shop.offer_text(listed)
        if listed['kind'] == 'exterior':
            if not usable:
                blocked = (u'%s cannot be customised right now' % name) if in_garage else \
                    u'You have no vehicle in the garage that this style fits'
                continue
            reason = u'Open the customization screen with this style picked for %s (%s). ' \
                     u'Nothing is bought until you confirm there.' % (name, price)
            text = u'Customization screen'
            if listed.get('rent'):
                text += u', for %d battles' % listed['rent']
        else:
            place = u'bond store' if listed['currency'] == 'bonds' else u'Store'
            if listed.get('bundle'):
                contents = u', '.join(listed.get('contents') or [])
                reason = u'Open the %s page of the bundle "%s" (%s for %d items%s). ' \
                         u'Nothing is bought until you confirm there.' % (
                             place, listed['title'], price, listed['bundle'],
                             (u': ' + contents) if contents else u'')
                text = u'Bundle: %s' % listed['title']
            else:
                reason = u'Open the %s page of this style (%s). ' \
                         u'Nothing is bought until you confirm there.' % (place, price)
                text = u'Bond store' if listed['currency'] == 'bonds' else u'Store'
        if not listed.get('affordable', True):
            reason += u' You do not have enough for it right now.'
        infos.append({'can': True, 'label': u'Buy', 'currency': listed['currency'],
                      'reason': reason, 'offer': index,
                      # For the list of offers behind the Buy button.
                      'price': shop._number(listed['price']),
                      'full': shop._number(listed['full']) if listed.get('full') else u'',
                      'short': not listed.get('affordable', True),
                      'text': text})
    if not infos:
        if blocked:
            return no(blocked)
        if not in_garage:
            return no(u'You have no vehicle in the garage that this style fits')
        spoken_for = _held_elsewhere(style, vehicle)
        if spoken_for:
            return no(spoken_for)
        return no(u'You do not own this style, and it is not on sale')
    if len(infos) == 1:
        return infos[0]
    # Sold in several ways (gold, bonds, a bundle): Buy lists them.
    return {'can': True, 'label': u'Buy', 'offers': infos,
            'reason': u'This style is sold in %d ways. Click to see them and pick one. '
                      u'Nothing is bought until you confirm on the game\'s own screen.' % len(infos)}


def _buy_offers(style, vehicle):
    """The offers behind the Buy buttons, in button order. The customization
    screen sells another copy to a player whose copies are all on other
    vehicles; the Store is only offered to a player with none at all."""
    from gui.mods.style_catalogue import shop
    return shop.buttons(shop.offers(style, with_store=not shop.is_owned(style)))


def store_offer(style_id, which):
    """The Store product behind a Buy button, or None when that button (or
    Apply) leads to the customization screen."""
    style = get_style_item(style_id)
    if style is None:
        return None
    vehicle = _pick_vehicle(style)
    if vehicle is not None and vehicle.isInInventory and _owns(style, vehicle):
        return None
    found = _buy_offers(style, vehicle)
    if 0 <= which < len(found) and found[which]['kind'] == 'store':
        return found[which]
    return None


def _held_elsewhere(style, vehicle):
    """You own one and still cannot fit it here.

    The row's badge counts every copy you own, `fullCount`, wherever it is.
    Apply asks a narrower question, `fullInventoryCount` for this vehicle:
    is one free to go on this tank. A style bound to, or worn by, another
    tank answers no to the second and yes to the first, and the message that
    used to come out, "You do not own this style", contradicted the badge
    beside it. Say what is true instead, and name the tanks when the client
    will tell us which they are."""
    try:
        total = int(style.fullCount(None))
    except Exception:
        return u''
    if total <= 0:
        return u''
    name = _u(vehicle.shortUserName) if vehicle is not None else u''
    others = u''
    try:
        worn_by = set(style.getInstalledVehicles() or ())
        worn_by.discard(vehicle.intCD)
        if worn_by:
            others = _vehicle_names(worn_by, None, False)
    except Exception:
        others = u''
    if others:
        return u'You own %d, already on %s. Take it off there to use it on %s.' % (
            total, others, name)
    return u'You own %d, but none of them is free for %s: they are bound to ' \
           u'other vehicles.' % (total, name)


def _owns(style, vehicle):
    """Whether the player has a copy of the style free to fit on the vehicle
    (in the depot, or bound to that vehicle)."""
    try:
        return style.fullInventoryCount(vehicle.intCD) > 0
    except Exception:
        return bool(getattr(style, 'isInInventory', False))


def prepare_customization(style_id):
    """Check that a style can be fitted, and return the call that opens the
    customization screen with it fitted. The player confirms it there."""
    from helpers import dependency
    from gui.customization.constants import CustomizationModes
    from skeletons.gui.customization import ICustomizationService
    style = get_style_item(style_id)
    if style is None:
        raise ValueError('style %s not found' % style_id)
    vehicle = _pick_vehicle(style)
    info = _apply_info(style, vehicle)
    if not info['can']:
        raise ValueError(info['reason'])
    from gui.Scaleform.daapi.view.lobby.customization.shared import CustomizationTabs
    service = dependency.instance(ICustomizationService)
    mode_id = CustomizationModes.STYLE_3D if style.is3D else CustomizationModes.STYLE_2D
    tab_id = CustomizationTabs.STYLES_3D if style.is3D else CustomizationTabs.STYLES_2D

    refused = []

    def state(ctx):
        fitted = getattr(ctx.mode, 'modifiedStyle', None)
        selected = getattr(ctx.mode, 'selectedItem', None)
        return 'mode=%s fitted=%s selected=%s' % (
            ctx.modeId, getattr(fitted, 'id', None), getattr(selected, 'id', None))

    def is_fitted(ctx):
        if ctx.modeId == CustomizationModes.STYLE_2D_EDITABLE:
            # The player has started adjusting the style: leave it alone.
            return True
        fitted = getattr(ctx.mode, 'modifiedStyle', None)
        return ctx.modeId == mode_id and fitted is not None and fitted.intCD == style.intCD

    def fit(why):
        ctx = service.getCtx()
        if ctx is None:
            _log('Apply: no customization context (%s).' % why)
            return
        before = state(ctx)
        if ctx.modeId != mode_id:
            ctx.changeMode(mode_id, tab_id)
        result = None
        if not is_fitted(ctx):
            result = ctx.mode.installItem(style.intCD, ctx.mode.STYLE_SLOT)
        if result is not False:
            ctx.selectItem(style.intCD)
        _log('Apply: fitting style %s (%s): install=%r, %s -> %s' % (
            style_id, why, result, before, state(ctx)))
        if result is False:
            # The game refused it and told the player why: do not ask again.
            refused.append(True)

    def keep(left, stable):
        # The screen is still loading when the style is first fitted, and can
        # drop it again: look for a few seconds and fit it again if so.
        try:
            ctx = service.getCtx()
            if ctx is None:
                _log('Apply: customization screen was closed.')
                return
            if is_fitted(ctx):
                stable += 1
            elif not refused:
                stable = 0
                fit('it was dropped')
            if stable >= 8 or left <= 0 or refused:
                _log('Apply: done for style %s, %s' % (style_id, state(ctx)))
                return
            BigWorld.callback(0.3, lambda: keep(left - 1, stable))
        except Exception as e:
            import traceback
            _log('Apply: check failed for style %s: %s' % (style_id, e))
            _log(traceback.format_exc())

    def fit_style():
        try:
            fit('screen opened')
        except Exception as e:
            import traceback
            _log('Apply: fitting style %s failed: %s' % (style_id, e))
            _log(traceback.format_exc())
        BigWorld.callback(0.3, lambda: keep(25, 0))

    def launch():
        _log('Apply: opening customization for style %s on %s.' % (style_id, vehicle.name))
        # The same call the game makes from its "style received" message:
        # the styles tab, with this style picked.
        service.showCustomization(vehicle.invID, callback=fit_style,
                                  modeId=mode_id, tabId=tab_id, itemCD=style.intCD)

    return launch


# -- Screen ------------------------------------------------------------------

def _view_by_alias(name):
    """An open lobby view, by the name of its VIEW_ALIAS constant."""
    try:
        from helpers import dependency
        from skeletons.gui.app_loader import IAppLoader
        from gui.Scaleform.daapi.settings.views import VIEW_ALIAS
        from gui.Scaleform.framework.entities.View import ViewKey
        alias = getattr(VIEW_ALIAS, name, None)
        app = dependency.instance(IAppLoader).getApp()
        if alias is None or app is None or app.containerManager is None:
            return None
        return app.containerManager.getViewByKey(ViewKey(alias))
    except Exception as e:
        _log('View lookup failed for %s: %s' % (name, e))
        return None


def _find_view(progression=False):
    """The open style preview view: the plain one, or the progression one."""
    return _view_by_alias('STYLE_PROGRESSION_PREVIEW' if progression else 'STYLE_PREVIEW')


def in_garage():
    """True while the garage itself is the screen in front."""
    return (_view_by_alias('LOBBY_HANGAR') is not None or
            _view_by_alias('LEGACY_LOBBY_HANGAR') is not None)


def last_style_id():
    """The style shown most recently, to come back to when the panel reopens."""
    return _last_style_id


def _screen_open():
    return _find_view() is not None or _find_view(True) is not None


def is_active():
    """True while the preview screen we opened is still on screen."""
    if _active_style_id is None:
        return False
    if BigWorld.time() - _opened_at < _OPEN_GRACE:
        return True
    return _screen_open()


def _state_proto():
    """The client's base state class for every style preview screen."""
    from gui.Scaleform.daapi.view.lobby.vehicle_preview import states
    return states._StylePreviewStateProto


def _install_title_patch():
    """Take over the breadcrumb title of the style preview screen."""
    global _orig_navigation_description
    if _orig_navigation_description is not None:
        return
    try:
        proto = _state_proto()
        _orig_navigation_description = proto.getNavigationDescription
        proto.getNavigationDescription = _patched_navigation_description
    except Exception as e:
        _orig_navigation_description = None
        _log('Breadcrumb title patch failed: %s' % e)


def _remove_title_patch():
    """Give the breadcrumb title back to the game."""
    global _orig_navigation_description
    if _orig_navigation_description is None:
        return
    try:
        _state_proto().getNavigationDescription = _orig_navigation_description
    except Exception as e:
        _log('Breadcrumb title restore failed: %s' % e)
    _orig_navigation_description = None


def _patched_navigation_description(state):
    """The mod's name while the screen is ours, the game's text otherwise."""
    if is_active():
        try:
            from gui.lobby_state_machine.states import LobbyStateDescription
            return LobbyStateDescription(title=_TITLE)
        except Exception as e:
            _log('Breadcrumb title failed: %s' % e)
    return _orig_navigation_description(state)


def _swap_in_place(view, style, vehicle, descr):
    """Show another style on the screen that is already open."""
    from CurrentVehicle import g_currentPreviewVehicle
    private = '_VehicleStylePreview'
    if not hasattr(view, private + '__vehicleCD'):
        return False
    view._style = style
    setattr(view, private + '__vehicleCD', vehicle.intCD)
    setattr(view, private + '__outfit', None)
    setattr(view, private + '__styleDescr', descr % {'insertion_open': '', 'insertion_close': ''})
    g_currentPreviewVehicle.selectVehicle(vehicle.intCD, style=style)
    setattr(view, private + '__selectedVehicleEntityId', g_currentPreviewVehicle.vehicleEntityID)
    view.as_setAdditionalInfoS(view._getAdditionalInfoVO())
    return True


def open_preview(style_id):
    """Open the game's preview screen for a style. Returns the detail dict."""
    global _active_style_id, _last_style_id, _opened_at
    style = get_style_item(style_id)
    if style is None:
        raise ValueError('style %s not found' % style_id)
    vehicle = _pick_vehicle(style)
    detail = build_detail(style, vehicle)
    descr = _description(style, detail)
    view = _find_view() if not style.isProgression else None
    _install_title_patch()
    # Claim the screen before asking for it: the breadcrumb title is read
    # the moment the state is entered.
    _active_style_id = style_id
    _last_style_id = style_id
    _opened_at = BigWorld.time()
    if view is not None and _swap_in_place(view, style, vehicle, descr):
        how = 'swapped in place'
    else:
        from gui.shared import event_dispatcher
        if style.isProgression:
            event_dispatcher.showStyleProgressionPreview(vehicle.intCD, style, descr)
        else:
            event_dispatcher.showStylePreview(vehicle.intCD, style, descr)
        how = 'opened'
    _start_watch()
    _log('Preview screen %s: style %s on %s' % (how, style_id, vehicle.name))
    return detail


def close_preview():
    """Leave the preview screen, if it is ours and still open."""
    global _active_style_id
    if is_active():
        try:
            from gui.shared import event_dispatcher
            event_dispatcher.showHangar()
            _log('Preview screen closed.')
        except Exception as e:
            _log('Preview screen close failed: %s' % e)
    _active_style_id = None
    _stop_watch()


def _start_watch():
    global _watch_id, _misses
    _misses = 0
    if _watch_id is None:
        _watch_id = BigWorld.callback(_WATCH_STEP, _watch)


def _stop_watch():
    global _watch_id
    if _watch_id is not None:
        try:
            BigWorld.cancelCallback(_watch_id)
        except Exception:
            pass
        _watch_id = None


def _watch():
    """Notice the player leaving the preview screen (Esc, Garage button, ...)."""
    global _watch_id, _misses, _active_style_id
    _watch_id = None
    if _active_style_id is None:
        return
    if is_active():
        _misses = 0
    else:
        _misses += 1
        if _misses >= _WATCH_MISSES:
            _active_style_id = None
            _log('Preview screen was closed by the player.')
            try:
                from gui.mods.style_catalogue import ui_bridge
                ui_bridge.publish_detail(None)
                # The panel belongs to the preview screen: however the
                # player left it (Esc, the Garage button), the panel goes too.
                ui_bridge.set_panel_shown(False)
            except Exception as e:
                _log('Detail reset failed: %s' % e)
            return
    _watch_id = BigWorld.callback(_WATCH_STEP, _watch)


def stop():
    global _active_style_id
    _active_style_id = None
    _stop_watch()
    _remove_title_patch()
