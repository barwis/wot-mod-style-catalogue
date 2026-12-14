# -*- coding: utf-8 -*-
"""
Hot reload for development: new Python code and a new page without
restarting the client.

With the debug REPL installed (see dev/ and docs/DEVELOPMENT.md):

    python tools/repl_connect.py --reload

reload_all() stops the mod, reloads its modules, starts it again and, in the
garage, builds the panel again. That is also the only moment Gameface reads
the HTML, CSS and JS again. If the panel was open, it comes back open on the
style it was showing.
"""
from __future__ import print_function

import sys
import BigWorld

_PACKAGE = 'gui.mods.style_catalogue'
# Dependencies first. `settings` leads: core.start() asks it for the file
# before anything else runs, so a stale copy of it stops the reload dead.
_MODULES = ('settings', 'store', 'shop', 'preview', 'heading', 'preview_screen',
            'styles_data', 'menu_button', 'ui_bridge', 'updates', 'greeting', 'core')
# The garage needs a moment to build the panel before it can be shown.
_RESTORE_DELAY = 3.0


def _log(msg):
    BigWorld.logInfo('StyleCatalogue', 'Hot reload: %s' % msg, '')


def reload_all():
    """Reload the whole mod. Safe to call from any thread: the work is done
    on the game's main thread."""
    BigWorld.callback(0.0, _reload_all)


def _reload_all():
    from gui.mods.style_catalogue import core, ui_bridge, preview_screen
    shown = ui_bridge._is_panel_shown()
    style_id = preview_screen.last_style_id()
    in_lobby = core._is_in_lobby
    core.stop()

    # The package itself first: it holds VERSION, and a module that imports
    # that name from it would otherwise go on seeing the old package object.
    if _PACKAGE in sys.modules:
        try:
            reload(sys.modules[_PACKAGE])
        except Exception as e:
            _log('FAILED to reload %s: %s' % (_PACKAGE, e))

    for name in _MODULES:
        full_name = '%s.%s' % (_PACKAGE, name)
        if full_name not in sys.modules:
            continue
        try:
            reload(sys.modules[full_name])
        except Exception as e:
            _log('FAILED to reload %s: %s' % (full_name, e))

    from gui.mods.style_catalogue import core as new_core
    from gui.mods.style_catalogue import preview_screen as new_preview_screen
    new_preview_screen._last_style_id = style_id
    new_core.start()
    if in_lobby:
        new_core._on_lobby_entered()
        if shown:
            BigWorld.callback(_RESTORE_DELAY, lambda: _restore(style_id))
    _log('modules reloaded (panel open: %s, style: %s, in the garage: %s)' % (shown, style_id, in_lobby))


def _restore(style_id):
    from gui.mods.style_catalogue import core, ui_bridge
    ui_bridge.set_panel_shown(True)
    if style_id:
        core.preview_style(style_id)
    _log('panel restored (style: %s)' % style_id)
