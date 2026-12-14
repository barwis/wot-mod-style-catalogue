# -*- coding: utf-8 -*-
"""One line in the garage's message list, once per login.

The client's service channel, `gui.SystemMessages`, is the Notification
Center in the bottom right of the garage. The mod puts a single message
there: its name and version, and either where it lives or, when there is a
newer release on GitHub, which version that is -- on its own line, in the
game's bright green, the version number itself a bold, underlined link to
the releases page -- and where to get it, on the line under that.

It does not explain itself. Whoever reads it installed the mod on purpose and
knows what it is for; the line that matters is the one saying where to go when
something is wrong, or that there is something newer to fetch.

**Once per login, and not once per battle.** Until 0.1.5 it was once per
version, kept in `_seen.json` under `greeted`, on the reasoning that a mod
which greets the player every time they walk into the garage is a mod they
uninstall. The owner asked for every login instead, so that the update line
has a chance to be read more than once. The module-level `_said` is what holds
it to one message: it lives as long as the client's Python does, which is one
login, and returning to the garage from a battle re-enters the lobby without
clearing it. The `greeted` key is no longer read; it is left in the file,
where it costs nothing.

**The version check.** `updates.py` asks GitHub for the newest release, and
the message waits for that answer before it goes out -- a few seconds at
most, and it goes out regardless if the answer never comes. One message that
says everything beats a greeting followed by a correction.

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

import BigWorld

from gui.mods.style_catalogue import VERSION, updates

_HOME_URL = 'https://github.com/barwis/wot-mod-style-catalogue'
# Where the update line points. The releases page, not a file: the asset's
# name carries the version, and the mod must not guess at a filename that a
# release may not have attached.
_RELEASES_URL = _HOME_URL + '/releases/latest'
# What the link reads as. One word: the full address wrapped across two lines
# in the middle of a word, and the link is clicked, not copied.
_HOME_TEXT = u'github'


def _link(url):
    """The client only follows a link written this way. A plain
    <a href="http..."> is drawn underlined like a link and then does nothing
    when it is clicked; so is target="_blank". Checked in 2.4.2.1 by pushing
    all three and clicking each one."""
    return u'<a href="event:%s">%s</a>' % (url, _HOME_TEXT)


# Set once the greeting has gone out in this login, so that a hot reload or a
# trip back from a battle does not push a second one.
_said = False
# Set while the version check is out, so that a second trip through the garage
# arriving before the answer does not start a second message on its way.
_asking = False


def show_once():
    """Greet the player, once per login, with the version check's answer in
    it. Returns at once: the message goes out when the check answers."""
    global _asking
    if _said or _asking:
        return
    _asking = True
    try:
        updates.check(_say)
    except Exception as e:
        _asking = False
        BigWorld.logInfo('StyleCatalogue', 'Version check failed: %s' % e, '')
        _say()


def _say():
    """Push the message. Called by the version check, whether it found an
    answer or not."""
    global _said, _asking
    _asking = False
    if _said:
        return
    try:
        _push(_message())
        _said = True
        BigWorld.logInfo('StyleCatalogue', 'Greeted for version %s.' % VERSION, '')
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Greeting failed: %s' % e, '')


def new_login():
    """A fresh sign-in: greet again, and ask GitHub again.

    Called by `core` when the garage is reached with no battle behind it --
    the client's first garage of the session, or a logout and a new sign-in
    while the client stayed open. Coming back from a battle does not call it,
    which is the whole point: a message after every battle is a message
    nobody reads twice.
    """
    forget()


def forget():
    """Development: greet again, and ask GitHub again, on the next trip
    through the garage."""
    global _said, _asking
    _said = False
    _asking = False
    updates.forget()


def _message():
    # No description of what the mod does: whoever is reading this installed
    # it. Name, version, and either where to go when something is wrong or
    # what to fetch.
    #
    # Three lines when there is something newer, and the news gets its own:
    # the owner asked for "New version available: x.y.z" in green, with the
    # download on a line of its own under it.
    name, version = _name_and_version()
    newer = updates.newer_version()
    if newer:
        return u'%s %s\n%s\n%s%s%s' % (
            name, version, _news(newer),
            _prose(u'Download it from '), _link(_RELEASES_URL), _PADDING)
    return u'%s %s\n%s%s%s' % (name, version,
                               _prose(u'Visit the project page on '),
                               _link(_HOME_URL), _PADDING)


def _name_and_version():
    """The title and the mod's own version, in the client's own text styles,
    so that the message is dressed like the game's own notifications rather
    than like a mod. The size was chosen by pushing three of them into the
    live client and looking at them beside the game's own messages:
    middleTitle is the title font at 15px, and the next size up starts to
    dominate the panel. Plain text if the client ever moves these helpers: a
    greeting is not worth an exception."""
    try:
        from gui.shared.formatters import text_styles
        return (text_styles.middleTitle(u'Style Catalogue'),
                text_styles.neutral(VERSION))
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'No text styles: %s' % e, '')
        return (u'Style Catalogue', VERSION)


# An empty line under the message. The Notification Center fades its panel
# out towards the bottom with a black gradient, and the last line of a
# message sits in it: the link to the project page, or the one to the
# release, is the line that most wants to be read and was the one being
# dimmed. A blank line takes the gradient instead.
#
# A non-breaking space, not a bare newline: trailing whitespace is the first
# thing a text renderer throws away, and this one is asked for an empty line
# it cannot trim.
_PADDING = u'\n\xa0'

# The version number's own green. Brighter than anything the client's text
# styles offer: `successBright`, #80D43A, is the most vivid of those, and the
# owner asked for more. Picked on screen from three candidates on
# 2026-12-14, and read back out of the approved screenshot's pixels rather
# than guessed at: #80D43A, #9BFF3C and this one were pushed side by side. It is the one hand-picked colour in the mod -- every
# other colour, face and size here comes from the game's own helpers -- and
# it is spent on the three characters the message exists to deliver.
_NEWS_COLOUR = '#B6FF00'


def _news(newer):
    """The news line: the new version number is itself the link, bold,
    underlined, and in a vivid green of its own.

    The lead text goes through the client's own green helper, so its face and
    size stay the game's; only the number is coloured by hand. Checked on
    screen in 2.4.2.1: colour survives inside a link, `<b>` and `<u>` apply,
    and the link opens the releases page when clicked.

    The line under it, "Download it from github", stays. It is not a
    duplicate of this link: the owner looked at both and kept it. A line that
    names a version reads as news, and a player who has decided to go and get
    the thing looks for the word, not for the number.
    """
    return _green(u'New version available: ') + (
        u'<b><u><a href="event:%s">'
        u'<font face=\'$FieldFont\' size=\'14\' color=\'%s\'>%s</font>'
        u'</a></u></b>' % (_RELEASES_URL, _NEWS_COLOUR, newer))


def _green(text):
    """The news of a new version, in the game's bright green.

    `successBright` is #80D43A, the green the client uses for a gain. Its
    neighbour `success` is #497212, a dark olive that would be hard to read
    on the notification panel's near-black background; both were read out of
    the live client before this was picked."""
    return _styled('successBright', text)


def _prose(text):
    """A run of ordinary message text."""
    return _styled('standard', text)


def _styled(style, text):
    try:
        from gui.shared.formatters import text_styles
        return getattr(text_styles, style)(text)
    except Exception:
        return text


def _push(text):
    from gui.SystemMessages import pushMessage, SM_TYPE
    pushMessage(text, type=SM_TYPE.Information)
