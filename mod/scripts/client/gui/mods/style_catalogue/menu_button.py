# -*- coding: utf-8 -*-
"""
The catalogue's hexagon in the garage, beside the game's own crew, vehicle
and customization buttons.

The game's three buttons are a closed set: they live in the client's
compiled hangar bundle, which names them in a fixed table and refuses an
id it does not know. A mod cannot add a fourth to that row. This is a
small window of our own, placed at the end of the row and drawn with the
game's own hexagon art, so it reads as part of it.

Because it only sits beside the row rather than in it, its place has to be
computed. The constants below were measured in the garage; everything else
follows the screen size and the interface scale.
"""
from __future__ import print_function

import json
import BigWorld

_window = None
_model = None
_payload = '{}'
_wanted = False

# The garage lays its row out with `justify-content: center`, so the three
# buttons are centred rather than anchored to an edge: crew, vehicle and
# customization sit at the centre minus one spacing, the centre, and the
# centre plus one. Ours is the fourth, at the centre plus two.
#
# Measured in the garage at interface scale 1, on a 3440x1440 screen: the
# three hexagon centres came out at x = 1645.6, 1719.6 and 1793.5, all on
# y = 921.1, which is 518.9 above the foot of a 1440 screen.
#
# _PLATE is the plate art's box, not the hexagon drawn in it: in every size
# the game ships, the hexagon fills 0.533 by 0.600 of a square canvas and
# the rest is transparent, so a 120 box draws a 64 by 72 hexagon. The
# client lays the row out in rem and asks for 96rem; one rem is 1.25 pixels
# in the hangar, which is how 96rem becomes the 120 measured here.
#   _PLATE     the width and height of one hexagon plate's art box
#   _SPACING   the distance between two neighbouring hexagon centres
#   _ROW_CX    the row's centre, as a fraction of the screen's width
#   _ROW_CY    the hexagon centres' height above the foot of the screen
_PLATE = 120
_SPACING = 73.9
_ROW_CX = 0.5
_ROW_CY = 519
# Our hexagon is the fourth: two spacings right of the row's centre.
_OFFSET = 2

# The hexagon drawn in the plate art fills 0.5333 by 0.6000 of its square
# canvas; the rest is transparent. The window is that visible hexagon and
# no more. A Wulf window takes the mouse over its whole rectangle whatever
# the page says about pointer-events, so every pixel of window that is not
# hexagon is a pixel of garage the player cannot click, drag or rotate.
_HEX_W = 0.5333
_HEX_H = 0.6000

# The hover explanation is the game's own tooltip, not one of ours: same
# chrome, same type, same fade. These are its words.
_TIP_HEADER = u'Style Catalogue'
_TIP_BODY = (u'Browse every style in the game, preview it on this tank, '
             u'and apply or buy it.')
# The game waits this long before showing a tooltip: the showDelay default
# of useTooltip in the client's own mono/hangar/chunks/lib.js.
_TIP_DELAY = 0.4

# The garage's own state in the lobby's state machine, as the client
# reports it: `subScope/subLayer/hangar/{root}`. Every other screen is a
# state of its own, so matching on this prefix is what keeps the hexagon
# in the garage and out of the rest of the lobby.
_HANGAR_STATE = 'subScope/subLayer/hangar'

_subscribed = False
_tip_window = None
_tip_timer = None
# Where the window was last put, so a page coordinate can be turned into a
# screen one for the tooltip.
_win_left = 0
_win_top = 0


def _log(msg):
    BigWorld.logInfo('StyleCatalogue', 'Button: %s' % msg, '')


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
            layout_id = R.mods.style_catalogue.views.button()
        except Exception:
            layout_id = None
        if not layout_id:
            # The game learns of a new view when it starts.
            _log('view is not registered yet: it appears after the game is restarted.')
            return

        class _ButtonModel(ViewModel):

            def __init__(self, payload):
                self._initial_payload = payload
                super(_ButtonModel, self).__init__(properties=1, commands=2)

            def _initialize(self):
                super(_ButtonModel, self)._initialize()
                self._addStringProperty('payload', self._initial_payload)
                self.onClick = self._addCommand('onClick')
                self.onHover = self._addCommand('onHover')

            def setPayload(self, value):
                self._setString(0, value)

        _model = _ButtonModel(_payload)
        _model.onClick += _on_click
        _model.onHover += _on_hover
        view = ViewImpl(ViewSettings(layoutID=layout_id, flags=ViewFlags.VIEW, model=_model))
        kwargs = dict(content=view, layer=WindowLayer.WINDOW, name='StyleCatalogueButton')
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
    global _window, _model, _wanted
    _wanted = False
    unsubscribe()
    _tip_hide()
    _model = None
    if _window is not None:
        try:
            _window.destroy()
        except Exception as e:
            _log('destroy error: %s' % e)
        _window = None


def _on_hover(*args):
    """The page reports the mouse arriving on the hexagon or leaving it."""
    try:
        arg = args[0] if args else None
        over = False
        x = y = 0
        if hasattr(arg, 'get'):
            over = str(arg.get('over')) in ('1', 'True', 'true')
            x = int(float(arg.get('x') or 0))
            y = int(float(arg.get('y') or 0))
        if over:
            _tip_later(x, y)
        else:
            _tip_hide()
    except Exception as e:
        _log('hover failed: %s' % e)


def _tip_later(x, y):
    """Wait as long as the game waits, then show its tooltip."""
    global _tip_timer
    _tip_cancel()
    _tip_timer = BigWorld.callback(_TIP_DELAY, lambda: _tip_show(x, y))


def _tip_cancel():
    global _tip_timer
    if _tip_timer is not None:
        try:
            BigWorld.cancelCallback(_tip_timer)
        except Exception:
            pass
        _tip_timer = None


def _tip_show(x, y):
    """The game's own tooltip, with our words in it.

    DecoratedTooltipWindow wraps the content in the client's TooltipWindow,
    so the panel, the type and the fade are the game's, not a copy of them.
    """
    global _tip_window, _tip_timer
    _tip_timer = None
    if _tip_window is not None:
        return
    try:
        from gui.impl.backport.backport_tooltip import DecoratedTooltipWindow
        from gui.impl.pub.tooltip_window import SimpleTooltipContent
        from gui.impl.gen import R
        from gui.mods.style_catalogue import ui_bridge
        content = SimpleTooltipContent(
            R.views.common.tooltip_window.simple_tooltip_content.SimpleTooltipContent(),
            header=_TIP_HEADER, body=_TIP_BODY)
        _tip_window = DecoratedTooltipWindow(
            content=content, parent=ui_bridge._get_parent_window())
        _tip_window.load()
        # The page gives the mouse inside the window; the tooltip wants it
        # on the screen, and the game puts its own at the pointer too.
        _tip_window.move(_win_left + x, _win_top + y)
    except Exception as e:
        _tip_window = None
        _log('tooltip failed: %s' % e)


def _tip_hide():
    """Take the tooltip away: the mouse left, or the hexagon is going."""
    global _tip_window
    _tip_cancel()
    if _tip_window is not None:
        try:
            _tip_window.destroy()
        except Exception as e:
            _log('tooltip close failed: %s' % e)
        _tip_window = None


def _on_click(*args):
    """The hexagon was clicked: open or close the catalogue."""
    try:
        from gui.mods.style_catalogue import ui_bridge
        ui_bridge.toggle()
    except Exception as e:
        _log('click failed: %s' % e)


def _machine():
    """The lobby's state machine, which knows what screen is in front."""
    try:
        from gui.lobby_state_machine.router import getLobbyStateMachine
        return getLobbyStateMachine()
    except Exception:
        return None


def _in_hangar():
    """True only on the garage itself.

    The hangar view stays loaded under everything, so asking whether it
    exists always says yes; what distinguishes the screens is the lobby's
    visible state. In the garage that is `subScope/subLayer/hangar/{root}`,
    while the awards screen, the Christmas tree glade, the tech tree and
    the rest each have their own. Our hexagon belongs to the garage, so it
    follows that state and nothing else.
    """
    machine = _machine()
    if machine is None:
        # Without the state machine, fall back on showing it: a hexagon in
        # the wrong place is a smaller fault than no hexagon at all.
        return True
    try:
        state = machine.visibleState
    except Exception:
        return True
    state_id = getattr(state, 'STATE_ID', None) or ''
    return state_id.startswith(_HANGAR_STATE)


def subscribe():
    """Follow the screen: the garage's own row appears and goes with it."""
    global _subscribed
    if _subscribed:
        return
    machine = _machine()
    if machine is None:
        return
    try:
        machine.onVisibleRouteChanged += _on_route_changed
        _subscribed = True
    except Exception as e:
        _log('route listener failed: %s' % e)


def unsubscribe():
    global _subscribed
    if not _subscribed:
        return
    machine = _machine()
    _subscribed = False
    if machine is None:
        return
    try:
        machine.onVisibleRouteChanged -= _on_route_changed
    except Exception as e:
        _log('route listener removal failed: %s' % e)


def _on_route_changed(*args, **kwargs):
    sync()


def sync():
    """Show the hexagon whenever the garage's own row is there, and hide it
    with the row. Opening a style's preview screen replaces the garage, so
    the button goes with it; the panel alone (a tank wearing no style) leaves
    the garage up, and then the hexagon stays and shows its opened plate."""
    try:
        from gui.mods.style_catalogue import preview_screen
        from gui.mods.style_catalogue import ui_bridge
        subscribe()
        in_garage = _in_hangar()
        try:
            in_garage = in_garage and not preview_screen.is_active()
        except Exception:
            pass
        if in_garage:
            show(ui_bridge._is_panel_shown())
        else:
            hide()
    except Exception as e:
        _log('sync failed: %s' % e)


def show(panel_open):
    """Put the hexagon up, drawn open or closed."""
    global _wanted, _payload
    _wanted = True
    try:
        from gui.mods.style_catalogue import ui_bridge
        scale = ui_bridge._ui_scale()
        payload = {
            'size': int(round(_PLATE * scale)),
            'width': _hex_w(scale),
            'height': _hex_h(scale),
            'scale': scale,
            'open': bool(panel_open),
        }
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
            _log('shown.')
    except Exception as e:
        import traceback
        _log('show failed: %s' % e)
        _log(traceback.format_exc())


def hide():
    global _wanted
    _wanted = False
    _tip_hide()
    try:
        if _window is not None and not _window.isHidden():
            _window.hide(False)
            _log('hidden.')
    except Exception as e:
        _log('hide failed: %s' % e)


def _hex_w(scale):
    return int(round(_PLATE * _HEX_W * scale))


def _hex_h(scale):
    return int(round(_PLATE * _HEX_H * scale))


def _place():
    """Fourth in the row, two spacings right of the row's centre."""
    global _win_left, _win_top
    from gui.mods.style_catalogue import ui_bridge
    scale = ui_bridge._ui_scale()
    screen_w, screen_h = ui_bridge._screen_size()
    # Where our hexagon's centre belongs on the screen.
    centre_x = screen_w * _ROW_CX + _OFFSET * _SPACING * scale
    centre_y = screen_h - _ROW_CY * scale
    _win_left = max(0, int(round(centre_x - _hex_w(scale) / 2.0)))
    _win_top = max(0, int(round(centre_y - _hex_h(scale) / 2.0)))
    _window.move(_win_left, _win_top)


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
