# -*- coding: utf-8 -*-
"""
Styles data access layer.
Reads available customization styles from the WoT items cache,
including vehicle compatibility, editability, and shop pricing.

Where the data comes from in the game client:
  - items.vehicles.g_cache.customization20().styles: every style descriptor
  - IItemsCache.items.getStyles(): the game's Style items (ownership, prices,
    whether a style fits a vehicle)
  - CurrentVehicle.g_currentVehicle: the vehicle selected in the garage
"""
from __future__ import print_function

import BigWorld

_HAS_WOT_API = False
try:
    from helpers import dependency
    from skeletons.gui.shared import IItemsCache
    from gui.shared.utils.requesters import REQ_CRITERIA
    from items.components.c11n_constants import SeasonType
    from items.vehicles import g_cache
    from CurrentVehicle import g_currentVehicle
    from gui import g_tankActiveCamouflage
    _HAS_WOT_API = True
except ImportError as e:
    BigWorld.logInfo('StyleCatalogue', 'WoT API import failed (dev mode?): %s' % str(e), '')


def get_all_styles():
    """Fetch all styles with full metadata for the UI layer."""
    if not _HAS_WOT_API:
        return _get_placeholder_styles()
    try:
        return _fetch_styles_from_cache()
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Failed to fetch styles: %s' % str(e), '')
        return _get_placeholder_styles()


def get_current_style_id():
    """Get the style ID currently applied to the selected vehicle, or None."""
    if not _HAS_WOT_API:
        return None
    try:
        vehicle = g_currentVehicle.item
        if vehicle is None:
            return None
        descCD = vehicle.descriptor.type.compactDescr
        active_season = g_tankActiveCamouflage.get(descCD, SeasonType.EVENT)
        outfit = vehicle.outfits.get(active_season)
        if outfit and outfit.id:
            return outfit.id
        return None
    except Exception:
        return None


def get_owned_counts():
    """Map style id -> number owned (in depot, bound to vehicles, or installed)."""
    counts = {}
    if not _HAS_WOT_API:
        return counts
    try:
        itemsCache = dependency.instance(IItemsCache)
        for style in itemsCache.items.getStyles(REQ_CRITERIA.EMPTY).itervalues():
            count = style.fullCount(None)
            if count > 0:
                counts[int(style.id)] = int(count)
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Ownership lookup failed: %s' % str(e), '')
    BigWorld.logInfo('StyleCatalogue', 'Owned styles: %d' % len(counts), '')
    return counts


def get_current_vehicle_name():
    """Get the display name of the currently selected vehicle."""
    if not _HAS_WOT_API:
        return ''
    try:
        vehicle = g_currentVehicle.item
        if vehicle is None:
            return ''
        return vehicle.shortUserName or vehicle.userName or ''
    except Exception:
        return ''


def current_vehicle_takes_decals_only():
    """Whether the tank in the garage accepts nothing but progression decals.

    A handful of vehicles carry the `lockExceptProgression` tag -- the Super
    Hellcat is one -- and for them the client's own `mayInstall()` refuses
    every style in the game, however well its nation, class and tier match.
    The panel is then empty for a reason that has nothing to do with what the
    player owns, and saying "you own no styles that fit this tank" to someone
    with 284 of them is simply wrong.

    Asked of the game rather than of the tag, because `Vehicle` already
    publishes the answer and the client is free to change what feeds it.
    """
    if not _HAS_WOT_API:
        return False
    try:
        vehicle = g_currentVehicle.item
        return bool(vehicle is not None and vehicle.isProgressionDecalsOnly)
    except Exception:
        return False


def _fetch_styles_from_cache():
    """Every style in the game, from the item descriptors (g_cache), with
    vehicle names, ownership and offers added from the game's Style items."""
    itemsCache = dependency.instance(IItemsCache)
    try:
        c20 = g_cache.customization20()
        if c20 and hasattr(c20, 'styles'):
            raw = c20.styles
            BigWorld.logInfo('StyleCatalogue', 'Using g_cache: %d raw descriptors.' % len(raw), '')
            return _build_from_descriptors(raw, itemsCache)
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'g_cache approach failed: %s' % str(e), '')

    BigWorld.logInfo('StyleCatalogue', 'Style descriptors unavailable, using placeholders.', '')
    return _get_placeholder_styles()


def _vehicle_name_from_cd(vehicle_cd_or_obj):
    """Get a vehicle's display name from its compact descriptor or object."""
    try:
        if hasattr(vehicle_cd_or_obj, 'userName'):
            return vehicle_cd_or_obj.userName
        if hasattr(vehicle_cd_or_obj, 'shortUserName'):
            return vehicle_cd_or_obj.shortUserName
        # It's a compact descriptor int - look up the name
        from items.vehicles import getVehicleType
        vtype = getVehicleType(vehicle_cd_or_obj)
        if vtype:
            return vtype.userString or vtype.name
    except Exception:
        pass
    return None


def _season_name(season_bitmask):
    """Convert season bitmask to human-readable name."""
    if not _HAS_WOT_API:
        return 'All'
    names = []
    if season_bitmask & SeasonType.SUMMER:
        names.append('Summer')
    if season_bitmask & SeasonType.WINTER:
        names.append('Winter')
    if season_bitmask & SeasonType.DESERT:
        names.append('Desert')
    return ', '.join(names) if names else 'All'


def _safe_bool(obj, attr, default=False):
    """Get a boolean from a descriptor attribute, handling bound methods."""
    val = getattr(obj, attr, default)
    if callable(val):
        try:
            return bool(val())
        except Exception:
            return default
    return bool(val)


def _safe_str(obj, attr, default=''):
    """Get a string from a descriptor attribute, handling bound methods."""
    val = getattr(obj, attr, default)
    if callable(val):
        try:
            return str(val()) or default
        except Exception:
            return default
    return str(val) if val else default


def _build_from_descriptors(raw_styles, itemsCache=None):
    """Build style list from raw g_cache descriptors with enriched data."""
    current_style_id = get_current_style_id()
    current_vehicle = None
    current_vehicle_cd = None
    try:
        if g_currentVehicle.isPresent():
            current_vehicle = g_currentVehicle.item
            current_vehicle_cd = current_vehicle.intCD
    except Exception:
        pass

    from gui.mods.style_catalogue import shop
    owned_counts = get_owned_counts()
    gui_styles = _gui_styles()

    result = []
    for intCD, desc in raw_styles.iteritems():
        name = ''
        try:
            i18n = getattr(desc, 'i18n', None)
            if i18n and hasattr(i18n, 'userString'):
                name = i18n.userString
        except Exception:
            pass
        if not name or name.startswith('#'):
            name = _safe_str(desc, 'userString') or ''
        if not name or name.startswith('#'):
            name = _safe_str(desc, 'name') or ''
        if not name or name.startswith('#'):
            name = 'Style #%d' % intCD
        season_val = getattr(desc, 'season', 0)
        if callable(season_val):
            try:
                season_val = season_val()
            except Exception:
                season_val = 0
        # CustomizationDisplayType: 0 historical, 1 non-historical, 2 fantastical
        display_type = getattr(desc, 'customizationDisplayType', 0)
        if callable(display_type):
            try:
                display_type = display_type()
            except Exception:
                display_type = 0
        is_historical = display_type == 0
        is_3d = bool(getattr(desc, 'modelsSet', None))

        description = ''
        try:
            i18n = getattr(desc, 'i18n', None)
            if i18n and hasattr(i18n, 'description'):
                description = i18n.description or ''
        except Exception:
            pass
        if not description or description.startswith('#'):
            for dattr in ('longDescriptionSpecial', 'shortDescriptionSpecial', 'description'):
                val = getattr(desc, dattr, None)
                if val and val != name and not str(val).startswith('#'):
                    if callable(val):
                        try:
                            val = val()
                        except Exception:
                            val = None
                    if val and val != name:
                        description = str(val)
                        break

        # The texture already has the full path, like 'gui/maps/vehicles/styles/china.png'.
        icon = ''
        tex = getattr(desc, 'texture', None)
        if tex:
            if tex.startswith('gui/'):
                icon = 'img://%s' % tex
            else:
                icon = 'img://gui/maps/vehicles/styles/%s' % tex
        if not icon:
            for iattr in ('iconName', 'icon'):
                val = getattr(desc, iattr, None)
                if val:
                    icon = 'img://%s' % val
                    break

        # Vehicle filtering
        vehicles = _get_descriptor_vehicles(desc)
        style_item = gui_styles.get(int(intCD))
        is_for_current = _fits_vehicle(desc, style_item, current_vehicle)
        # On sale on the customization screen, which is the only price the
        # mod can read, and the player has none. A style sold only in the
        # game's Store is not listed as on sale: the mod asks the Store
        # nothing.
        offers = []
        if style_item is not None and not shop.is_owned(style_item):
            offers = shop.offers(style_item)

        result.append({
            'id': int(intCD),
            'name': name,
            'description': description,
            'icon': icon,
            'season': _season_name(season_val),
            'is_historical': is_historical,
            'is_fictional': display_type == 2,
            'is_owned': owned_counts.get(int(intCD), 0) > 0,
            'is_applied': intCD == current_style_id,
            'is_3d': is_3d,
            'is_progressive': _safe_bool(desc, 'isProgressive', False),
            'is_rentable': False,
            'is_rented': False,
            'is_editable': _safe_bool(desc, 'isEditable', False),
            'is_for_current_vehicle': is_for_current,
            'is_specific': is_for_current and _names_vehicle(desc, current_vehicle_cd),
            'vehicles': vehicles,
            'limits': _filter_limits(desc),
            'vehicle_count': len(vehicles),
            'owned_count': owned_counts.get(int(intCD), 0),
            'in_shop': bool(offers),
            'offers': offers,
        })
    return sorted(result, key=lambda s: s['name'])


def _gui_styles():
    """Map style id -> the game's own Style item."""
    try:
        itemsCache = dependency.instance(IItemsCache)
        return dict((int(style.id), style)
                    for style in itemsCache.items.getStyles(REQ_CRITERIA.EMPTY).itervalues())
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Style items lookup failed: %s' % str(e), '')
        return {}


def _fits_vehicle(desc, style_item, vehicle):
    """Whether a style can go on a vehicle, by the game's own check: it
    covers limits by nation, class and tier as well as named vehicles."""
    if vehicle is None:
        return True
    try:
        if style_item is not None:
            return bool(style_item.mayInstall(vehicle))
        filt = getattr(desc, 'filter', None)
        return filt is None or bool(filt.matchVehicleType(vehicle.descriptor.type))
    except Exception:
        return True


_VEHICLE_CLASSES = ('lightTank', 'mediumTank', 'heavyTank', 'AT-SPG', 'SPG')


def _plain(value):
    if isinstance(value, unicode):
        return value.encode('utf-8')
    return str(value)


def _filter_limits(desc):
    """Nations, classes and tiers a style is limited to ([] if none), one
    entry per rule: {'n': [[nation, its name], ...], 'c': [[class, its name],
    ...], 'p': 1 for premium vehicles only, 'l': 'VIII, IX'}. The panel draws
    nations and classes with the icons of the game's own style tooltip."""
    try:
        filt = getattr(desc, 'filter', None)
        if not filt or not getattr(filt, 'include', None):
            return []
        import nations
        from helpers import int2roman
        from helpers.i18n import makeString
        try:
            from gui import GUI_NATIONS_ORDER_INDICES
            order = GUI_NATIONS_ORDER_INDICES.get
        except Exception:
            order = None
        groups = []
        for node in filt.include:
            group = {}
            if getattr(node, 'nations', None):
                group['n'] = [[nations.NAMES[n], _plain(makeString('#nations:%s' % nations.NAMES[n]))]
                              for n in sorted(node.nations, key=order)]
            tags = getattr(node, 'tags', None)
            if tags:
                classes = [[t, _plain(makeString('#menu:classes/%s' % t))] for t in _VEHICLE_CLASSES if t in tags]
                if classes:
                    group['c'] = classes
                if 'premium' in tags:
                    group['p'] = 1
            if getattr(node, 'levels', None):
                group['l'] = ', '.join(_plain(int2roman(level)) for level in sorted(node.levels))
            if group:
                groups.append(group)
        return groups
    except Exception:
        return []


def _names_vehicle(desc, vehicle_cd):
    """Whether a style is made for this very vehicle: its filter names it,
    rather than a nation, class or tier the vehicle happens to be in."""
    if vehicle_cd is None:
        return False
    try:
        filt = getattr(desc, 'filter', None)
        for entry in getattr(filt, 'include', None) or ():
            if vehicle_cd in (getattr(entry, 'vehicles', None) or ()):
                return True
    except Exception:
        pass
    return False


def _get_descriptor_vehicles(desc):
    """Extract vehicle names from a raw style descriptor."""
    vehicles = []
    try:
        filt = getattr(desc, 'filter', None)
        if filt is not None and hasattr(filt, 'include'):
            for entry in filt.include:
                if hasattr(entry, 'vehicles'):
                    for vcd in entry.vehicles:
                        vname = _vehicle_name_from_cd(vcd)
                        if vname:
                            vehicles.append(vname)
    except Exception:
        pass
    return vehicles


def _get_placeholder_styles():
    """Placeholder data for standalone UI development."""
    return [
        {'id': 1, 'name': 'Dazzle', 'description': 'A bold geometric camouflage pattern inspired by WWI naval dazzle.', 'icon': '', 'season': 'All', 'is_historical': True, 'is_fictional': False, 'is_owned': True, 'is_applied': False, 'is_3d': False, 'is_progressive': False, 'is_rentable': False, 'is_rented': False, 'is_editable': True, 'is_for_current_vehicle': True, 'vehicles': [], 'vehicle_count': 0, 'owned_count': 2, 'in_shop': False},
        {'id': 2, 'name': 'Ambush', 'description': 'Deep forest camouflage with branch and leaf pattern overlay.', 'icon': '', 'season': 'Summer', 'is_historical': True, 'is_fictional': False, 'is_owned': True, 'is_applied': True, 'is_3d': False, 'is_progressive': False, 'is_rentable': False, 'is_rented': False, 'is_editable': True, 'is_for_current_vehicle': True, 'vehicles': [], 'vehicle_count': 0, 'owned_count': 1, 'in_shop': False},
        {'id': 3, 'name': 'Iron Wolf', 'description': 'Dark metallic style with wolf insignia and battle-worn finish.', 'icon': '', 'season': 'All', 'is_historical': False, 'is_fictional': True, 'is_owned': False, 'is_applied': False, 'is_3d': True, 'is_progressive': False, 'is_rentable': False, 'is_rented': False, 'is_editable': False, 'is_for_current_vehicle': True, 'vehicles': ['Obj. 140'], 'vehicle_count': 1, 'owned_count': 0, 'in_shop': True},
        {'id': 4, 'name': 'Winter Whitewash', 'description': 'Field-applied white wash over base green, typical of Eastern Front.', 'icon': '', 'season': 'Winter', 'is_historical': True, 'is_fictional': False, 'is_owned': True, 'is_applied': False, 'is_3d': False, 'is_progressive': False, 'is_rentable': False, 'is_rented': False, 'is_editable': True, 'is_for_current_vehicle': True, 'vehicles': [], 'vehicle_count': 0, 'owned_count': 3, 'in_shop': False},
        {'id': 5, 'name': 'Desert Scorpion', 'description': 'Sand-colored base with dark brown scorpion patterns.', 'icon': '', 'season': 'Desert', 'is_historical': False, 'is_fictional': True, 'is_owned': False, 'is_applied': False, 'is_3d': False, 'is_progressive': True, 'is_rentable': False, 'is_rented': False, 'is_editable': False, 'is_for_current_vehicle': True, 'vehicles': [], 'vehicle_count': 0, 'owned_count': 0, 'in_shop': True},
        {'id': 6, 'name': 'Black Eagle', 'description': 'Matte black finish with subtle eagle wing motifs along the turret.', 'icon': '', 'season': 'All', 'is_historical': False, 'is_fictional': False, 'is_owned': True, 'is_applied': False, 'is_3d': True, 'is_progressive': False, 'is_rentable': False, 'is_rented': False, 'is_editable': False, 'is_for_current_vehicle': False, 'vehicles': ['IS-7', 'Obj. 277'], 'vehicle_count': 2, 'owned_count': 1, 'in_shop': False},
        {'id': 7, 'name': 'Tricolor Guard', 'description': 'Parade-ready finish in national colors with gold trim accents.', 'icon': '', 'season': 'All', 'is_historical': False, 'is_fictional': False, 'is_owned': False, 'is_applied': False, 'is_3d': False, 'is_progressive': True, 'is_rentable': True, 'is_rented': False, 'is_editable': True, 'is_for_current_vehicle': True, 'vehicles': [], 'vehicle_count': 0, 'owned_count': 0, 'in_shop': True},
        {'id': 8, 'name': 'Steppe Hunter', 'description': 'Dusty olive with brown grass-pattern strips for open terrain.', 'icon': '', 'season': 'Summer', 'is_historical': True, 'is_fictional': False, 'is_owned': True, 'is_applied': False, 'is_3d': False, 'is_progressive': False, 'is_rentable': False, 'is_rented': False, 'is_editable': True, 'is_for_current_vehicle': True, 'vehicles': [], 'vehicle_count': 0, 'owned_count': 1, 'in_shop': False},
        {'id': 9, 'name': 'Chimera Fury', 'description': 'Exclusive 3D style with dragon scale armor plating and flame decals.', 'icon': '', 'season': 'All', 'is_historical': False, 'is_fictional': True, 'is_owned': False, 'is_applied': False, 'is_3d': True, 'is_progressive': True, 'is_rentable': False, 'is_rented': False, 'is_editable': False, 'is_for_current_vehicle': False, 'vehicles': ['Chieftain', 'Super Conqueror'], 'vehicle_count': 2, 'owned_count': 0, 'in_shop': True},
    ]
