# -*- coding: utf-8 -*-
"""Is there a newer release on GitHub?

One HTTP GET, once per client run, answered later through a callback. The
answer feeds the line `greeting.py` puts in the garage's message list.

`BigWorld.fetchURL` is the client's own asynchronous fetch, the same call
`store.py` makes against the Store's server: it returns at once and calls back
when the answer arrives, so nothing here can hold up the garage.

**It asks GitHub's API for the newest full release**, `/releases/latest`,
which skips prereleases. That is deliberate: a prerelease is not something to
push at every player who logs in.

Three things about that endpoint are worth writing down, because each one
silently breaks the check if it is forgotten:

- **GitHub answers 403 to a request with no `User-Agent`.** It is the only
  header that is not optional.
- The unauthenticated rate limit is 60 requests an hour per address. One call
  per client run is nowhere near it, and no token is needed, so none is sent.
- That path does not redirect, which matters because whether `fetchURL`
  follows a redirect has never been tested here. Keep the URL exact.

**`fetchURL` has an HTTP cache of its own, and it reports a revalidated
answer as 304 while handing over the body anyway.** This cost an hour, so it
is written down: in the live client the first call of a session answered 200,
and every call after it answered **304 Not Modified with the full 4925-byte
release in `body`** -- `tag_name=u'v0.1.4'`, parsing cleanly. The client keeps
the ETag, revalidates on our behalf, and passes GitHub's status code through
while serving the copy it was holding. So **304 is a success**, and treating
anything but 200 as a failure makes the check work once per client run and
silently do nothing afterwards, which is exactly what the first version did.
`Cache-Control: no-cache` was tried and did not stop the caching.

The body is read whether the code is 200 or 304. A bare 304 with nothing in
it has not been seen here, but it is what the standard allows, so the tag is
also kept in `_seen.json` and used when the body is empty.

**Nothing here fails loudly.** No answer, a refusal, an unreadable body, a tag
that is not a version: the check reports "nothing to say" and the greeting
goes out as it would have anyway. A player behind a firewall that blocks
GitHub, or one playing during a GitHub outage, must never see an error about
it, and the log line is for us, not for them.

**What it tells GitHub**: that an address asked for this repository's latest
release. Nothing about the player, the account or the machine is sent, and
nothing but the version number is read out of the answer. It is stated in the
README so that it is not a surprise.
"""

import json
import re

import BigWorld

from gui.mods.style_catalogue import VERSION, settings

# Where the last version GitHub named is kept, so that a 304 Not Modified
# still has an answer in it. See the note on the cache above.
_REMEMBERED = 'latest_release'

# The exact endpoint. See the note above before changing it.
_URL = 'https://api.github.com/repos/barwis/wot-mod-style-catalogue/releases/latest'
_TIMEOUT = 10.0
# Shorter than the mod's other network waits: the greeting is held back until
# this answers, and a player should not watch an empty message list for
# twenty seconds because GitHub is slow.

# A version tag is pasted into the client's markup, so only these characters
# survive the trip. A tag is a string from the internet, not a promise.
_SAFE_TAG = re.compile(r'^v?([0-9A-Za-z][0-9A-Za-z.\-_]{0,23})$')

_state = {
    'asked': False,     # the fetch has been started in this client run
    'newer': None,      # the newer version's number, once known
}


def _log(msg):
    BigWorld.logInfo('StyleCatalogue', 'Updates: %s' % msg, '')


def newer_version():
    """The newer release's version number, or None when there is none, the
    check has not answered yet, or it failed."""
    return _state['newer']


def check(done):
    """Ask GitHub, once per client run, then call `done()`.

    `done` is called exactly once, whatever happens: with the answer in
    `newer_version()`, or with nothing there. It is called straight away when
    the question has already been asked in this run, so a hot reload or a
    second trip through the garage costs no request."""
    if _state['asked']:
        done()
        return
    _state['asked'] = True

    # Called once, by whichever of the answer and the backstop arrives first.
    settled = {'yes': False}

    def settle():
        if settled['yes']:
            return
        settled['yes'] = True
        try:
            done()
        except Exception as e:
            _log('the greeting failed on the answer: %s' % e)

    def answered(response):
        try:
            code = getattr(response, 'responseCode', 0)
            # 304 included, and it carries the body: see the note on the
            # client's cache above.
            if code not in (200, 304):
                _log('GitHub did not answer the version question (HTTP %s).' % code)
                settle()
                return
            tag = _tag(getattr(response, 'body', '') or '')
            source = 'HTTP %s' % code
            if tag:
                _remember(tag)
            else:
                # An answer with nothing in it. Fall back on the version
                # GitHub named the last time it sent one.
                tag = _remembered()
                source = 'HTTP %s, empty, remembered' % code
            if not tag:
                _log('GitHub named no version (HTTP %s).' % code)
                settle()
                return
            if _is_newer(tag, VERSION):
                _state['newer'] = tag
                _log('%s is out; this is %s (%s).' % (tag, VERSION, source))
            else:
                _log('%s is the newest release; this is %s (%s).' % (tag, VERSION, source))
        except Exception as e:
            _log('the answer could not be read: %s' % e)
        settle()

    headers = (
        'Accept: application/vnd.github+json',
        # Not optional: without it GitHub answers 403. See the note above.
        'User-Agent: style-catalogue/%s' % VERSION,
    )
    try:
        BigWorld.fetchURL(_URL, answered, headers, _TIMEOUT, 'GET')
    except Exception as e:
        _log('the question could not be asked: %s' % e)
        settle()
        return
    # A backstop, in case the fetch never calls back at all: the greeting is
    # waiting on this, and a message that never arrives is worse than one
    # without the update line.
    BigWorld.callback(_TIMEOUT + 2.0, settle)


def forget():
    """Development: ask again on the next trip through the garage."""
    _state['asked'] = False
    _state['newer'] = None


def _remembered():
    """The version GitHub named last time, cleaned on the way out as well as
    on the way in: the file is on a player's disk and may have been edited."""
    value = settings.get(_REMEMBERED)
    if not isinstance(value, basestring):  # noqa: F821 - Python 2.7
        return None
    match = _SAFE_TAG.match(value.strip())
    return match.group(1) if match else None


def _remember(tag):
    settings.put(_REMEMBERED, tag)


def _tag(body):
    """The release's version number, cleaned, or None."""
    data = json.loads(body) if body else {}
    if not isinstance(data, dict):
        return None
    match = _SAFE_TAG.match((data.get('tag_name') or '').strip())
    return match.group(1) if match else None


def _is_newer(there, here):
    """Is `there` a later version than `here`?

    Compared number by number, so 0.1.10 is later than 0.1.9 and 0.2 is later
    than 0.1.4. Anything that is not a number counts as zero, which makes an
    unexpected tag equal rather than newer: the mod stays quiet rather than
    telling the player to go and fetch something that may not exist."""
    a, b = _numbers(there), _numbers(here)
    while len(a) < len(b):
        a.append(0)
    while len(b) < len(a):
        b.append(0)
    return a > b


def _numbers(version):
    out = []
    for chunk in re.split(r'[._\-+]', version.strip()):
        found = re.match(r'^(\d+)', chunk)
        out.append(int(found.group(1)) if found else 0)
    return out
