# -*- coding: utf-8 -*-
"""
Style Catalogue - WoT Garage Mod
Thin entry point. All logic lives in style_catalogue/ for hot-reload support.
"""
from __future__ import print_function

import BigWorld
from gui.mods.style_catalogue import core

_initialized = False


def init():
    global _initialized
    if _initialized:
        return
    _initialized = True
    BigWorld.logInfo('StyleCatalogue', 'Style Catalogue mod loading...', '')
    core.start()
    BigWorld.logInfo('StyleCatalogue', 'Style Catalogue mod loaded.', '')


def fini():
    global _initialized
    if not _initialized:
        return
    _initialized = False
    BigWorld.logInfo('StyleCatalogue', 'Style Catalogue mod unloading...', '')
    core.stop()
    BigWorld.logInfo('StyleCatalogue', 'Style Catalogue mod unloaded.', '')
