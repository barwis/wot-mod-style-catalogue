# -*- coding: utf-8 -*-
"""
The tank's heading (tier, class, name, experience) at the top of the preview
screen, as the garage shows it. The game's preview screen has none, so this
is a small window of its own; it is shown and hidden together with the panel.
"""
from __future__ import print_function

import json
import BigWorld

_window = None
_model = None
_wanted = False
_payload = '{}'
# What the heading last said, so it can be built again for a new screen.
_data = None
# The shape of the screen it was last laid out for: (scale, width, height).
_placed = None

# Size and place at interface scale 1: centred, where the garage has it.
_WIDTH = 760
_HEIGHT = 100
_TOP = 140


def _log(msg):
    BigWorld.logInfo('StyleCatalogue', 'Heading: %s' % msg, '')


def info(vehicle):
    """What the heading says about a vehicle."""
    from helpers import int2roman
    xp = u''
    try:
        if vehicle.isInInventory:
            from gui.impl import backport
            xp = backport.getIntegralFormat(int(vehicle.xp))
            if not isinstance(xp, unicode):
                xp = xp.decode('utf-8', 'replace')
    except Exception as e:
        _log('experience unavailable: %s' % e)
    role, role_name = _role(vehicle)
    return {
        'tier': int2roman(int(vehicle.level)),
        'type': str(vehicle.type),
        'typeName': _text(getattr(vehicle, 'typeUserName', u'')),
        'elite': bool(vehicle.isElite),
        'premium': bool(vehicle.isPremium),
        'name': _text(vehicle.shortUserName),
        'role': role,
        'roleName': role_name,
        'xp': xp,
    }


def _text(value):
    if value is None:
        return u''
    if isinstance(value, unicode):
        return value
    return str(value).decode('utf-8', 'replace')


# Roles the game has an icon for; an SPG, for one, has none.
_ROLE_CLASSES = ('LT', 'MT', 'HT', 'ATSPG')


def _role(vehicle):
    """(icon name, display name) of the vehicle's role, e.g.
    ('role_MT_support', u'Support Medium Tank'); empty when it has none."""
    try:
        label = getattr(vehicle, 'roleLabel', None)
        if not label or len(label.split('_')) != 3 or label.split('_')[1] not in _ROLE_CLASSES:
            return u'', u''
        from gui.impl import backport
        from gui.impl.gen import R
        names = R.strings.menu.roleExp
        group = backport.text(names.roleGroupName.dyn(label)())
        name = backport.text(names.roleName.dyn(label)(), groupName=group)
        return _text(label), _text(name or group)
    except Exception as e:
        _log('role unavailable: %s' % e)
        return u'', u''


def create():
    """Build the window, hidden. Safe to call again."""
    global _window, _model
    if _window is not None:
        return
    try:
        from gui.impl.gen import R
        from frameworks.wulf import ViewFlags, ViewModel, ViewSettings, WindowFlags, WindowLayer
        from gui.impl.pub.view_impl import ViewImpl
        from gui.impl.pub.window_impl import WindowImpl
        from gui.mods.style_catalogue import ui_bridge

        try:
            layout_id = R.mods.style_catalogue.views.heading()
        except Exception:
            layout_id = None
        if not layout_id:
            # The game learns of a new view when it starts.
            _log('view is not registered yet: it appears after the game is restarted.')
            return

        class _HeadingModel(ViewModel):

            def __init__(self, payload):
                self._initial_payload = payload
                super(_HeadingModel, self).__init__(properties=1, commands=0)

            def _initialize(self):
                super(_HeadingModel, self)._initialize()
                self._addStringProperty('payload', self._initial_payload)

            def setPayload(self, value):
                self._setString(0, value)

        _model = _HeadingModel(_payload)
        view = ViewImpl(ViewSettings(layoutID=layout_id, flags=ViewFlags.VIEW, model=_model))
        kwargs = dict(content=view, layer=WindowLayer.WINDOW, name='StyleCatalogueHeading')
        parent = ui_bridge._get_parent_window()
        if parent is not None:
            kwargs['parent'] = parent
        _window = WindowImpl(WindowFlags.WINDOW, **kwargs)
        _window.onReady += _on_ready
        _window.load()
        _log('window created.')
    except Exception as e:
        import traceback
        _log('window creation failed: %s' % e)
        _log(traceback.format_exc())
        _window = None
        _model = None


def destroy():
    global _window, _model, _wanted, _data, _placed
    _wanted = False
    _data = None
    _placed = None
    _model = None
    if _window is not None:
        try:
            _window.destroy()
        except Exception as e:
            _log('destroy error: %s' % e)
        _window = None


def show(data):
    """Show the heading for a vehicle (the dict from info())."""
    global _wanted, _payload, _data
    if not data:
        hide()
        return
    _wanted = True
    _data = data
    try:
        from gui.mods.style_catalogue import ui_bridge
        scale = ui_bridge._ui_scale()
        payload = dict(data)
        payload['width'] = int(round(_WIDTH * scale))
        payload['height'] = int(round(_HEIGHT * scale))
        payload['scale'] = scale
        # The garage switches to a smaller heading below its largest
        # breakpoint, which is the one that wants 2560x1440.
        payload['compact'] = ui_bridge.breakpoint_name() != 'extraLarge'
        _payload = json.dumps(payload, separators=(',', ':'))
        if _window is None:
            create()
        if _window is None:
            return
        if _model is not None:
            with _model.transaction() as model:
                model.setPayload(_payload)
        _place()
        if _window.isHidden():
            _window.show(False)
            _log('shown: %s %s' % (payload.get('tier'), payload.get('name', u'').encode('utf-8')))
    except Exception as e:
        import traceback
        _log('show failed: %s' % e)
        _log(traceback.format_exc())


def hide():
    global _wanted
    _wanted = False
    try:
        if _window is not None and not _window.isHidden():
            _window.hide(False)
            _log('hidden.')
    except Exception as e:
        _log('hide failed: %s' % e)


def _screen_shape():
    """What the heading's size and place depend on: (scale, width, height)."""
    from gui.mods.style_catalogue import ui_bridge
    screen_w, screen_h = ui_bridge._screen_size()[:2]
    return (ui_bridge._ui_scale(), screen_w, screen_h)


def _place():
    global _placed
    shape = _screen_shape()
    scale, screen_w, screen_h = shape
    width = int(round(_WIDTH * scale))
    _window.move(max(0, (screen_w - width) // 2), int(round(_TOP * scale)))
    _placed = shape


def relayout():
    """The screen changed shape: centre the heading on the new one.

    Its size, its place and whether it draws compact all follow the screen,
    and all three travel in the payload, so a changed screen is built again
    from the vehicle it last showed. A move on its own needs no payload.
    """
    if _window is None:
        return
    try:
        if _screen_shape() != _placed:
            if _wanted and _data:
                show(_data)
        elif _wanted:
            _place()
    except Exception as e:
        _log('relayout failed: %s' % e)


def _on_ready(*args, **kwargs):
    try:
        if _window is None:
            return
        _place()
        # A window reports "hidden" when it becomes ready and turns visible
        # by itself a moment later, so the check is repeated for a while.
        for delay in (0.0, 0.2, 1.0, 3.0):
            BigWorld.callback(delay, _settle)
    except Exception as e:
        _log('ready error: %s' % e)


def _settle():
    try:
        if _window is None:
            return
        if not _wanted and not _window.isHidden():
            _window.hide(False)
        elif _wanted:
            _place()
            if _window.isHidden():
                _window.show(False)
    except Exception as e:
        _log('settle failed: %s' % e)
