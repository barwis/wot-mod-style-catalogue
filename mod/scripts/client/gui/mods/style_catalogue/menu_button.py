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
# Whether the hexagon is currently drawn grey. The page is told through the
# payload; this is kept so that a click or a hover arriving from a page that
# has not had the new payload yet can be refused.
_disabled = False

# The garage lays its row out with `justify-content: center`, so the three
# buttons are centred rather than anchored to an edge: crew, vehicle and
# customization sit at the centre minus one spacing, the centre, and the
# centre plus one. Ours is the fourth, at the centre plus two.
_ROW_CX = 0.5
_OFFSET = 2

# The row's size is not one number that scales with the screen: the hangar
# steps through breakpoints and its stylesheet gives the buttons a
# different size in each (ui_bridge.breakpoint_name). These are the
# client's own numbers, in rem, from mono/hangar/main/main.css:
#
#   .MenuButton                             width 56rem
#   .mediaLarge .MenuButton                 width 64rem
#   .mediaLarge .MenuButton + .MenuButton   margin-left 10rem
#   .MenuButton_background                  96rem
#   .mediaLarge .MenuButton_background      120rem
#
# so neighbouring centres are 56rem apart below mediaLarge and 74rem apart
# at it and above, and the plate art's box is 96rem or 120rem.
#
#   plate     the width and height of one hexagon plate's art box
#   spacing   the distance between two neighbouring hexagon centres
#   row_y     the hexagon centres' height above the foot of the screen
#
# plate and spacing are the stylesheet's. row_y is not: the row sits on top
# of the loadout panel, the carousel and the footer, each sized by the
# breakpoint in turn, so working it out would mean rebuilding the whole
# bottom of the garage. It is measured in the garage instead, from the
# middle of a hexagon's upright edge, which is its centre:
#   extraSmall  1280x768   centres on y = 414.5
#   large       1920x1080  centres on y = 648.1
#   extraLarge  3440x1440  centres on y = 921.1
# The row is anchored to the foot of the screen and every size below it is
# fixed within a breakpoint, so one measurement holds for a whole
# breakpoint however tall the screen is.
#
# small is not measured and does not need to be: the stylesheet has no
# .mediaSmall rule anywhere below the row, so a `small` screen is laid out
# exactly as an `extraSmall` one.
#
# medium is the one estimate here, from the .mediaMedium rules between it
# and extraSmall: the footer grows 18 (its icons go 24 to 32 and its
# padding 6/10 to 10/16), the loadout panel pads 4 more below itself
# (86 to 90), the row's own negative margin loosens by 3 (-8 to -5) and a
# carousel card gains 1 at the top. Worth measuring at 1600x900 when
# someone has the chance.
_ROW = {
    'extraSmall': (96, 56, 353.5),
    'small': (96, 56, 353.5),
    'medium': (96, 56, 379.5),
    'large': (120, 74, 431.9),
    'extraLarge': (120, 74, 518.9),
}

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

_subscribed = False
# Whether the hexagon is drawn inside the garage's own row, by row_button.py.
# When it is, nothing below that measures or places a window is used: the
# row's flexbox does both. The window is the fallback for a player without
# OpenWG GameFace installed.
_in_row = False
_tip_window = None
_tip_timer = None
# Where the window was last put, so a page coordinate can be turned into a
# screen one for the tooltip.
_win_left = 0
_win_top = 0
# The shape of the screen the hexagon was last placed for: (scale, width,
# height). A new resolution, a switch between full screen and window, or a
# new interface scale makes it stale, and the hexagon has to be placed again.
_placed = None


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


def destroy_window():
    """Take the standalone window away, leaving everything else alone."""
    global _window, _model, _placed
    _placed = None
    _tip_hide()
    _model = None
    if _window is not None:
        try:
            _window.destroy()
        except Exception as e:
            _log('destroy error: %s' % e)
        _window = None


def destroy():
    global _window, _model, _wanted, _placed, _in_row
    _wanted = False
    _placed = None
    # The patch itself stays on the presenter, so that a reload keeps the
    # hexagon; this only makes the next sync hand it our new callbacks.
    _in_row = False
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
        if over and not _disabled:
            _tip_later(x, y)
        else:
            # A grey hexagon says nothing, as the game's grey ones do not.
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
    if _disabled:
        return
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
    visible state. The client flags the garage's own state, and asking for
    that flag is the whole test.

    This used to match the state id against the prefix
    `subScope/subLayer/hangar`, which looked right and was not: the loadout
    screens are under the same branch, so the hexagon stayed on screen over
    the equipment screen and sat on top of it. The two states are
    `subScope/subLayer/hangar/{root}`, flagged, and
    `subScope/subLayer/hangar/loadout/equipment`, not.
    """
    machine = _machine()
    if machine is None:
        # Without the state machine, fall back on showing it: a hexagon in
        # the wrong place is a smaller fault than no hexagon at all.
        _log_state(None, True, 'no state machine')
        return True
    try:
        from gui.lobby_state_machine.states import isHangarState
        state = machine.visibleState
        answer = bool(isHangarState(state)) and _stands_where_the_row_is(state)
        _log_state(state, answer, 'hangar flag and the garage\'s own screen')
        return answer
    except Exception as e:
        _log_state(None, True, 'the screen could not be read: %s' % e)
        return True


def _stands_where_the_row_is(state):
    """Whether this screen is a garage, and not merely in the garage's place.

    The client's HANGAR flag is broader than it looks. Asked of every state
    the lobby registers, 21 of 302 carry it, and only some of them are
    garages: the flag marks a screen that stands where the garage stands,
    which the Winter Raid board, Holiday Ops, Story Mode, the vehicle hub,
    maps training and the legacy hangar all do. The hexagon was drawn over
    every one of them, because the flag alone was the whole test.

    Two marks tell a garage from a screen that merely replaced it:

    * `{root}` ends the id of the state the client generates for the garage
      with nothing on top of it -- the normal one is
      `subScope/subLayer/hangar/{root}`, and Frontline, Last Stand, Ranked
      and Fun Random each have their own. The loadout screens are siblings
      of it, not it, which is what the 0.1.2 fix turned on.
    * a view key whose name ends in `hangar` covers the garages that have no
      `{root}` of their own, Steel Hunter's and the legacy one.

    The screens that were wrongly showing the hexagon have neither: the
    Winter Raid board's view key is `gameBoard`, Holiday Ops' is
    `holidayOps`, Story Mode's is a number, and maps training has none.
    """
    try:
        state_id = state.getStateID() or ''
    except Exception:
        state_id = ''
    if state_id.endswith('/{root}'):
        return True
    try:
        key = state.getViewKey()
        name = (getattr(key, 'name', None) or '')
        return str(name).lower().endswith('hangar')
    except Exception:
        # Unreadable: keep the hexagon rather than lose it on a garage.
        return True


# What the last call to _in_hangar saw, so that a screen the player stays on
# is written down once instead of on every route change.
_last_state_log = None


def _log_state(state, answer, why):
    """Write down which screen the lobby says is in front. Diagnostic, 0.1.6.

    The hexagon is shown on the strength of one flag: the client's own
    `isHangarState`, which is `state.getFlags() & LobbyStateFlags.HANGAR`.
    That flag was enough to tell the garage from the loadout screens, but
    the hexagon has been seen staying up over an event's own screen (Winter
    Raid), so something else carries the flag too -- or the question throws
    and the fallback shows it anyway. Either way the state's own name is
    what settles it, and only the running client knows it.
    """
    global _last_state_log
    try:
        ident = None
        for attr in ('getStateID', 'getID', 'getName', 'getViewKey'):
            getter = getattr(state, attr, None)
            if callable(getter):
                try:
                    ident = '%s=%r' % (attr, getter())
                    break
                except Exception:
                    continue
        if ident is None:
            ident = repr(state)
        flags = None
        getFlags = getattr(state, 'getFlags', None)
        if callable(getFlags):
            try:
                flags = getFlags()
            except Exception as e:
                flags = 'unreadable (%s)' % e
        line = 'screen is %s (flags=%s) -> %s, by %s' % (
            ident, flags, 'hexagon shown' if answer else 'hexagon hidden', why)
        if line != _last_state_log:
            _last_state_log = line
            _log(line)
    except Exception as e:
        _log('state log failed: %s' % e)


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
        _use_row()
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


def _use_row():
    """Put the hexagon in the garage's own row when that is possible.

    Asked every sync rather than once: the presenter can only be patched
    after the client has registered our layout, which is not true on the
    very first run after an install."""
    global _in_row
    if _in_row:
        return True
    try:
        from gui.mods.style_catalogue import row_button
        _in_row = row_button.install(_on_click, _on_hover)
        if _in_row:
            # The window, if one was put up before this became possible.
            destroy_window()
    except Exception as e:
        _log('row button unavailable: %s' % e)
        _in_row = False
    return _in_row


def show(panel_open):
    """Put the hexagon up, drawn open, closed or grey."""
    global _wanted, _payload, _disabled
    _wanted = True
    try:
        from gui.mods.style_catalogue import ui_bridge
        scale = ui_bridge._ui_scale()
        plate = _row()[0]
        _disabled = _unavailable()
        if _disabled:
            _tip_hide()
        payload = {
            'size': int(round(plate)),
            'width': _hex_w(plate),
            'height': _hex_h(plate),
            'scale': scale,
            'open': bool(panel_open),
            'disabled': _disabled,
        }
        _payload = json.dumps(payload, separators=(',', ':'))
        if _in_row:
            # In the row there is nothing to show or place: the button is a
            # child of the garage's own view and comes and goes with it.
            from gui.mods.style_catalogue import row_button
            row_button.set_payload(_payload)
            return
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
    if _in_row:
        return
    try:
        if _window is not None and not _window.isHidden():
            _window.hide(False)
            _log('hidden.')
    except Exception as e:
        _log('hide failed: %s' % e)


def _unavailable():
    """True when the tank in the garage is away and cannot be worked on.

    The garage's own three hexagons go grey together for exactly one
    reason: the client's hangar bundle reads
    `selectedVehicleStatistics().status` and turns the whole row off when it
    is `battle` - the tank is out in a battle the player has left. That
    status is the vehicle's own state, the first half of
    `Vehicle.getState()`, by way of
    gui/impl/lobby/hangar/presenters/vehicle_statistics_presenter. The
    fourth hexagon asks the same question of the same object, so it goes
    grey with the row rather than by a rule of its own.

    An empty garage counts too: with no tank selected there is nothing for
    the catalogue to preview a style on.
    """
    try:
        from CurrentVehicle import g_currentVehicle
        if not g_currentVehicle.isPresent():
            return True
        item = g_currentVehicle.item
        if item is None:
            return True
        state = item.getState()
        # getState answers with (state, level); older clients answered with
        # the state alone.
        if isinstance(state, (tuple, list)):
            state = state[0] if state else None
        from gui.shared.gui_items.Vehicle import Vehicle
        return state == Vehicle.VEHICLE_STATE.BATTLE
    except Exception as e:
        # Lit is the safer guess: a hexagon that works when it might not
        # have to is better than one the player cannot use at all.
        _log('could not read the vehicle state: %s' % e)
        return False


def _row():
    """The row's plate size, spacing and height, in pixels on this screen."""
    from gui.mods.style_catalogue import ui_bridge
    scale = ui_bridge._ui_scale()
    plate, spacing, row_y = _ROW[ui_bridge.breakpoint_name()]
    return plate * scale, spacing * scale, row_y * scale


def _hex_w(plate):
    return int(round(plate * _HEX_W))


def _hex_h(plate):
    return int(round(plate * _HEX_H))


def _screen_shape():
    """What the hexagon's size and place depend on: (scale, width, height)."""
    from gui.mods.style_catalogue import ui_bridge
    screen_w, screen_h = ui_bridge._screen_size()
    return (ui_bridge._ui_scale(), screen_w, screen_h)


def _place():
    """Fourth in the row, two spacings right of the row's centre."""
    global _win_left, _win_top, _placed
    shape = _screen_shape()
    from gui.mods.style_catalogue import ui_bridge
    screen_w, screen_h = ui_bridge._screen_size()
    plate, spacing, row_y = _row()
    # Where our hexagon's centre belongs on the screen.
    centre_x = screen_w * _ROW_CX + _OFFSET * spacing
    centre_y = screen_h - row_y
    _win_left = max(0, int(round(centre_x - _hex_w(plate) / 2.0)))
    _win_top = max(0, int(round(centre_y - _hex_h(plate) / 2.0)))
    _window.move(_win_left, _win_top)
    _placed = shape


def relayout():
    """The screen changed shape: put the hexagon back beside the row.

    Its place is computed from the screen's size and the interface scale,
    and both can change while the garage is up. A new scale also means a
    new plate size, which reaches the page only in the payload, so that
    case goes the whole way round through sync(); a move on its own does
    not need it. The client reports the new sizes over the moment after
    the change rather than at once, so this is called more than once and
    the move is repeated even when nothing looks different.
    """
    if _window is None:
        return
    try:
        if _screen_shape() != _placed:
            _tip_hide()
            sync()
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
