# -*- coding: utf-8 -*-
"""
A link into the game's own Store, on its exterior sections.

The mod asks the Store's server nothing at all. It takes no token, sends no
request, and knows no price from it. The only thing in this module is the
address of a page in the client's built-in Store, opened the same way the
game's own buttons open it. What a style costs in the Store is read in the
Store.

Up to 0.1.7 this module signed in to the Store's web interface with the
token the client gives its own Store page, and read three product lists from
it to show Store and bond-store prices in the panel. That is gone: the token
is not a published interface and there is no way to tell a player where it
travels in every region. The prices the panel still shows come from the
game's client, through `shop.py`, and are the customization screen's own.
"""
from __future__ import print_function

import BigWorld

# The Store's two exterior sections, as paths in its own page.
_SECTION_2D = '/showcase/styles_2d'
_SECTION_3D = '/showcase/styles_3d'


def _log(msg):
    BigWorld.logInfo('StyleCatalogue', 'Store: %s' % msg, '')


def section_path(is_3d=False):
    """The Store page a style of this kind is sold on."""
    return _SECTION_3D if is_3d else _SECTION_2D


def open_section(is_3d=False):
    """Open the client's built-in Store on its 2D or 3D styles section.

    Nothing is bought here, and nothing is read: this hands the game an
    address and the game opens its own screen on it."""
    from gui.shop import showIngameShop
    from gui.Scaleform.daapi.view.lobby.store.browser.shop_helpers import getShopURL
    path = section_path(is_3d)
    host = (getShopURL() or '').rstrip('/')
    if not host:
        _log('the game has no Store address; not opening it.')
        return
    # The same form the game's own Store links have: host + $PARAMS(path).
    _log('opening the Store on %s.' % path)
    showIngameShop('%s$PARAMS(%s)' % (host, path))
