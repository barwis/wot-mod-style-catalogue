# -*- coding: utf-8 -*-
"""
What the game sells: the styles a player can buy on the customization screen
right now, and for how much. The mod never buys anything itself: Buy opens
that screen with the style picked, and the player confirms the purchase there.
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

_CURRENCY_NAMES = {'gold': u'gold', 'credits': u'credits', 'bonds': u'bonds'}


def offers(style, with_store=True):
    """Every way to buy the style right now, as a list of
    {'kind': 'exterior' or 'store', 'currency': 'gold', 'credits' or 'bonds',
     'price', 'full' (before a discount, or 0), 'bundle' (items in the product
     when it is a bundle, or 0), 'rent', 'affordable', 'title', 'code', 'path',
     'ends'}: the customization screen first, then the Store's products."""
    found = []
    own = offer(style)
    if own:
        for currency in ('gold', 'credits'):
            if own.get(currency):
                found.append({
                    'kind': 'exterior', 'currency': currency, 'price': own[currency], 'full': 0,
                    'bundle': 0, 'rent': own.get('rent', 0), 'affordable': own.get('affordable', True),
                    'title': u'', 'code': '', 'path': '', 'ends': 0,
                })
    if with_store:
        try:
            from gui.mods.style_catalogue import store
            for product in store.offers_for(style.id):
                listed = dict(product)
                listed['affordable'] = _can_pay(product['currency'], product['price'])
                found.append(listed)
        except Exception as e:
            _log('no Store offers for style %s: %s' % (getattr(style, 'id', '?'), e))
    return found


def buttons(found):
    """The offers behind the Buy button, in the order its list shows them:
    the style on its own first, then the bundles it comes in."""
    singles = [listed for listed in found if not listed.get('bundle')]
    bundles = [listed for listed in found if listed.get('bundle')]
    return (singles + bundles)[:6]


def offer_text(listed):
    """'700 gold', '450 bonds'."""
    return u'%s %s' % (_number(listed['price']), _CURRENCY_NAMES.get(listed['currency'], listed['currency']))


def _can_pay(currency, price):
    try:
        from helpers import dependency
        from skeletons.gui.shared import IItemsCache
        money = dependency.instance(IItemsCache).items.stats.money
        have = getattr(money, 'crystal' if currency == 'bonds' else currency, None)
        return True if have is None else int(have) >= int(price)
    except Exception:
        return True
