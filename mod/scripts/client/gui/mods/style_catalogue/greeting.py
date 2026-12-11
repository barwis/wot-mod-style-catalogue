# -*- coding: utf-8 -*-
"""One line in the garage's message list, once per version.

The client's service channel, `gui.SystemMessages`, is the list of messages
down the left of the garage. The mod puts a single message there the first
time a version of it runs: its name, its version, and where it lives.

It does not explain itself. Whoever reads it installed the mod on purpose and
knows what it is for; the line that matters is the one saying where to go when
something is wrong.

Once per version, and not once per login. A mod that greets the player every
time they walk into the garage is a mod they uninstall. The version that was
last greeted is kept in `_seen.json`, in the mod's folder under res_mods; when the
file cannot be read or written the greeting simply does not repeat itself
within a session, and the worst case is that it shows again next time.

**Nothing here asks for money.** Wargaming's mod rules say that a mod
containing advertising, or enabling advertising in the game client, is to be
reported and stopped being used, and separately that mods are distributed for
free and not "against other material and (or) non-material remuneration". A
donation line inside the client is close enough to the first of those to leave
out, and the penalty there falls on the players, who are told to stop using
the mod. The project page is a different thing: where the mod came from and
where to report a problem with it, which is information about the mod rather
than a promotion. It is shown as plain text, and the support links stay on
that page, outside the client, where neither clause reaches. See
https://wgmods.net/pages/terms_of_use_en.

It also never writes to any chat channel, never appears in battle, and never
opens a browser.
"""

import json
import os

import BigWorld

from gui.mods.style_catalogue import VERSION

_HOME_URL = 'https://github.com/barwis/wot-mod-style-catalogue'
# What the link reads as. One word: the full address wrapped across two lines
# in the middle of a word, and the link is clicked, not copied.
_HOME_TEXT = u'github'
# The client only follows a link written this way. A plain <a href="http...">
# is drawn underlined like a link and then does nothing when it is clicked;
# so is target="_blank". Checked in 2.4.2.1 by pushing all three and clicking
# each one.
_HOME_LINK = u'<a href="event:%s">%s</a>' % (_HOME_URL, _HOME_TEXT)
_STATE_FILE = '_seen.json'

# Set once the greeting has gone out in this session, so that a hot reload or
# a second trip through the garage does not push it again before the file has
# been read back.
_said = False


def show_once():
    """Greet the player, if this version has not greeted them before."""
    global _said
    if _said:
        return
    try:
        if _seen() == VERSION:
            _said = True
            return
        _push(_message())
        _said = True
        _remember(VERSION)
        BigWorld.logInfo('StyleCatalogue', 'Greeted for version %s.' % VERSION, '')
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Greeting failed: %s' % e, '')


def forget():
    """Development: greet again on the next trip through the garage."""
    global _said
    _said = False
    path = _state_path()
    if path and os.path.isfile(path):
        os.remove(path)


def _message():
    # No description of what the mod does: whoever is reading this installed
    # it. Name, version, and where to go when something is wrong.
    name, version, lead = _styles()
    return u'%s %s\n%s%s' % (name, version, lead, _HOME_LINK)


def _styles():
    """The three pieces of the message, in the client's own text styles, so
    that it is dressed like the game's own notifications rather than like a
    mod. Chosen by pushing three sizes into the live client and looking at
    them beside the game's own messages: middleTitle is the title font at
    15px, and the next size up starts to dominate the panel. Plain text if
    the client ever moves these helpers: a greeting is not worth an
    exception."""
    try:
        from gui.shared.formatters import text_styles
        return (text_styles.middleTitle(u'Style Catalogue'),
                text_styles.neutral(VERSION),
                text_styles.standard(u'Visit the project page on '))
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'No text styles: %s' % e, '')
        return (u'Style Catalogue', VERSION, u'Project page: ')


def _push(text):
    from gui.SystemMessages import pushMessage, SM_TYPE
    pushMessage(text, type=SM_TYPE.Information)


def _state_path():
    """Beside the panel's own data file, which is already the one place the
    mod writes to."""
    from gui.mods.style_catalogue import ui_bridge
    data_dir = ui_bridge._get_data_dir()
    if data_dir is None:
        return None
    return os.path.join(data_dir, _STATE_FILE)


def _seen():
    """The version that was last greeted, or None."""
    path = _state_path()
    if not path or not os.path.isfile(path):
        return None
    try:
        with open(path, 'rb') as f:
            return json.loads(f.read().decode('utf-8')).get('greeted')
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Could not read %s: %s' % (_STATE_FILE, e), '')
        return None


def _remember(version):
    path = _state_path()
    if not path:
        return
    try:
        folder = os.path.dirname(path)
        if not os.path.isdir(folder):
            os.makedirs(folder)
        with open(path, 'wb') as f:
            f.write(json.dumps({'greeted': version}).encode('utf-8'))
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Could not write %s: %s' % (_STATE_FILE, e), '')
