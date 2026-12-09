# -*- coding: utf-8 -*-
"""
UI Bridge - Wulf Window overlay for the Styles Browser panel.
Toggle with F9 key. The style catalogue is loaded once from _data.js;
per-vehicle state and UI commands go through the Wulf view model.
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
_current_styles = []
# How many times the panel was opened: the page starts each opening on the
# Owned tab.
_open_count = 0
_data_dir = None
# The F9 and Esc keys: our handler and the one it stands in front of. It is
# installed while the garage is up and taken out again for battle.
_key_hook = None
_key_hook_next = None
_keys_active = False
_panel_visible = False
# The panel starts closed every time the garage loads: opening it also
# opens the preview screen, which must not happen by itself.
_panel_wanted = False
_parent_size = None

_PANEL_WIDTH = 420
# The panel stays clear of the lobby's top bar (currencies) and bottom bar
# (server, settings, notifications). Heights at interface scale 1.
_TOP_BAR = 88
_BOTTOM_BAR = 72


def create(styles):
    global _current_styles
    _current_styles = styles
    _write_data(styles)
    _publish_state(styles)
    _install_key_handler()
    _create_window()
    _heading('create')


def push_styles(styles):
    global _current_styles
    _current_styles = styles
    _write_data(styles)


def destroy():
    global _window, _view, _model, _panel_visible
    global _panel_wanted
    _panel_visible = False
    _panel_wanted = False
    _model = None
    _heading('destroy')
    if _window is not None:
        try:
            _window.destroy()
        except Exception as e:
            BigWorld.logInfo('StylesBrowser', 'Window destroy error: %s' % str(e), '')
        _window = None
        _view = None
    _remove_key_handler()
    BigWorld.logInfo('StylesBrowser', 'UI bridge destroyed.', '')


def update(styles):
    push_styles(styles)
    _publish_state(styles)


def _build_state(styles):
    from gui.mods.styles_browser import styles_data
    applied = None
    incompatible = []
    specific = []
    owned = {}
    shop = {}
    for style in styles:
        if style.get('is_applied'):
            applied = style['id']
        if not style.get('is_for_current_vehicle', True):
            incompatible.append(style['id'])
        if style.get('is_specific'):
            specific.append(style['id'])
        if style.get('owned_count'):
            owned[style['id']] = style['owned_count']
        offers = style.get('offers')
        if style.get('in_shop') and offers:
            # currency (g, c, b), price, price before a discount, affordable,
            # battles of a rental, items in a bundle, where (x: the
            # customization screen, s: the Store)
            shop[style['id']] = [[
                {'gold': 'g', 'credits': 'c', 'bonds': 'b'}.get(offer['currency'], 'g'),
                offer['price'], offer.get('full', 0),
                1 if offer.get('affordable', True) else 0,
                offer.get('rent', 0), offer.get('bundle', 0),
                'x' if offer.get('kind') == 'exterior' else 's',
            ] for offer in offers[:4]]
    return json.dumps({
        'vehicle': styles_data.get_current_vehicle_name(),
        'applied': applied,
        'incompatible': incompatible,
        'specific': specific,
        'owned': owned,
        'shop': shop,
        'store': _store_status(),
        'opened': _open_count,
        'height': _panel_layout()[1],
    }, separators=(',', ':'))


def _store_status():
    """Whether the Store's offers are in: [status, why not]."""
    try:
        from gui.mods.styles_browser import store
        status, error = store.status()
        return [status, error]
    except Exception as e:
        return ['error', u'%s' % e]


def _publish_state(styles):
    global _state_json
    try:
        _state_json = _build_state(styles)
        if _model is not None:
            with _model.transaction() as model:
                model.setPayload(_state_json)
        BigWorld.logInfo('StylesBrowser', 'Published state (%d bytes, model=%s)' % (
            len(_state_json), _model is not None), '')
    except Exception as e:
        BigWorld.logInfo('StylesBrowser', 'Publish state failed: %s' % str(e), '')


def publish_detail(detail):
    """Details of the style on the preview screen; None when it is closed."""
    global _detail_json
    try:
        _detail_json = json.dumps(detail or {}, separators=(',', ':'))
        if _model is not None:
            with _model.transaction() as model:
                model.setDetail(_detail_json)
    except Exception as e:
        BigWorld.logInfo('StylesBrowser', 'Publish detail failed: %s' % str(e), '')
    # The tank's heading goes with the preview screen the panel belongs to.
    if detail and detail.get('heading') and _panel_wanted:
        _heading('show', detail['heading'])
    else:
        _heading('hide')


def _heading(action, *args):
    try:
        from gui.mods.styles_browser import heading
        getattr(heading, action)(*args)
    except Exception as e:
        BigWorld.logInfo('StylesBrowser', 'Heading %s failed: %s' % (action, str(e)), '')


def _build_view(layout_id):
    from frameworks.wulf import ViewFlags, ViewModel, ViewSettings
    from gui.impl.pub.view_impl import ViewImpl

    class _StylesModel(ViewModel):

        def __init__(self, payload, detail):
            self._initial_payload = payload
            self._initial_detail = detail
            super(_StylesModel, self).__init__(properties=2, commands=3)

        def _initialize(self):
            super(_StylesModel, self)._initialize()
            self._addStringProperty('payload', self._initial_payload)
            self._addStringProperty('detail', self._initial_detail)
            self.onPreview = self._addCommand('onPreview')
            self.onClose = self._addCommand('onClose')
            self.onApply = self._addCommand('onApply')

        def setPayload(self, value):
            self._setString(0, value)

        def setDetail(self, value):
            self._setString(1, value)

    model = _StylesModel(_state_json, _detail_json)
    model.onPreview += _on_preview_command
    model.onClose += _on_close_command
    model.onApply += _on_apply_command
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
        BigWorld.logInfo('StylesBrowser', 'Preview command parse error: %s' % str(e), '')
    BigWorld.logInfo('StylesBrowser', 'Preview command: args=%r -> %r' % (args, style_id), '')
    from gui.mods.styles_browser import core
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
        BigWorld.logInfo('StylesBrowser', 'Apply command parse error: %s' % str(e), '')
    BigWorld.logInfo('StylesBrowser', 'Apply command: args=%r -> %r, button %r' % (args, style_id, which), '')
    from gui.mods.styles_browser import core
    core.apply_style(style_id, which)


def _on_close_command(*args):
    set_panel_shown(False)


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
        BigWorld.logInfo('StylesBrowser', 'getMainWindow failed: %s' % str(e), '')
    return None


def _create_window():
    global _window, _view, _model, _parent_size
    if _window is not None:
        return
    try:
        from gui.impl.gen import R
        from frameworks.wulf import WindowFlags, WindowLayer

        layout_id = R.mods.styles_browser.views.main()
        if not layout_id:
            BigWorld.logInfo('StylesBrowser', 'Layout resource ID not found.', '')
            return

        _view, _model = _build_view(layout_id)

        parent = _get_parent_window()
        if parent is not None:
            _parent_size = tuple(parent.size)
            BigWorld.logInfo('StylesBrowser', 'Parent window found, size=%s' % repr(_parent_size), '')
        else:
            BigWorld.logInfo('StylesBrowser', 'No parent window, using defaults.', '')

        try:
            from gui.impl.pub.window_impl import WindowImpl
            kwargs = dict(
                content=_view,
                layer=WindowLayer.WINDOW,
                name='StylesBrowser',
            )
            if parent is not None:
                kwargs['parent'] = parent
            _window = WindowImpl(WindowFlags.WINDOW, **kwargs)
            BigWorld.logInfo('StylesBrowser', 'Using WindowImpl (WINDOW flag, layer WINDOW).', '')
        except Exception as e:
            BigWorld.logInfo('StylesBrowser', 'WindowImpl failed: %s, using Window.' % str(e), '')
            from frameworks.wulf.windows_system.window import WindowSettings
            from frameworks.wulf import Window
            ws = WindowSettings()
            ws.flags = WindowFlags.WINDOW
            ws.layer = WindowLayer.WINDOW
            ws.content = _view
            ws.name = 'StylesBrowser'
            if parent is not None:
                ws.parent = parent
            _window = Window(ws)

        _window.onReady += _on_window_ready
        _window.load()
        BigWorld.logInfo('StylesBrowser', 'Window created. Press F9 to open.', '')

    except Exception as e:
        BigWorld.logInfo('StylesBrowser', 'Window creation failed: %s' % str(e), '')
        import traceback
        BigWorld.logInfo('StylesBrowser', traceback.format_exc(), '')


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
            BigWorld.logInfo('StylesBrowser', 'Window hidden after load.', '')
        _panel_visible = _is_panel_shown()
    except Exception as e:
        BigWorld.logInfo('StylesBrowser', 'Hide after load failed: %s' % str(e), '')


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
            BigWorld.logInfo('StylesBrowser', 'Window is missing, recreating.', '')
            _create_window()
            if _window is None:
                return
        if shown and _window.isHidden():
            _window.show(False)
            _open_count += 1
            BigWorld.logInfo('StylesBrowser', 'Window SHOWN (no focus).', '')
            BigWorld.callback(0.0, _refresh_on_show)
        elif not shown and not _window.isHidden():
            _window.hide(False)
            BigWorld.logInfo('StylesBrowser', 'Window HIDDEN.', '')
    except Exception as e:
        # The window can be gone after the lobby changes screens: build it again.
        BigWorld.logInfo('StylesBrowser', 'Toggle error: %s, recreating window.' % str(e), '')
        _window = None
        if shown:
            _create_window()
    _panel_visible = _is_panel_shown()
    if not shown:
        _heading('hide')
        # Closing the panel leaves the preview screen: back to the garage.
        try:
            from gui.mods.styles_browser import core
            core.preview_style(None)
        except Exception as e:
            BigWorld.logInfo('StylesBrowser', 'Return to garage failed: %s' % str(e), '')


def _refresh_on_show():
    try:
        from gui.mods.styles_browser import core
        core.refresh_store(False)
        core.refresh()
        if _is_panel_shown():
            core.open_default_preview(_current_styles)
    except Exception as e:
        BigWorld.logInfo('StylesBrowser', 'Refresh on show failed: %s' % str(e), '')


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
                    if event.key == Keys.KEY_F9:
                        toggle()
                        return True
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
        BigWorld.logInfo('StylesBrowser', 'F9/ESC key handler registered.', '')
    except Exception as e:
        BigWorld.logInfo('StylesBrowser', 'Key handler failed: %s' % str(e), '')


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
            BigWorld.logInfo('StylesBrowser', 'F9/ESC key handler removed.', '')
    except Exception as e:
        BigWorld.logInfo('StylesBrowser', 'Key handler removal failed: %s' % str(e), '')


def _on_window_ready(*args, **kwargs):
    global _panel_visible
    if _window is None:
        return
    try:
        BigWorld.logInfo('StylesBrowser', 'Window ready. flags=%s layer=%s size=%s' % (
            repr(_window.windowFlags), repr(_window.layer), repr(_window.size)), '')
        _position_window()
        _panel_visible = _is_panel_shown()
        _settle_hidden()
        BigWorld.logInfo('StylesBrowser', 'Window positioned and ready. F9 toggles it.', '')
    except Exception as e:
        BigWorld.logInfo('StylesBrowser', 'Window ready error: %s' % str(e), '')
        import traceback
        BigWorld.logInfo('StylesBrowser', traceback.format_exc(), '')


def _position_window():
    if _window is None:
        return
    try:
        parent_w, parent_h = _screen_size()
        win_w, win_h = _window.size
        x = max(0, parent_w - win_w)
        y = _panel_layout()[0]
        _window.move(x, y)
        BigWorld.logInfo('StylesBrowser', 'Positioned at (%d, %d), win size=(%d, %d), parent=(%d, %d)' % (
            x, y, win_w, win_h, parent_w, parent_h), '')
    except Exception as e:
        BigWorld.logInfo('StylesBrowser', 'Position error: %s' % str(e), '')


def _ui_scale():
    try:
        from helpers import dependency
        from skeletons.account_helpers.settings_core import ISettingsCore
        scale = float(dependency.instance(ISettingsCore).interfaceScale.get())
        return scale if scale > 0 else 1.0
    except Exception:
        return 1.0


def _panel_layout():
    """(top, height) of the panel in pixels: between the top and bottom bars."""
    scale = _ui_scale()
    top = int(round(_TOP_BAR * scale))
    height = _screen_size()[1] - top - int(round(_BOTTOM_BAR * scale))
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


def _write_data(styles):
    data_dir = _get_data_dir()
    if data_dir is None:
        return
    try:
        if not os.path.isdir(data_dir):
            os.makedirs(data_dir)
        payload = json.dumps(
            {'styles': styles, 'count': len(styles)},
            ensure_ascii=False,
        )
        js_path = os.path.join(data_dir, '_data.js')
        js_content = 'window.__STYLES_DATA__ = %s;\n' % payload
        with open(js_path, 'wb') as f:
            f.write(js_content.encode('utf-8'))
        BigWorld.logInfo('StylesBrowser',
                         'Wrote _data.js (%d styles)' % len(styles), '')
    except Exception as e:
        BigWorld.logInfo('StylesBrowser', 'Failed to write _data.js: %s' % str(e), '')


def _get_data_dir():
    """The folder the page reads _data.js from: the mod's own folder under
    res_mods/<client version>, which the game looks in before any package."""
    global _data_dir
    if _data_dir is not None:
        return _data_dir
    version_dir = _find_res_mods_version_dir()
    if version_dir:
        _data_dir = os.path.join(version_dir, 'gui', 'gameface', 'styles_browser')
    return _data_dir


def _find_res_mods_version_dir():
    # The first folder on the game's resource path is res_mods/<version>.
    try:
        import ResMgr
        path = os.path.normpath(ResMgr.resolveToAbsolutePath('.'))
        if os.path.isdir(path) and os.path.basename(os.path.dirname(path)) == 'res_mods':
            return path
    except Exception as e:
        BigWorld.logInfo('StylesBrowser', 'Resource path lookup failed: %s' % str(e), '')
    # Otherwise the newest version folder under res_mods of the game folder
    # (the game runs with its own folder as the working directory).
    res_mods = os.path.join(os.getcwd(), 'res_mods')
    if os.path.isdir(res_mods):
        for entry in sorted(os.listdir(res_mods), reverse=True):
            full = os.path.join(res_mods, entry)
            if os.path.isdir(full) and entry[:1].isdigit():
                return full
    return None
