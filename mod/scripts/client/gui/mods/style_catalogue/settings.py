# -*- coding: utf-8 -*-
"""What the mod remembers between sessions: `_seen.json`.

One small file holding one flat object. It has three keys so far:

- `greeted`: the version that last pushed the greeting, back when the
  greeting was once per version. Nothing reads it since 0.1.5, which greets
  once per login instead; it is left in the file, where it costs nothing, so
  that a player downgrading to an older build is greeted as they were. See
  `greeting.py`.
- `view`: `list` or `grid`, whichever the player last chose, so the panel
  opens the way they left it.
- `favourites`: the ids of the styles the player has starred.

Every write reads the file first and merges, because the keys are written at
different moments by different code; a plain overwrite would have the
greeting forget the chosen view every time the version changed.

**Where the file lives, and why it moved.** It used to sit beside the mod's
page, under `res_mods/<client version>/`. That path has the client version in
it, so every patch left the file behind in a folder nothing reads again.
Losing a remembered view preference that way costs nothing. Losing the
favourites does: they are a list the player built by hand, one star at a
time, and a mod that throws them away every few weeks is not worth starring
anything in. So the file now lives under `mods/configs/`, which no patch
touches, and `ensure()` carries the old one across the first time it runs.

`ensure()` also creates the file when there is nothing to carry across. It is
called once at startup rather than left to the first write, so that the file
is a fact from the player's first launch instead of a side effect of whether
the greeting happened to get through.

Nothing here raises. A preference that cannot be saved is not worth an error
in the player's log and is certainly not worth stopping the panel from
opening, so a failed read gives the default and a failed write is noted once
and dropped. The worst case is that the panel opens as a list and forgets a
star.
"""

import json
import os

import BigWorld

_FILE = '_seen.json'
# Under the game folder. Not under res_mods/<version>: see the note above.
_CONFIG_DIR = ('mods', 'configs', 'style_catalogue')

_path = None
_ensured = False


def get(key, default=None):
    """What was remembered under `key`, or `default`."""
    data = _read()
    if key in data:
        return data[key]
    return default


def put(key, value):
    """Remember `value` under `key`, leaving the other keys alone."""
    data = _read()
    if data.get(key) == value:
        return
    data[key] = value
    _write(data)


def favourites():
    """The ids of the starred styles, as a list of ints.

    Whatever is in the file is treated as suspect: it is a file on a player's
    disk, and a half-written or hand-edited one should cost a star, not the
    panel."""
    out = []
    seen = set()
    for value in get('favourites', []) or []:
        try:
            style_id = int(value)
        except (TypeError, ValueError):
            continue
        if style_id not in seen:
            seen.add(style_id)
            out.append(style_id)
    return out


def set_favourite(style_id, on):
    """Star or unstar one style."""
    try:
        style_id = int(style_id)
    except (TypeError, ValueError):
        return
    ids = favourites()
    if on and style_id not in ids:
        ids.append(style_id)
    elif not on and style_id in ids:
        ids.remove(style_id)
    else:
        return
    put('favourites', ids)


def ensure():
    """Make the file exist, carrying the pre-0.1.4 one across if it is there.

    Safe to call again, and cheap after the first time: the file is only
    looked for once a session."""
    global _ensured
    if _ensured:
        return
    _ensured = True
    p = path()
    if not p or os.path.isfile(p):
        return
    old = _old_path()
    data = _read_file(old) if old else {}
    if data:
        BigWorld.logInfo('StyleCatalogue', 'Carrying %s across from %s.' % (
            _FILE, old), '')
    _write(data)


def path():
    """Where the file is, or None when the game folder cannot be found."""
    global _path
    if _path is None:
        folder = _game_dir()
        if folder:
            _path = os.path.join(folder, *(_CONFIG_DIR + (_FILE,)))
    return _path


def forget():
    """Development: throw the file away, the old one included, so that the
    next start is a first start."""
    global _ensured
    _ensured = False
    for p in (path(), _old_path()):
        try:
            if p and os.path.isfile(p):
                os.remove(p)
        except Exception as e:
            BigWorld.logInfo('StyleCatalogue', 'Could not remove %s: %s' % (p, e), '')


def _game_dir():
    """The game's own folder.

    The client runs with it as the working directory, which is how the rest
    of the mod finds res_mods. The second route is for the case where it does
    not: res_mods/<version> is two folders down from it."""
    cwd = os.getcwd()
    if os.path.isdir(os.path.join(cwd, 'res')) or os.path.isdir(os.path.join(cwd, 'mods')):
        return cwd
    try:
        from gui.mods.style_catalogue import ui_bridge
        version_dir = ui_bridge._find_res_mods_version_dir()
        if version_dir:
            return os.path.dirname(os.path.dirname(version_dir))
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Game folder lookup failed: %s' % e, '')
    return None


def _old_path():
    """Where the file sat before 0.1.4, under res_mods/<client version>."""
    try:
        from gui.mods.style_catalogue import ui_bridge
        data_dir = ui_bridge._get_data_dir()
        if data_dir is None:
            return None
        return os.path.join(data_dir, _FILE)
    except Exception:
        return None


def _read():
    return _read_file(path())


def _read_file(p):
    if not p or not os.path.isfile(p):
        return {}
    try:
        with open(p, 'rb') as f:
            data = json.loads(f.read().decode('utf-8'))
        return data if isinstance(data, dict) else {}
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Could not read %s: %s' % (p, e), '')
        return {}


def _write(data):
    p = path()
    if not p:
        return
    try:
        folder = os.path.dirname(p)
        if not os.path.isdir(folder):
            os.makedirs(folder)
        with open(p, 'wb') as f:
            f.write(json.dumps(data).encode('utf-8'))
    except Exception as e:
        BigWorld.logInfo('StyleCatalogue', 'Could not write %s: %s' % (p, e), '')
