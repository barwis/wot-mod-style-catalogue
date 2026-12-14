# -*- coding: utf-8 -*-
"""
Core module - lifecycle management, event wiring, and UI bridge.
This is the module you reload() during development.
"""
from __future__ import print_function

import BigWorld
from PlayerEvents import g_playerEvents
from gui.mods.style_catalogue import styles_data
from gui.mods.style_catalogue import ui_bridge
from gui.mods.style_catalogue import preview
from gui.mods.style_catalogue import preview_screen
from gui.mods.style_catalogue import store
from gui.mods.style_catalogue import menu_button
from gui.mods.style_catalogue import heading
from gui.mods.style_catalogue import greeting
from gui.mods.style_catalogue import settings

_is_in_lobby = False
_vehicle_changed_sub = None
_scale_sub = False
# Whether the garage was last left for a battle. It tells the two ways back
# into the garage apart, which is what the greeting hangs on: coming back
# from a battle is not a login and must not greet again, while arriving with
# no battle behind it is one -- the client's first garage, or a logout and a
# fresh sign-in without the client ever closing. Both raise
# onAccountBecomePlayer, and nothing in the event says which it was.
_left_for_battle = False


def start():
    """Called from mod entry point init(). Wire up event listeners."""
    # Before anything else asks it a question: the settings file is made to
    # exist here rather than at the first write, so that a fresh install has
    # somewhere to put a star from the player's very first launch.
    settings.ensure()
    g_playerEvents.onAccountBecomePlayer += _on_lobby_entered
    g_playerEvents.onAvatarBecomePlayer += _on_battle_entered
    _watch_screen()
    BigWorld.logInfo('StyleCatalogue', 'Core started, waiting for lobby.', '')


def stop():
    """Called from mod entry point fini(). Tear down everything."""
    global _is_in_lobby, _vehicle_changed_sub
    g_playerEvents.onAccountBecomePlayer -= _on_lobby_entered
    g_playerEvents.onAvatarBecomePlayer -= _on_battle_entered
    _unwatch_screen()
    _unsubscribe_vehicle_changed()
    preview.clear_preview()
    preview_screen.stop()
    store.set_listener(None)
    store.stop()
    menu_button.destroy()
    if _is_in_lobby:
        ui_bridge.destroy()
    _is_in_lobby = False
    BigWorld.logInfo('StyleCatalogue', 'Core stopped.', '')


def _watch_screen():
    """Follow the shape of the screen.

    Every window the mod puts up is placed by hand, from the screen's size
    and the interface scale, and placed only when it is built or shown. A
    new resolution, a switch between full screen and window, or a new
    interface scale moves everything the mod measured itself against, and
    leaves our windows where the old screen had them.

    The client recreates the graphics device for a new resolution or a
    switch between full screen and window, and then calls everything in
    gui.g_guiResetters. Adding to that set is how the game's own views hear
    about it, so the mod does the same rather than patching anything.

    The interface scale is the exception: changing it in the settings does
    not recreate the device, so the client has an event of its own for it.

    Safe to call again: it is called at startup and once more in the
    garage, because the settings are not necessarily up at startup.
    """
    global _scale_sub
    try:
        from gui import g_guiResetters
        _drop_stale_resetters(g_guiResetters)
        g_guiResetters.add(_on_screen_reset)
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Screen watch failed: %s' % e, '')
    if not _scale_sub:
        event = _scale_event()
        if event is not None:
            try:
                event += _on_scale_changed
                _scale_sub = True
            except Exception as e:
                BigWorld.logInfo('StyleCatalogue', 'Scale watch failed: %s' % e, '')


def _unwatch_screen():
    global _scale_sub
    try:
        from gui import g_guiResetters
        _drop_stale_resetters(g_guiResetters)
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Screen unwatch failed: %s' % e, '')
    if _scale_sub:
        _scale_sub = False
        event = _scale_event()
        if event is not None:
            try:
                event -= _on_scale_changed
            except Exception as e:
                BigWorld.logInfo('StyleCatalogue', 'Scale unwatch failed: %s' % e, '')


def _scale_event():
    """The client's event for the interface scale settling on a new value."""
    try:
        from helpers import dependency
        from skeletons.account_helpers.settings_core import ISettingsCore
        return dependency.instance(ISettingsCore).interfaceScale.onScaleExactlyChanged
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'No interface scale event: %s' % e, '')
        return None


def _on_scale_changed(*args):
    _on_screen_reset()


def _drop_stale_resetters(resetters):
    """Take ours out of the client's set, including one left behind by an
    earlier load of this module: reloading it makes a new function object,
    and the set would otherwise go on calling the old one for ever."""
    for callback in [c for c in resetters
                     if getattr(c, '__module__', None) == __name__]:
        resetters.discard(callback)


def _on_screen_reset():
    """The graphics device was recreated: the screen has a new shape."""
    if not _is_in_lobby:
        return
    # The client reports the new sizes over the moment that follows rather
    # than at once, so the windows are placed again more than once.
    for delay in (0.0, 0.5, 1.5):
        BigWorld.callback(delay, _relayout)


def _relayout():
    # Worth a line in the log: a window in the wrong place is usually a
    # screen the mod was never told about.
    BigWorld.logInfo('StyleCatalogue', 'Screen is now %sx%s at scale %s.' % (
        ui_bridge._screen_size() + (ui_bridge._ui_scale(),)), '')
    for module in (ui_bridge, heading, menu_button):
        try:
            module.relayout()
        except Exception as e:
            BigWorld.logInfo('StyleCatalogue', 'Relayout of %s failed: %s' % (
                module.__name__, e), '')


def _on_lobby_entered():
    """Player entered the garage/lobby."""
    global _is_in_lobby, _left_for_battle
    _is_in_lobby = True
    returning = _left_for_battle
    _left_for_battle = False
    BigWorld.logInfo('StyleCatalogue', 'Lobby entered (%s), initializing style catalogue.' % (
        'back from a battle' if returning else 'a new login'), '')
    if not returning:
        # A login: greet again, and ask GitHub again. Stale answers from the
        # account that just signed out are of no use to the one signing in.
        greeting.new_login()
    _subscribe_vehicle_changed()
    _watch_screen()
    BigWorld.callback(1.0, _deferred_init)


def _deferred_init():
    """Deferred init - gives lobby UI time to fully load."""
    styles = styles_data.get_all_styles()
    BigWorld.logInfo('StyleCatalogue', 'Found %d styles.' % len(styles), '')
    ui_bridge.create(styles)
    menu_button.sync()
    refresh_store(False)
    # A moment later than the rest: the message list is not up at once, and a
    # message pushed into it too early is lost.
    BigWorld.callback(3.0, greeting.show_once)


def refresh_store(force):
    """Read the Store's offers again when they are old (force: even when
    they are fresh). The answer comes later, and the list is rebuilt with it."""
    if not _is_in_lobby:
        return
    try:
        store.set_listener(_on_store_loaded)
        store.refresh(force)
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Store refresh failed: %s' % e, '')


def _on_store_loaded():
    if _is_in_lobby:
        refresh()


def _on_battle_entered():
    """Player entered a battle - hide the browser."""
    global _is_in_lobby, _left_for_battle
    _left_for_battle = True
    _unsubscribe_vehicle_changed()
    preview_screen.stop()
    store.stop()
    menu_button.destroy()
    if _is_in_lobby:
        ui_bridge.destroy()
        _is_in_lobby = False


def _on_vehicle_changed():
    """The garage's tank changed, or the one in it did.

    This fires for a different tank being picked and for the same tank
    changing underneath: CurrentVehicle answers a lock update from the
    server by refreshing its model and firing this, which is how the
    garage's own hexagon row hears that the tank has left for a battle or
    come back from one. The hexagon is repainted at once rather than on the
    delay the list uses, because it is on screen while the list is not.
    """
    if _is_in_lobby:
        preview.clear_preview()
        BigWorld.logInfo('StyleCatalogue', 'Vehicle changed, refreshing styles.', '')
        menu_button.sync()
        BigWorld.callback(0.5, refresh)


def _subscribe_vehicle_changed():
    """Subscribe to vehicle change events in the hangar."""
    global _vehicle_changed_sub
    try:
        from CurrentVehicle import g_currentVehicle
        g_currentVehicle.onChanged += _on_vehicle_changed
        _vehicle_changed_sub = True
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue',
                         'Could not subscribe to vehicle changes: %s' % str(e), '')


def _unsubscribe_vehicle_changed():
    """Unsubscribe from vehicle change events."""
    global _vehicle_changed_sub
    if _vehicle_changed_sub:
        try:
            from CurrentVehicle import g_currentVehicle
            g_currentVehicle.onChanged -= _on_vehicle_changed
        except Exception:
            pass
        _vehicle_changed_sub = None


def preview_style(style_id):
    """Show a style on the game's preview screen. None returns to the garage."""
    if not _is_in_lobby:
        return
    if style_id is None:
        preview_screen.close_preview()
        preview.clear_preview()
        ui_bridge.publish_detail(None)
        # Back in the garage: the row is there again, and so is our hexagon.
        menu_button.sync()
        return
    try:
        detail = preview_screen.open_preview(style_id)
        detail['preview'] = True
        ui_bridge.publish_detail(detail)
        # The preview screen covers the garage, so the row and our hexagon go.
        menu_button.sync()
    except Exception as e:
        import traceback
        BigWorld.logInfo('StyleCatalogue', 'Preview screen failed for style %s: %s' % (style_id, e), '')
        BigWorld.logInfo('StyleCatalogue', traceback.format_exc(), '')
        # Fall back to dressing the garage vehicle directly.
        success = preview.preview_style(style_id)
        BigWorld.logInfo('StyleCatalogue',
                         'Garage preview of style %s: %s' % (style_id, 'ok' if success else 'failed'), '')
        ui_bridge.publish_detail({'id': style_id, 'preview': False,
                                  'error': 'Preview screen unavailable: %s' % e})


def apply_style(style_id, which=0):
    """Apply button: the customization screen opens with the style fitted,
    and the player confirms it there. The panel steps out of the way.
    A Buy button of a style sold in the Store opens its Store page instead."""
    if not _is_in_lobby or not style_id:
        return
    try:
        product = preview_screen.store_offer(style_id, which)
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Buy lookup failed for style %s: %s' % (style_id, e), '')
        product = None
    if product is not None:
        _open_store(style_id, product)
        return
    try:
        launch = preview_screen.prepare_customization(style_id)
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Apply refused for style %s: %s' % (style_id, e), '')
        return
    # Forget our preview first, so closing the panel does not send the
    # player to the garage on the way to the customization screen.
    preview_screen.stop()
    ui_bridge.set_panel_shown(False)
    try:
        launch()
    except Exception as e:
        import traceback
        BigWorld.logInfo('StyleCatalogue', 'Apply failed for style %s: %s' % (style_id, e), '')
        BigWorld.logInfo('StyleCatalogue', traceback.format_exc(), '')


def _open_store(style_id, product):
    """The panel and the preview close (back to the garage), then the game's
    own Store opens on the product. Nothing is bought here."""
    ui_bridge.set_panel_shown(False)

    def go():
        try:
            store.open_product(product)
        except Exception as e:
            import traceback
            BigWorld.logInfo('StyleCatalogue', 'Store page failed for style %s: %s' % (style_id, e), '')
            BigWorld.logInfo('StyleCatalogue', traceback.format_exc(), '')

    BigWorld.callback(0.3, go)


def open_default_preview(styles):
    """Opening the panel opens the preview screen too, on the style the
    current vehicle is wearing: every time, not the one looked at last.
    A vehicle without a style gets the panel alone, with nothing selected;
    the preview screen opens when the player picks a style."""
    if not _is_in_lobby or preview_screen.is_active():
        return
    if not preview_screen.in_garage():
        BigWorld.logInfo('StyleCatalogue', 'Not in the garage: preview screen not opened.', '')
        return
    style_id = _applied_style_id(styles or [])
    if style_id is None:
        BigWorld.logInfo('StyleCatalogue', 'No style on this vehicle: nothing selected, preview screen not opened.', '')
        return
    preview_style(style_id)


def _applied_style_id(styles):
    """The style the current vehicle is wearing, if any."""
    for s in styles:
        if s.get('is_applied') and s.get('is_for_current_vehicle', True):
            return s['id']
    return None


def refresh():
    """Read the styles again and send them to the panel."""
    if _is_in_lobby:
        styles = styles_data.get_all_styles()
        ui_bridge.update(styles)
        BigWorld.logInfo('StyleCatalogue', 'Refreshed with %d styles.' % len(styles), '')
