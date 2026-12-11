# -*- coding: utf-8 -*-
"""
The game's Store (Store > Exterior, and Items for Bonds > Exterior): which
styles it sells right now, and for how much.

The Store is a web page inside the game. This module asks its server for the
same lists the page shows, signed in the way the page signs in: with the
token the game hands to its own Store page. It only reads. It never calls
anything that buys: Buy opens the Store page of the product, and the player
confirms the purchase there. The token is never logged or stored.
"""
from __future__ import print_function

import json
import re
import time

import BigWorld

# What to read, and the Store page path each list belongs to.
_LISTS = (
    ('styles_2d', '/showcase/styles_2d'),
    ('styles_3d', '/showcase/styles_3d'),
    ('customization4bons', '/bons/customization4bons'),
)
_BOND_CATEGORY = 'customization4bons'
# The Store server names bonds "crystal", as the game's code does.
_CURRENCIES = {'gold': 'gold', 'crystal': 'bonds', 'credits': 'credits'}
_FRESH_FOR = 15 * 60.0
_RETRY_AFTER = 60.0
_TIMEOUT = 20.0

_state = {
    'status': 'idle',     # idle, loading, ready, error
    'error': u'',
    'offers': {},         # style id -> [offer, ...]
    'stamp': 0.0,
    'api': None,
    'run': 0,
    'listener': None,
}


def _log(msg):
    BigWorld.logInfo('StyleCatalogue', 'Store: %s' % msg, '')


def set_listener(callback):
    """Called with no arguments whenever the offers were (re)loaded or failed."""
    _state['listener'] = callback


def status():
    return _state['status'], _state['error']


def offers_for(style_id):
    """The Store's products that contain this style, or an empty list."""
    return _state['offers'].get(int(style_id), [])


def count():
    return len(_state['offers'])


def refresh(force=False):
    """Read the Store's lists again when they are old. Returns at once; the
    listener is called when the answer is in."""
    now = time.time()
    if _state['status'] == 'loading':
        return False
    age = now - _state['stamp']
    if _state['status'] == 'ready' and age < (_RETRY_AFTER if force else _FRESH_FOR):
        return False
    if _state['status'] == 'error' and age < _RETRY_AFTER and not force:
        return False
    _state['run'] += 1
    _state['status'] = 'loading'
    _state['stamp'] = now
    _Run(_state['run']).start()
    return True


def stop():
    """Drop whatever is in flight (leaving the lobby, reloading the mod)."""
    _state['run'] += 1
    if _state['status'] == 'loading':
        _state['status'] = 'idle'


def open_product(offer):
    """Open the game's own Store on the product's page."""
    from gui.shop import showIngameShop
    from gui.Scaleform.daapi.view.lobby.store.browser.shop_helpers import getShopURL
    # The same form the game's own Store links have: host + $PARAMS(path).
    url = '%s$PARAMS(%s)' % (getShopURL().rstrip('/'), offer['path'])
    _log('opening the Store page of %s.' % offer['code'])
    showIngameShop(url)


# -- Reading the answers ------------------------------------------------------

def parse(category, section_path, payload):
    """(style id, offer) pairs from one of the Store's product lists."""
    data = payload.get('data') or {}
    closed = set()
    for limit in data.get('account_limits') or []:
        quantity = limit.get('limited_quantity') or {}
        if quantity.get('purchase_allowed') is False:
            closed.add(limit.get('product_code'))
    found = []
    for item in data.get('items') or []:
        try:
            code = item.get('code')
            if not code or not item.get('purchasable', True) or code in closed:
                continue
            price = item.get('price') or {}
            currency = _CURRENCIES.get(price.get('currency'))
            if currency is None:
                continue
            promotion = item.get('promotion') or {}
            full = int(round(float(price.get('value') or 0)))
            cost = promotion.get('discounted_cost')
            cost = full if cost is None else int(round(float(cost)))
            if cost <= 0:
                continue
            entitlements = item.get('entitlements') or []
            style_ids = []
            for entitlement in entitlements:
                if str(entitlement.get('type') or '').split('/')[0] == 'style':
                    try:
                        style_ids.append(int(entitlement.get('cd')))
                    except (TypeError, ValueError):
                        pass
            if not style_ids:
                continue
            categories = item.get('categories') or []
            path = section_path
            if _BOND_CATEGORY in categories:
                path = '/bons/' + _BOND_CATEGORY
            offer = {
                'kind': 'store',
                'code': code,
                'title': item.get('title') or u'',
                'currency': currency,
                'price': cost,
                'full': full if full > cost else 0,
                # A product with anything besides the one style is a bundle.
                'bundle': len(entitlements) if len(entitlements) > 1 else 0,
                'contents': [e.get('title') or u'' for e in entitlements if e.get('title')],
                'rent': 0,
                'ends': _timestamp(promotion.get('end_time')),
                # The Store page names a product from its server
                # 'platform_<code>', and its own links end in the preview step.
                'path': '%s/items/platform_%s/preview/' % (path, code),
            }
            for style_id in style_ids:
                found.append((style_id, offer))
        except Exception as e:
            _log('skipped product %r: %s' % (item.get('code'), e))
    return found


def _timestamp(text):
    """'2026-12-18T09:00:00+00:00' as seconds since 1970 (UTC), or 0."""
    try:
        import calendar
        match = re.match(r'(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)', text or '')
        if not match:
            return 0
        return int(calendar.timegm(tuple(int(x) for x in match.groups()) + (0, 0, 0)))
    except Exception:
        return 0


def _merge(pairs):
    """style id -> offers, one per product, single styles before bundles."""
    result = {}
    for style_id, offer in pairs:
        offers = result.setdefault(style_id, [])
        if not any(o['code'] == offer['code'] for o in offers):
            offers.append(offer)
    for offers in result.itervalues():
        offers.sort(key=lambda o: (1 if o['bundle'] else 0, o['currency'] != 'gold', o['price']))
    return result


# -- Asking the server --------------------------------------------------------

class _Run(object):
    """One read of the Store: token, sign-in, then the lists in turn."""

    def __init__(self, run_id):
        self._id = run_id
        self._token = None
        self._cookies = {}
        self._pairs = []
        self._retried = False

    def start(self):
        try:
            self._ask_token(False)
        except Exception as e:
            self._fail(u'the game gave no Store token (%s)' % e)

    def _alive(self):
        return _state['run'] == self._id

    # The token the game gives its own Store page.
    def _ask_token(self, force):
        import adisp
        from helpers import dependency
        from skeletons.gui.web import IWebController
        process = getattr(adisp, 'adisp_process', None) or getattr(adisp, 'process')
        controller = dependency.instance(IWebController)
        run = self

        @process
        def ask():
            data = yield controller.getAccessTokenData(force=force)
            if not run._alive():
                return
            token = str(getattr(data, 'accessToken', '') or '') if data is not None else ''
            if not token:
                run._fail(u'the game gave no Store token')
                return
            run._token = token
            run._find_api()

        ask()

    # The Store page reads its server's address from its own config.js.
    def _find_api(self):
        if _state['api']:
            self._sign_in()
            return
        from gui.Scaleform.daapi.view.lobby.store.browser.shop_helpers import getShopURL
        host = (getShopURL() or '').rstrip('/')
        if not host:
            self._fail(u'the game has no Store address')
            return

        def done(response):
            if not self._alive():
                return
            match = re.search(r'API_URL\s*:\s*["\']([^"\']+)["\']', getattr(response, 'body', '') or '')
            if not match or not match.group(1).startswith('https://'):
                self._fail(u'the Store did not say where its server is (HTTP %s)' % getattr(
                    response, 'responseCode', '?'))
                return
            _state['api'] = match.group(1).rstrip('/')
            self._sign_in()

        BigWorld.fetchURL(host + '/config.js', done, (), _TIMEOUT, 'GET')

    def _headers(self):
        headers = [
            'Accept: application/json',
            'Content-Type: application/json',
            'Accept-Language: %s' % _language(),
            'Authorization: Basic %s' % self._token,
        ]
        if self._cookies:
            headers.append('Cookie: ' + '; '.join('%s=%s' % pair for pair in sorted(self._cookies.items())))
        return tuple(headers)

    def _sign_in(self):
        def done(response):
            if not self._alive():
                return
            code = getattr(response, 'responseCode', 0)
            if code == 401 and not self._retried:
                # The token had run out: ask the game for a new one, once.
                self._retried = True
                self._ask_token(True)
                return
            if code not in (200, 201):
                self._fail(u'the Store refused the sign-in (HTTP %s)' % code)
                return
            self._keep_cookies(response)
            self._read(0)

        BigWorld.fetchURL(_state['api'] + '/auth/login', done, self._headers(), _TIMEOUT, 'POST',
                          json.dumps({'platform': _platform()}))

    def _keep_cookies(self, response):
        try:
            headers = response.headers
            headers = headers() if callable(headers) else headers
            for name, value in (headers or {}).items():
                if name.lower() != 'set-cookie':
                    continue
                for cookie in (value if isinstance(value, (list, tuple)) else [value]):
                    pair = cookie.split(';')[0]
                    if '=' in pair:
                        key, val = pair.split('=', 1)
                        self._cookies[key.strip()] = val.strip()
        except Exception as e:
            _log('cookies not read: %s' % e)

    def _read(self, index):
        if index >= len(_LISTS):
            self._finish()
            return
        category, section_path = _LISTS[index]

        def done(response):
            if not self._alive():
                return
            code = getattr(response, 'responseCode', 0)
            if code != 200:
                self._fail(u'the Store did not give its %s list (HTTP %s)' % (category, code))
                return
            try:
                pairs = parse(category, section_path, json.loads(response.body or '{}'))
            except Exception as e:
                self._fail(u'the Store\'s %s list could not be read (%s)' % (category, e))
                return
            self._pairs.extend(pairs)
            self._read(index + 1)

        BigWorld.fetchURL('%s/api/products/%s' % (_state['api'], category), done,
                          self._headers(), _TIMEOUT, 'GET')

    def _finish(self):
        _state['offers'] = _merge(self._pairs)
        _state['status'] = 'ready'
        _state['error'] = u''
        _state['stamp'] = time.time()
        products = len(set(offer['code'] for _, offer in self._pairs))
        _log('%d styles on sale in %d products.' % (len(_state['offers']), products))
        _notify()

    def _fail(self, reason):
        if not self._alive():
            return
        _state['status'] = 'error'
        _state['error'] = reason
        _state['stamp'] = time.time()
        _log('not loaded: %s.' % reason)
        _notify()


def _notify():
    listener = _state['listener']
    if listener is None:
        return
    try:
        listener()
    except Exception as e:
        _log('listener failed: %s' % e)


def _language():
    try:
        from helpers import getClientLanguage
        return str(getClientLanguage() or 'en')
    except Exception:
        return 'en'


def _platform():
    """What the game tells the Store page it runs on."""
    try:
        from constants import DISTRIBUTION_PLATFORM, WGC_PUBLICATION
        from helpers import dependency
        from skeletons.gui.login_manager import ILoginManager
        publication = dependency.instance(ILoginManager).getWgcPublication()
        if publication == WGC_PUBLICATION.WGC_STEAM:
            return str(DISTRIBUTION_PLATFORM.STEAM.value)
        return str(DISTRIBUTION_PLATFORM.WG.value)
    except Exception:
        return 'wg_platform'
