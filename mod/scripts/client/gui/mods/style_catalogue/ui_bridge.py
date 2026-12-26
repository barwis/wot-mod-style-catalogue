# -*- coding: utf-8 -*-
"""
UI Bridge - Wulf Window overlay for the Style Catalogue panel.
The hexagon in the garage opens and closes it; see menu_button. Everything
the page shows arrives through the Wulf view model: the catalogue of styles
once per session, and per-vehicle state and UI commands as they change.
"""
from __future__ import print_function

import json
import os
import BigWorld

_window = None
_view = None
_model = None
_state_json = '{}'
_detail_json = '{}'
# The catalogue: everything about a style that does not change while the
# client is running. It travels through the view model rather than a file.
# A file would have to be written into res_mods, and the client indexes that
# folder once, at startup, so a file the mod writes during its own first run
# is not in the index until the next start: the panel came up empty on every
# fresh install and filled itself only on the second one.
_catalogue_json = '{}'
# What goes into it. Everything else the page needs is in the state payload,
# which is rebuilt whenever the garage changes under it.
_CATALOGUE_KEYS = ('id', 'name', 'description', 'icon', 'season',
                   'is_historical', 'is_fictional', 'is_3d', 'is_progressive',
                   'is_editable', 'limits', 'vehicles', 'vehicle_count')
_current_styles = []
# How many times the panel was opened: the page starts each opening on the
# Owned tab.
_open_count = 0
_data_dir = None
# The Esc key: our handler and the one it stands in front of. It is
# installed while the garage is up and taken out again for battle.
_key_hook = None
_key_hook_next = None
_keys_active = False
_panel_visible = False
# The panel starts closed every time the garage loads: opening it also
# opens the preview screen, which must not happen by itself.
_panel_wanted = False
_parent_size = None
# The shape of the screen the panel was last laid out for: (scale, width,
# height). The panel hangs off the right edge and stops short of the top and
# bottom bars, so a new resolution, a switch between full screen and window,
# or a new interface scale leaves it in the wrong place and the wrong size.
_placed = None
# Pixels per rem as the page itself measured it, once it has said so; None
# until then. See _ui_scale.
_page_scale = None

# How wide the panel is, in rem, by the breakpoints the screen's width
# reaches, and how many columns of pictures the grid lays out in it. A wide
# panel takes four, which comes to a 124px tile; where the screen cannot
# spare the width the panel is 420 -- what it was before the grid existed,
# so nothing narrows below what it was -- and three columns come to 121px,
# all but the same picture, so the narrow screen loses a column and not the
# size of the thing it is showing. The page is told both numbers rather
# than working the second out from the first: then they cannot disagree.
_PANEL_WIDTH = {
    'extraSmall': 420, 'small': 420, 'medium': 420,
    'large': 560, 'extraLarge': 560,
}
_GRID_COLUMNS = {
    'extraSmall': 3, 'small': 3, 'medium': 3,
    'large': 4, 'extraLarge': 4,
}
# The panel stays clear of the lobby's top bar (currencies) and bottom bar
# (server, settings, notifications). Neither has one height: both are sized
# by the breakpoints the screen's width reaches, and the client gives them
# a different one in each. These are its own numbers, in rem.
#
# The top bar is .App in mono/hangar/header/header.css: its height plus the
# 6rem it pads below itself.
#   default 57+6, mediaMediumWidth 59+6, mediaLargeWidth 76+6,
#   mediaExtraLargeWidth 82+6
_TOP_BAR = {
    'extraSmall': 63, 'small': 63, 'medium': 65, 'large': 82, 'extraLarge': 88,
}
# The bottom bar is .App_footer in mono/hangar/footer/footer.css: the row of
# icons (24rem, or 32rem from mediaMediumWidth up) inside the footer's own
# padding.
#   default 24+6+10, mediaMediumWidth 32+10+16, mediaExtraLargeWidth 32+12+20
_BOTTOM_BAR = {
    'extraSmall': 40, 'small': 40, 'medium': 58, 'large': 58, 'extraLarge': 64,
}
# and the panel keeps this much clear of it.
_BOTTOM_CLEAR = 8


def create(styles):
    global _current_styles
    _current_styles = styles
    _publish_catalogue(styles)
    _publish_state(styles)
    _install_key_handler()
    _create_window()
    _heading('create')


def push_styles(styles):
    global _current_styles
    _current_styles = styles
    _publish_catalogue(styles)


def destroy():
    global _window, _view, _model, _panel_visible
    global _panel_wanted, _placed
    _panel_visible = False
    _panel_wanted = False
    _placed = None
    _model = None
    _heading('destroy')
    try:
        from gui.mods.style_catalogue import menu_button
        menu_button.destroy()
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Button destroy failed: %s' % str(e), '')
    if _window is not None:
        try:
            _window.destroy()
        except Exception as e:
            BigWorld.logInfo('StyleCatalogue', 'Window destroy error: %s' % str(e), '')
        _window = None
        _view = None
    _remove_key_handler()
    BigWorld.logInfo('StyleCatalogue', 'UI bridge destroyed.', '')


def update(styles):
    push_styles(styles)
    _publish_state(styles)


def _build_state(styles):
    from gui.mods.style_catalogue import styles_data
    applied = None
    incompatible = []
    specific = []
    owned = {}
    shop = {}
    rented = []
    for style in styles:
        if style.get('is_applied'):
            applied = style['id']
        if not style.get('is_for_current_vehicle', True):
            incompatible.append(style['id'])
        if style.get('is_specific'):
            specific.append(style['id'])
        if style.get('is_rented'):
            rented.append(style['id'])
        if style.get('owned_count'):
            owned[style['id']] = style['owned_count']
        offers = style.get('offers')
        if style.get('in_shop') and offers:
            # currency (g, c), price, affordable, battles of a rental. Every
            # price is the customization screen's, from the game's client.
            shop[style['id']] = [[
                {'gold': 'g', 'credits': 'c'}.get(offer['currency'], 'g'),
                offer['price'],
                1 if offer.get('affordable', True) else 0,
                offer.get('rent', 0),
            ] for offer in offers[:4]]
    return json.dumps({
        'vehicle': styles_data.get_current_vehicle_name(),
        # 1 when the tank takes progression decals only, so the page can say
        # why the list is empty instead of blaming the player's collection.
        'decals_only': 1 if styles_data.current_vehicle_takes_decals_only() else 0,
        'applied': applied,
        'incompatible': incompatible,
        'specific': specific,
        'rented': rented,
        'owned': owned,
        'shop': shop,
        'opened': _open_count,
        'view': _chosen_view(),
        'favourites': _favourites(),
        'height': _panel_layout()[1],
        'width': _panel_width(),
        'columns': _grid_columns(),
        # Pixels per rem. The page sizes its text and its padding from this,
        # and the mod sized the box from it, so the two cannot drift apart:
        # the text grows with the panel on a screen that scales the lobby up.
        'scale': _ui_scale(),
    }, separators=(',', ':'))


def _publish_catalogue(styles):
    """Send the style list to the page, once, and again only if it changes.

    The list is the same 1470 styles all session, so this is one message at
    lobby entry and then nothing. The per-vehicle state is what moves."""
    global _catalogue_json
    try:
        built = _build_catalogue(styles)
        if built == _catalogue_json:
            return
        _catalogue_json = built
        if _model is not None:
            with _model.transaction() as model:
                model.setCatalogue(_catalogue_json)
        BigWorld.logInfo('StyleCatalogue',
                         'Published catalogue (%d styles, %d bytes, model=%s)' % (
                             len(styles), len(_catalogue_json), _model is not None), '')
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Publish catalogue failed: %s' % str(e), '')


def _build_catalogue(styles):
    kept = [dict((key, style[key]) for key in _CATALOGUE_KEYS if key in style)
            for style in styles]
    return json.dumps({'styles': kept, 'count': len(kept)},
                      separators=(',', ':'), ensure_ascii=False)


def _publish_state(styles):
    global _state_json
    try:
        _state_json = _build_state(styles)
        if _model is not None:
            with _model.transaction() as model:
                model.setPayload(_state_json)
        BigWorld.logInfo('StyleCatalogue', 'Published state (%d bytes, model=%s)' % (
            len(_state_json), _model is not None), '')
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Publish state failed: %s' % str(e), '')


def publish_detail(detail):
    """Details of the style on the preview screen; None when it is closed."""
    global _detail_json
    try:
        _detail_json = json.dumps(detail or {}, separators=(',', ':'))
        if _model is not None:
            with _model.transaction() as model:
                model.setDetail(_detail_json)
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Publish detail failed: %s' % str(e), '')
    # The tank's heading goes with the preview screen the panel belongs to.
    if detail and detail.get('heading') and _panel_wanted:
        _heading('show', detail['heading'])
    else:
        _heading('hide')


def _heading(action, *args):
    try:
        from gui.mods.style_catalogue import heading
        getattr(heading, action)(*args)
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Heading %s failed: %s' % (action, str(e)), '')


def _build_view(layout_id):
    from frameworks.wulf import ViewFlags, ViewModel, ViewSettings
    from gui.impl.pub.view_impl import ViewImpl

    class _StylesModel(ViewModel):

        def __init__(self, payload, detail, catalogue):
            self._initial_payload = payload
            self._initial_detail = detail
            self._initial_catalogue = catalogue
            super(_StylesModel, self).__init__(properties=3, commands=7)

        def _initialize(self):
            super(_StylesModel, self)._initialize()
            self._addStringProperty('payload', self._initial_payload)
            self._addStringProperty('detail', self._initial_detail)
            # Set before the view is built, so the page has the catalogue in
            # the very first callback it gets.
            self._addStringProperty('catalogue', self._initial_catalogue)
            self.onPreview = self._addCommand('onPreview')
            self.onClose = self._addCommand('onClose')
            self.onApply = self._addCommand('onApply')
            self.onView = self._addCommand('onView')
            self.onFavourite = self._addCommand('onFavourite')
            # The Shop tab's link into the game's own Store.
            self.onStore = self._addCommand('onStore')
            # Diagnostic, 0.1.6: the page reports what it actually drew.
            self.onGeometry = self._addCommand('onGeometry')

        def setPayload(self, value):
            self._setString(0, value)

        def setDetail(self, value):
            self._setString(1, value)

        def setCatalogue(self, value):
            self._setString(2, value)

    model = _StylesModel(_state_json, _detail_json, _catalogue_json)
    model.onPreview += _on_preview_command
    model.onClose += _on_close_command
    model.onApply += _on_apply_command
    model.onView += _on_view_command
    model.onFavourite += _on_favourite_command
    model.onStore += _on_store_command
    model.onGeometry += _on_geometry_command
    settings = ViewSettings(layoutID=layout_id, flags=ViewFlags.VIEW, model=model)
    return ViewImpl(settings), model


def _on_preview_command(*args):
    style_id = None
    try:
        arg = args[0] if args else None
        if hasattr(arg, 'get'):
            arg = arg.get('id')
        if arg:
            style_id = int(arg)
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Preview command parse error: %s' % str(e), '')
    BigWorld.logInfo('StyleCatalogue', 'Preview command: args=%r -> %r' % (args, style_id), '')
    from gui.mods.style_catalogue import core
    core.preview_style(style_id)


def _on_apply_command(*args):
    style_id = None
    which = 0
    try:
        arg = args[0] if args else None
        if hasattr(arg, 'get'):
            which = int(arg.get('offer') or 0)
            arg = arg.get('id')
        if arg:
            style_id = int(arg)
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Apply command parse error: %s' % str(e), '')
    BigWorld.logInfo('StyleCatalogue', 'Apply command: args=%r -> %r, button %r' % (args, style_id, which), '')
    from gui.mods.style_catalogue import core
    core.apply_style(style_id, which)


def _on_geometry_command(*args):
    """The page says how big it really drew itself. Diagnostic, 0.1.6.

    The panel is placed by hand against the right edge of the screen, from
    the width Python works out: the hangar's breakpoint in rem times the
    interface scale. On a 4K screen that number and the width the page
    actually paints have been seen to disagree by about a third, which
    leaves the window flush right and the panel short of it.

    Only the page can say what it drew, so it says it here, and this writes
    both sides down next to each other. Whichever of the two is the honest
    one, the log settles it rather than a guess.
    """
    global _page_scale
    info = None
    try:
        arg = args[0] if args else None
        info = arg.get('info') if hasattr(arg, 'get') else arg
        BigWorld.logInfo('StyleCatalogue', 'Geometry from the page: %s' % info, '')
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Geometry report unreadable: %s' % e, '')
    _log_geometry('on the page\'s report')
    if _adopt_page_scale(info):
        # The page draws at a scale the settings did not predict: everything
        # the mod sized and placed was measured against the wrong number.
        BigWorld.callback(0.0, _relayout_everything)


def _adopt_page_scale(info):
    """Take the scale the page measured, if it is sound and it is news.

    Returns True when the number changed and the mod has to lay itself out
    again. A scale outside these bounds is not believed: a page that has not
    finished loading can report nonsense, and a nonsense scale would put the
    panel somewhere it cannot be reached rather than merely misplace it.
    """
    global _page_scale
    try:
        reported = json.loads(info).get('viewEnv_scale') if info else None
        if reported is None:
            return False
        reported = float(reported)
        if not (0.25 <= reported <= 8.0):
            BigWorld.logInfo('StyleCatalogue', 'Page scale %r out of range, ignored.' % (
                reported,), '')
            return False
        # Floats that differ in the last decimal are the same screen.
        if _page_scale is not None and abs(_page_scale - reported) < 0.001:
            return False
        was = _page_scale if _page_scale is not None else _settings_scale()
        _page_scale = reported
        if abs(was - reported) < 0.001:
            return False
        BigWorld.logInfo('StyleCatalogue', (
            'The page draws at %s per rem, the settings say %s. Going by the '
            'page and laying out again.') % (reported, _settings_scale()), '')
        return True
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Page scale unusable: %s' % e, '')
        return False


def _relayout_everything():
    """Lay out every window the mod owns, for a scale that has just changed."""
    try:
        from gui.mods.style_catalogue import core
        core._relayout()
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Relayout after scale change failed: %s' % e, '')


def _log_geometry(why):
    """Every number the panel's placement is worked out from. Diagnostic."""
    try:
        win = tuple(_window.size) if _window is not None else None
    except Exception as e:
        win = 'unreadable (%s)' % e
    try:
        parent = _get_parent_window()
        parent_size = tuple(parent.size) if parent is not None else None
    except Exception as e:
        parent_size = 'unreadable (%s)' % e
    try:
        BigWorld.logInfo('StyleCatalogue', (
            'Geometry from Python (%s): screen=%s parent.size=%s cached=%s '
            'BigWorld.screenSize=%s scale=%s breakpoint=%s/%s panel width=%s '
            'layout(top,height)=%s window.size=%s'
        ) % (why, _screen_size(), parent_size, _parent_size,
             tuple(BigWorld.screenSize()), _ui_scale(),
             breakpoint_name(), width_breakpoint(), _panel_width(),
             _panel_layout(), win), '')
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Geometry log failed: %s' % e, '')


def _on_view_command(*args):
    """The page says which view the player switched to; remember it.

    Only the page knows this: the two buttons are its own and nothing on the
    Python side sees the click. It is written to disk as it happens rather
    than when the panel closes, because the panel is not always closed -- a
    battle or a client that stops takes it away without a word."""
    mode = None
    try:
        arg = args[0] if args else None
        if hasattr(arg, 'get'):
            arg = arg.get('view')
        if arg:
            mode = str(arg)
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'View command parse error: %s' % str(e), '')
    if mode not in ('list', 'grid'):
        BigWorld.logInfo('StyleCatalogue', 'View command: ignoring %r' % (mode,), '')
        return
    from gui.mods.style_catalogue import settings
    settings.put('view', mode)


def _on_favourite_command(*args):
    """The page says a star was clicked; remember it.

    Written to disk as it happens, for the same reason the view preference
    is: a battle or a client that stops takes the panel away without a word,
    and a star the player set an hour ago should not go with it.

    The state is deliberately not republished afterwards. The page has
    already drawn the star, and a fresh state would rebuild the list under
    the player's cursor and send it back to the top. Within a session the
    page is the one that knows; the file is read again when the panel opens."""
    style_id = None
    on = True
    try:
        arg = args[0] if args else None
        if hasattr(arg, 'get'):
            on = bool(int(arg.get('on') or 0))
            arg = arg.get('id')
        if arg:
            style_id = int(arg)
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Favourite command parse error: %s' % str(e), '')
    if style_id is None:
        return
    from gui.mods.style_catalogue import settings
    settings.set_favourite(style_id, on)


def _on_close_command(*args):
    set_panel_shown(False)


def _on_store_command(*args):
    """The page's Store button: open the game's own Store on its styles
    section. The mod reads nothing from the Store and buys nothing."""
    is_3d = False
    for arg in args:
        if isinstance(arg, dict):
            is_3d = bool(arg.get('is3d'))
        elif isinstance(arg, bool):
            is_3d = arg
    try:
        from gui.mods.style_catalogue import core
        core.open_store(is_3d)
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Store command failed: %s' % str(e), '')


def _get_parent_window():
    try:
        from helpers import dependency
        from skeletons.gui.impl import IGuiLoader
        gui_loader = dependency.instance(IGuiLoader)
        if gui_loader and gui_loader.windowsManager:
            parent = gui_loader.windowsManager.getMainWindow()
            if parent is not None:
                return parent
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'getMainWindow failed: %s' % str(e), '')
    return None


def _create_window():
    global _window, _view, _model, _parent_size
    if _window is not None:
        return
    try:
        from gui.impl.gen import R
        from frameworks.wulf import WindowFlags, WindowLayer

        layout_id = R.mods.style_catalogue.views.main()
        if not layout_id:
            BigWorld.logInfo('StyleCatalogue', 'Layout resource ID not found.', '')
            return

        _view, _model = _build_view(layout_id)

        parent = _get_parent_window()
        if parent is not None:
            _parent_size = tuple(parent.size)
            BigWorld.logInfo('StyleCatalogue', 'Parent window found, size=%s' % repr(_parent_size), '')
        else:
            BigWorld.logInfo('StyleCatalogue', 'No parent window, using defaults.', '')

        try:
            from gui.impl.pub.window_impl import WindowImpl
            kwargs = dict(
                content=_view,
                layer=WindowLayer.WINDOW,
                name='StyleCatalogue',
            )
            if parent is not None:
                kwargs['parent'] = parent
            _window = WindowImpl(WindowFlags.WINDOW, **kwargs)
            BigWorld.logInfo('StyleCatalogue', 'Using WindowImpl (WINDOW flag, layer WINDOW).', '')
        except Exception as e:
            BigWorld.logInfo('StyleCatalogue', 'WindowImpl failed: %s, using Window.' % str(e), '')
            from frameworks.wulf.windows_system.window import WindowSettings
            from frameworks.wulf import Window
            ws = WindowSettings()
            ws.flags = WindowFlags.WINDOW
            ws.layer = WindowLayer.WINDOW
            ws.content = _view
            ws.name = 'StyleCatalogue'
            if parent is not None:
                ws.parent = parent
            _window = Window(ws)

        _window.onReady += _on_window_ready
        _window.load()
        BigWorld.logInfo('StyleCatalogue', 'Window created.', '')

    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Window creation failed: %s' % str(e), '')
        import traceback
        BigWorld.logInfo('StyleCatalogue', traceback.format_exc(), '')


def _settle_hidden():
    # A window reports "hidden" when it becomes ready and turns visible by
    # itself a moment later, so the check is repeated for a few seconds.
    for delay in (0.0, 0.2, 1.0, 3.0):
        BigWorld.callback(delay, _hide_unwanted)


def _hide_unwanted():
    global _panel_visible
    try:
        if _window is not None and not _panel_wanted and not _window.isHidden():
            _window.hide(False)
            BigWorld.logInfo('StyleCatalogue', 'Window hidden after load.', '')
        _panel_visible = _is_panel_shown()
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Hide after load failed: %s' % str(e), '')


def _is_panel_shown():
    """Ask the window itself: it is visible from the moment it loads."""
    try:
        return _window is not None and not _window.isHidden()
    except Exception:
        return False


def toggle():
    set_panel_shown(not _is_panel_shown())


def set_panel_shown(shown):
    global _window, _panel_visible, _panel_wanted, _open_count
    _panel_wanted = shown
    try:
        if _window is None:
            if not shown:
                return
            BigWorld.logInfo('StyleCatalogue', 'Window is missing, recreating.', '')
            _create_window()
            if _window is None:
                return
        if shown and _window.isHidden():
            _window.show(False)
            _open_count += 1
            BigWorld.logInfo('StyleCatalogue', 'Window SHOWN (no focus).', '')
            BigWorld.callback(0.0, _refresh_on_show)
        elif not shown and not _window.isHidden():
            _window.hide(False)
            BigWorld.logInfo('StyleCatalogue', 'Window HIDDEN.', '')
    except Exception as e:
        # The window can be gone after the lobby changes screens: build it again.
        BigWorld.logInfo('StyleCatalogue', 'Toggle error: %s, recreating window.' % str(e), '')
        _window = None
        if shown:
            _create_window()
    _panel_visible = _is_panel_shown()
    # The garage hexagon follows the panel: open plate while it is up, and
    # gone altogether once the preview screen takes the garage's place.
    try:
        from gui.mods.style_catalogue import menu_button
        menu_button.sync()
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Button sync failed: %s' % str(e), '')
    if not shown:
        _heading('hide')
        # Closing the panel leaves the preview screen: back to the garage.
        try:
            from gui.mods.style_catalogue import core
            core.preview_style(None)
        except Exception as e:
            BigWorld.logInfo('StyleCatalogue', 'Return to garage failed: %s' % str(e), '')


def _refresh_on_show():
    try:
        from gui.mods.style_catalogue import core
        core.refresh()
        if _is_panel_shown():
            core.open_default_preview(_current_styles)
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Refresh on show failed: %s' % str(e), '')


def _install_key_handler():
    global _key_hook, _key_hook_next, _keys_active
    _keys_active = True
    if _key_hook is not None:
        return
    try:
        import game
        import Keys
        _orig = game.handleKeyEvent

        def _hooked(event):
            try:
                if _keys_active and event.isKeyDown() and not event.isRepeatedEvent():
                    if event.key == Keys.KEY_ESCAPE and _is_panel_shown():
                        # Esc leaves the mod as its close button does: the
                        # panel and the preview screen go together.
                        set_panel_shown(False)
                        return True
            except Exception:
                pass
            return _orig(event)

        game.handleKeyEvent = _hooked
        _key_hook = _hooked
        _key_hook_next = _orig
        BigWorld.logInfo('StyleCatalogue', 'ESC key handler registered.', '')
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Key handler failed: %s' % str(e), '')


def _remove_key_handler():
    """Leaving the garage: the keys are the game's again. If another mod has
    put its handler in front of ours since, ours stays and passes every key on."""
    global _key_hook, _key_hook_next, _keys_active
    _keys_active = False
    if _key_hook is None:
        return
    try:
        import game
        if game.handleKeyEvent is _key_hook:
            game.handleKeyEvent = _key_hook_next
            _key_hook = None
            _key_hook_next = None
            BigWorld.logInfo('StyleCatalogue', 'ESC key handler removed.', '')
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Key handler removal failed: %s' % str(e), '')


def _on_window_ready(*args, **kwargs):
    global _panel_visible
    if _window is None:
        return
    try:
        BigWorld.logInfo('StyleCatalogue', 'Window ready. flags=%s layer=%s size=%s' % (
            repr(_window.windowFlags), repr(_window.layer), repr(_window.size)), '')
        _position_window()
        _panel_visible = _is_panel_shown()
        _settle_hidden()
        BigWorld.logInfo('StyleCatalogue', 'Window positioned and ready.', '')
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Window ready error: %s' % str(e), '')
        import traceback
        BigWorld.logInfo('StyleCatalogue', traceback.format_exc(), '')


def _position_window():
    if _window is None:
        return
    try:
        parent_w, parent_h = _screen_size()
        win_w, win_h = _window.size
        x = max(0, parent_w - win_w)
        y = _panel_layout()[0]
        _window.move(x, y)
        BigWorld.logInfo('StyleCatalogue', 'Positioned at (%d, %d), win size=(%d, %d), parent=(%d, %d)' % (
            x, y, win_w, win_h, parent_w, parent_h), '')
        _log_geometry('placing the panel')
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Position error: %s' % str(e), '')


def relayout():
    """The screen changed shape: lay the panel out for the new one.

    The page sizes itself from the interface scale and from the height the
    state carries, so a new shape has to be published before the window is
    moved. Only that republish is guarded: the view's own width settles a
    moment after the page resizes itself, so the move is repeated whether
    or not the screen looks different.
    """
    global _placed, _parent_size
    if _window is None:
        return
    try:
        # The cached parent size is a fallback for the moments when the main
        # window reports nothing; it was read when the panel was built, so
        # it is the first thing the new screen makes wrong.
        parent = _get_parent_window()
        if parent is not None:
            size = tuple(parent.size)
            if size and len(size) == 2 and size[0] > 0 and size[1] > 0:
                _parent_size = size
        shape = _screen_shape()
        if shape != _placed:
            _placed = shape
            _publish_state(_current_styles)
        _position_window()
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Relayout failed: %s' % str(e), '')


def _screen_shape():
    """What the panel's size and place depend on: (scale, width, height)."""
    screen_w, screen_h = _screen_size()
    return (_ui_scale(), screen_w, screen_h)


# The hangar does not scale its layout smoothly with the screen: it steps
# through a fixed set of breakpoints, and its stylesheet gives a different
# size to the same thing in each. The table is the client's own, from
# breakpointsByType in the hangar bundle (mono/hangar/chunks/lib.js); the
# sizes are in rem, which is how the whole hangar is written.
#   (name, least width, least height)
_BREAKPOINTS = (
    ('extraSmall', 1280, 768),
    ('small', 1366, 768),
    ('medium', 1600, 900),
    ('large', 1920, 1080),
    ('extraLarge', 2560, 1440),
)


def breakpoint_name():
    """Which of the hangar's breakpoints the screen is in.

    The client counts how many breakpoints the screen's width reaches and
    how many its height reaches, and lays the hangar out by whichever side
    reaches fewer: a wide but short screen is laid out as a short one. This
    follows calculateMedia in the hangar bundle. Below the smallest
    breakpoint the client still uses its smallest layout, and so do we.

    The breakpoints are compared in rem, not pixels: the interface scale is
    px per rem, so a screen at scale 2 counts as half as wide.
    """
    scale = _ui_scale() or 1.0
    screen_w, screen_h = _screen_size()
    width_rem = screen_w / scale
    height_rem = screen_h / scale
    by_width = [b for b in _BREAKPOINTS if b[1] <= width_rem]
    by_height = [b for b in _BREAKPOINTS if b[2] <= height_rem]
    reached = by_width if len(by_width) <= len(by_height) else by_height
    return reached[-1][0] if reached else _BREAKPOINTS[0][0]


def width_breakpoint():
    """Which breakpoints the screen's width reaches, on its own.

    Parts of the lobby's chrome follow the width and ignore the height: the
    top and bottom bars are sized by the client's mediaMediumWidth,
    mediaLargeWidth and mediaExtraLargeWidth classes, which it hands out by
    width alone. Breakpoints that name a height the screen does not reach
    still give out their *Width class.
    """
    scale = _ui_scale() or 1.0
    width_rem = _screen_size()[0] / scale
    reached = [b for b in _BREAKPOINTS if b[1] <= width_rem]
    return reached[-1][0] if reached else _BREAKPOINTS[0][0]


def _settings_scale():
    """The interface scale as the settings report it."""
    try:
        from helpers import dependency
        from skeletons.account_helpers.settings_core import ISettingsCore
        scale = float(dependency.instance(ISettingsCore).interfaceScale.get())
        return scale if scale > 0 else 1.0
    except Exception:
        return 1.0


def _ui_scale():
    """Pixels per rem: the number every size and place in the mod is built on.

    The settings are asked first, because something has to answer before the
    page exists. But the settings are not the last word: the page is drawn by
    the renderer, and on at least one 4K screen the renderer used a
    noticeably smaller scale than the settings reported. The mod sized the
    window from the settings and the page drew about a third narrower inside
    it, which left a band of empty screen between the panel and the right
    edge it was supposed to be flush with.

    The page measures its own scale and reports it (`onGeometry`), and from
    then on that is what is used: it is the renderer's own number, so it
    cannot disagree with what the player sees. Where the two agree -- every
    screen this was developed on, all at scale 1.0 -- nothing changes.
    """
    if _page_scale is not None:
        return _page_scale
    return _settings_scale()


def _panel_width():
    """How wide the panel is in pixels, for the screen it is on."""
    return int(round(_PANEL_WIDTH[width_breakpoint()] * _ui_scale()))


def _grid_columns():
    """How many columns of pictures the grid view lays out."""
    return _GRID_COLUMNS[width_breakpoint()]


def _chosen_view():
    """The view the player last switched to: 'list' or 'grid'.

    A new player has chosen nothing, and the list is what they get: it is
    the view that says the most about a style, and the grid is the one you
    go looking for once the list is in your way."""
    from gui.mods.style_catalogue import settings
    mode = settings.get('view', 'list')
    return mode if mode in ('list', 'grid') else 'list'


def _favourites():
    """The ids of the styles the player has starred."""
    from gui.mods.style_catalogue import settings
    return settings.favourites()


def _panel_layout():
    """(top, height) of the panel in pixels: between the top and bottom bars."""
    scale = _ui_scale()
    where = width_breakpoint()
    top = int(round(_TOP_BAR[where] * scale))
    foot = int(round((_BOTTOM_BAR[where] + _BOTTOM_CLEAR) * scale))
    height = _screen_size()[1] - top - foot
    return top, max(int(round(360 * scale)), height)


def _screen_size():
    # The main window reports (0, 0) while the garage is still loading.
    sizes = []
    try:
        parent = _get_parent_window()
        if parent is not None:
            sizes.append(tuple(parent.size))
    except Exception:
        pass
    sizes.append(_parent_size)
    try:
        sizes.append(tuple(BigWorld.screenSize()))
    except Exception:
        pass
    for size in sizes:
        if size and len(size) == 2 and size[0] > 0 and size[1] > 0:
            return int(size[0]), int(size[1])
    return 1920, 1080


def _get_data_dir():
    """The mod's own folder under res_mods/<client version>.

    Nothing the page reads lives here any more: it is where greeting keeps
    _seen.json, the one note the mod writes to disk."""
    global _data_dir
    if _data_dir is not None:
        return _data_dir
    version_dir = _find_res_mods_version_dir()
    if version_dir:
        _data_dir = os.path.join(version_dir, 'gui', 'gameface', 'style_catalogue')
    return _data_dir


def _find_res_mods_version_dir():
    # The first folder on the game's resource path is res_mods/<version>.
    try:
        import ResMgr
        path = os.path.normpath(ResMgr.resolveToAbsolutePath('.'))
        if os.path.isdir(path) and os.path.basename(os.path.dirname(path)) == 'res_mods':
            return path
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Resource path lookup failed: %s' % str(e), '')
    # Otherwise the newest version folder under res_mods of the game folder
    # (the game runs with its own folder as the working directory).
    res_mods = os.path.join(os.getcwd(), 'res_mods')
    if os.path.isdir(res_mods):
        for entry in sorted(os.listdir(res_mods), reverse=True):
            full = os.path.join(res_mods, entry)
            if os.path.isdir(full) and entry[:1].isdigit():
                return full
    return None
