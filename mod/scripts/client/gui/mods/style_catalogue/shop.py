# -*- coding: utf-8 -*-
"""
What the game sells: the styles a player can buy on the customization screen
right now, and for how much. Every number here comes from the game's own
client, never from the Store's server. The mod never buys anything itself:
Buy opens that screen with the style picked, and the player confirms the
purchase there.
"""
from __future__ import print_function

import BigWorld


def _log(msg):
    BigWorld.logInfo('StyleCatalogue', 'Shop: %s' % msg, '')


def is_owned(style):
    """Whether the player has a copy anywhere: in the depot, bound to a
    vehicle or fitted on one. (Not style.buyCount: that is how many more can
    be bought, and it is endless for every style on sale.)"""
    try:
        return style.fullCount() > 0
    except Exception:
        return bool(getattr(style, 'inventoryCount', 0))


def offer(style):
    """The game's price for a style that is on sale, or None when it is not:
    {'gold': n, 'credits': n, 'affordable': bool, 'rent': battles or 0}."""
    try:
        # The game's own rule: a hidden style is not sold on the customization
        # screen, and a limited one only until its limit is reached.
        if style.isHidden or not style.buyCount > 0:
            return None
        if not style.isUnlockedByToken():
            return None
        price = style.getBuyPrice().price
        amounts = price.toDict() if hasattr(price, 'toDict') else {}
        gold = int(amounts.get('gold') or 0)
        credits = int(amounts.get('credits') or 0)
        if gold <= 0 and credits <= 0:
            return None
        return {
            'gold': gold,
            'credits': credits,
            'affordable': _affordable(style),
            'rent': _rent_battles(style),
        }
    except Exception as e:
        _log('no price for style %s: %s' % (getattr(style, 'id', '?'), e))
        return None


def price_text(found):
    """'700 gold', '75,000 credits'."""
    parts = []
    if found.get('gold'):
        parts.append(u'%s gold' % _number(found['gold']))
    if found.get('credits'):
        parts.append(u'%s credits' % _number(found['credits']))
    return u' and '.join(parts)


def _number(value):
    try:
        from gui.impl import backport
        text = backport.getIntegralFormat(int(value))
        return text if isinstance(text, unicode) else text.decode('utf-8', 'replace')
    except Exception:
        return u'%d' % value


def _affordable(style):
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        money = dependency.instance(IItemsCache).items.stats.money
        result = style.mayPurchase(money)
        return bool(result[0] if isinstance(result, tuple) else result)
    except Exception as e:
        _log('cannot tell whether style %s is affordable: %s' % (getattr(style, 'id', '?'), e))
        return True


def _rent_battles(style):
    """A rental style is paid for a number of battles, not for good."""
    try:
        if not style.isRentable:
            return 0
        return int(getattr(style.descriptor, 'rentCount', 0) or 0)
    except Exception:
        return 0


# -- Every place a style is sold ---------------------------------------------

_CURRENCY_NAMES = {'gold': u'gold', 'credits': u'credits'}


def offers(style):
    """Every way to buy the style right now, as a list of
    {'kind': 'exterior', 'currency': 'gold' or 'credits', 'price', 'rent',
     'affordable'}: the customization screen's own prices, which the game's
     client gives us.

    These are the only prices the mod knows. It asks the Store's server
    nothing, so a style the Store sells and the customization screen does
    not has no price here and is not listed as on sale. `store.py` can open
    the Store, where its prices are the Store's to show."""
    found = []
    own = offer(style)
    if own:
        for currency in ('gold', 'credits'):
            if own.get(currency):
                found.append({
                    'kind': 'exterior', 'currency': currency, 'price': own[currency],
                    'rent': own.get('rent', 0), 'affordable': own.get('affordable', True),
                })
    return found


def buttons(found):
    """The offers behind the Buy button, in the order its list shows them."""
    return found[:6]


def offer_text(listed):
    """'700 gold', '75,000 credits'."""
    return u'%s %s' % (_number(listed['price']), _CURRENCY_NAMES.get(listed['currency'], listed['currency']))
