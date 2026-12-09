# -*- coding: utf-8 -*-
"""
Styles Browser - WoT Garage Mod
Thin entry point. All logic lives in styles_browser/ for hot-reload support.
"""
from __future__ import print_function

import BigWorld
from gui.mods.styles_browser import core

_initialized = False


def init():
    global _initialized
    if _initialized:
        return
    _initialized = True
    BigWorld.logInfo('StylesBrowser', 'Styles Browser mod loading...', '')
    core.start()
    BigWorld.logInfo('StylesBrowser', 'Styles Browser mod loaded.', '')


def fini():
    global _initialized
    if not _initialized:
        return
    _initialized = False
    BigWorld.logInfo('StylesBrowser', 'Styles Browser mod unloading...', '')
    core.stop()
    BigWorld.logInfo('StylesBrowser', 'Styles Browser mod unloaded.', '')
