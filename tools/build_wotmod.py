# -*- coding: utf-8 -*-
"""
Build or install the Style Catalogue mod.

    python tools/build_wotmod.py
        Build build/com.github.style_catalogue_<version>_wot_<client>.wotmod,
        the package
        players copy into <game>/mods/<client version>/.

    python tools/build_wotmod.py --dev --wot-path "D:\\Games\\World_of_Tanks_EU"
        Development install: copy the mod's files into
        <game>/res_mods/<client version>/ instead, where they can be changed
        and hot-reloaded. Add --repl to install the development REPL too
        (see docs/DEVELOPMENT.md; never give that file to players).

The game runs Python 2.7, so the .pyc files must be compiled by a Python 2.7
interpreter. The script itself runs on Python 2.7 or 3 and looks for one:
--python27, then the PYTHON27 environment variable, then the interpreter
running the script, then the usual places.

A .wotmod is a ZIP archive *without compression*:

    meta.xml
    res/
      scripts/client/gui/mods/mod_style_catalogue.pyc
      scripts/client/gui/mods/style_catalogue/*.pyc
      gui/gameface/style_catalogue/      the panel: HTML, CSS, JS
      gui/gen_resources/style_catalogue.json   registers the three layouts

Only the files listed in PYTHON_FILES and RESOURCE_FILES go into the package.
Nothing from dev/, tools/ or docs/ does, and the build stops if the finished
package holds anything else.
"""
from __future__ import print_function

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import zipfile

MOD_ID = 'com.github.style_catalogue'

# The client this build is made and tested against. It goes in the package's
# name and description, because a .wotmod is installed under
# <game>/mods/<client version>/ and the client's Python and its Gameface
# views change between versions. Read the client's own from its version.xml:
# <version> v.2.4.2.1 #1011 </version>. Bump this when the mod is tested on
# a newer client.
WOT_VERSION = '2.4.2.1'

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD_DIR = os.path.join(PROJECT_ROOT, 'mod')
DEV_DIR = os.path.join(PROJECT_ROOT, 'dev')
BUILD_DIR = os.path.join(PROJECT_ROOT, 'build')

def _mod_version():
    """The version, read from the mod's own package. One place for it: the
    client code needs it too, to greet the player once per version."""
    init_py = os.path.join(MOD_DIR, 'scripts', 'client', 'gui', 'mods',
                           'style_catalogue', '__init__.py')
    with open(init_py, 'r') as f:
        found = re.search(r"^VERSION = '([^']+)'", f.read(), re.M)
    if not found:
        raise SystemExit('ERROR: no VERSION in %s' % init_py)
    return found.group(1)


MOD_VERSION = _mod_version()

PYTHON_FILES = [
    'scripts/client/gui/mods/mod_style_catalogue.py',
    'scripts/client/gui/mods/style_catalogue/__init__.py',
    'scripts/client/gui/mods/style_catalogue/core.py',
    'scripts/client/gui/mods/style_catalogue/styles_data.py',
    'scripts/client/gui/mods/style_catalogue/shop.py',
    'scripts/client/gui/mods/style_catalogue/store.py',
    'scripts/client/gui/mods/style_catalogue/ui_bridge.py',
    'scripts/client/gui/mods/style_catalogue/preview.py',
    'scripts/client/gui/mods/style_catalogue/preview_screen.py',
    'scripts/client/gui/mods/style_catalogue/heading.py',
    'scripts/client/gui/mods/style_catalogue/menu_button.py',
    'scripts/client/gui/mods/style_catalogue/greeting.py',
]

# Development only, from dev/: never packaged.
# Installed by every --dev: reloads the mod in a running client.
DEV_PYTHON_FILES = [
    'scripts/client/gui/mods/style_catalogue/hot_reload.py',
]
# Installed by --dev --repl only: runs code sent to 127.0.0.1:2222.
REPL_PYTHON_FILES = [
    'scripts/client/gui/mods/mod_debug_repl.py',
]

# _data.js is deliberately absent: see below.
RESOURCE_FILES = [
    'gui/gameface/style_catalogue/index.html',
    'gui/gameface/style_catalogue/styles.css',
    'gui/gameface/style_catalogue/app.js',
    'gui/gameface/style_catalogue/heading.html',
    'gui/gameface/style_catalogue/heading.css',
    'gui/gameface/style_catalogue/heading.js',
    'gui/gameface/style_catalogue/button.html',
    'gui/gameface/style_catalogue/button.css',
    'gui/gameface/style_catalogue/button.js',
    'gui/gen_resources/style_catalogue.json',
]

# The catalogue the panel reads, gui/gameface/style_catalogue/_data.js, is
# NOT packaged. The mod writes it into res_mods at run time, before the view
# is created. A placeholder used to be shipped so that the page's
# <script src="coui://..."> never missed, and in a development install it was
# harmlessly shadowed by the real file. In a package it is the other way
# round: the package's copy wins over res_mods, so the page loaded
# `window.__STYLES_DATA__ = null` and the panel came up empty, with the real
# 1 MB file sitting on disk unread. Do not add it back.
META_XML = '''<?xml version="1.0" encoding="utf-8"?>
<root>
    <id>{id}</id>
    <version>{version}</version>
    <name>Style Catalogue</name>
    <description>Browse and preview tank styles in the garage. For World of Tanks {wot}.</description>
</root>
'''


def _makedirs(path):
    if path and not os.path.isdir(path):
        os.makedirs(path)


def _is_python27(command):
    try:
        out = subprocess.check_output(
            command + ['-c', 'import sys; print("%d.%d" % sys.version_info[:2])'],
            stderr=subprocess.STDOUT)
    except Exception:
        return False
    return out.decode('ascii', 'replace').strip() == '2.7'


def find_python27(explicit=None):
    """The command (a list) that starts a Python 2.7 interpreter."""
    candidates = []
    if explicit:
        candidates.append([explicit])
    if os.environ.get('PYTHON27'):
        candidates.append([os.environ['PYTHON27']])
    if sys.version_info[:2] == (2, 7):
        candidates.append([sys.executable])
    candidates += [['py', '-2.7'], ['python2.7'], ['python2'],
                   [r'C:\Python27\python.exe']]
    for command in candidates:
        if _is_python27(command):
            return command
    raise SystemExit('ERROR: no Python 2.7 interpreter found. The game needs .pyc files '
                     'compiled by Python 2.7: pass --python27 <path to python.exe> '
                     'or set the PYTHON27 environment variable.')


def compile_python(python27, src_path, dst_path, shown_path):
    """Compile a .py to a Python 2.7 .pyc. shown_path is the file name kept
    inside the .pyc (it appears in tracebacks), so the builder's own folders
    stay out of the package."""
    _makedirs(os.path.dirname(dst_path))
    code = 'import py_compile, sys; py_compile.compile(sys.argv[1], sys.argv[2], sys.argv[3], doraise=True)'
    if subprocess.call(python27 + ['-c', code, src_path, dst_path, shown_path]) != 0:
        raise SystemExit('ERROR: Python 2.7 could not compile %s' % src_path)


def build_wotmod(python27):
    """Build the .wotmod package and return its path."""
    _makedirs(BUILD_DIR)
    tmp_dir = os.path.join(BUILD_DIR, 'tmp')
    wotmod_name = '%s_%s_wot_%s.wotmod' % (MOD_ID, MOD_VERSION, WOT_VERSION)
    wotmod_path = os.path.join(BUILD_DIR, wotmod_name)
    print('Building %s ...' % wotmod_name)

    entries = []  # (path in the archive, file on disk)
    for rel in PYTHON_FILES:
        pyc_tmp = os.path.join(tmp_dir, rel + 'c')
        compile_python(python27, os.path.join(MOD_DIR, rel), pyc_tmp, rel)
        entries.append(('res/' + rel + 'c', pyc_tmp))
    for rel in RESOURCE_FILES:
        entries.append(('res/' + rel, os.path.join(MOD_DIR, rel)))

    # The game reads packages that are stored, not compressed, and expects
    # an entry for every folder.
    folders = set()
    for name, _ in entries:
        parts = name.split('/')[:-1]
        for i in range(1, len(parts) + 1):
            folders.add('/'.join(parts[:i]) + '/')

    with zipfile.ZipFile(wotmod_path, 'w', zipfile.ZIP_STORED) as zf:
        zf.writestr('meta.xml', META_XML.format(
            id=MOD_ID, version=MOD_VERSION, wot=WOT_VERSION))
        for folder in sorted(folders):
            zf.writestr(zipfile.ZipInfo(folder), b'')
        for name, path in entries:
            zf.write(path, name, zipfile.ZIP_STORED)
            print('  Added: %s' % name)

    shutil.rmtree(tmp_dir, ignore_errors=True)
    check_package(wotmod_path)
    with open(wotmod_path, 'rb') as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    print('Built: %s' % wotmod_path)
    print('SHA-256: %s' % digest)
    return wotmod_path


def check_package(wotmod_path):
    """Stop if the package is not exactly what a release should hold: the
    listed files, stored without compression, and nothing for development."""
    expected = set(['meta.xml'])
    expected.update('res/' + rel + 'c' for rel in PYTHON_FILES)
    expected.update('res/' + rel for rel in RESOURCE_FILES)
    with zipfile.ZipFile(wotmod_path) as zf:
        infos = zf.infolist()
    files = set(i.filename for i in infos if not i.filename.endswith('/'))
    problems = []
    for name in sorted(files - expected):
        problems.append('unexpected file: %s' % name)
    for name in sorted(expected - files):
        problems.append('missing file: %s' % name)
    for info in infos:
        if info.compress_type != zipfile.ZIP_STORED:
            problems.append('compressed entry: %s' % info.filename)
        if 'debug_repl' in info.filename or 'hot_reload' in info.filename:
            problems.append('development file: %s' % info.filename)
    if problems:
        os.remove(wotmod_path)
        raise SystemExit(os.linesep.join(
            ['ERROR: the package is not fit for release:'] + ['  ' + p for p in problems]))
    print('Checked: %d files, stored, no development files.' % len(files))


def client_version(wot_path):
    """The client's version from its version.xml, e.g. 2.4.2.1."""
    version_xml = os.path.join(wot_path, 'version.xml')
    if os.path.isfile(version_xml):
        with open(version_xml, 'r') as f:
            found = re.search(r'<version>\s*v\.(\d+\.\d+\.\d+\.\d+)', f.read())
            if found:
                return found.group(1)
    return None


def dev_install(python27, wot_path, wot_version, with_repl):
    """Copy the mod into res_mods: the .py (for hot reload) with its .pyc
    beside it (what the mod loader looks for), and the page's files."""
    target = os.path.join(wot_path, 'res_mods', wot_version)
    print('Development install to: %s' % target)

    sources = [(MOD_DIR, rel) for rel in PYTHON_FILES]
    sources += [(DEV_DIR, rel) for rel in DEV_PYTHON_FILES]
    if with_repl:
        sources += [(DEV_DIR, rel) for rel in REPL_PYTHON_FILES]
    for base, rel in sources:
        dst = os.path.join(target, rel)
        _makedirs(os.path.dirname(dst))
        shutil.copy2(os.path.join(base, rel), dst)
        compile_python(python27, os.path.join(base, rel), dst + 'c', rel)
        print('  Installed: %s' % rel)

    for rel in RESOURCE_FILES:
        dst = os.path.join(target, rel)
        _makedirs(os.path.dirname(dst))
        # The running game writes the style list into _data.js; the empty
        # one from the repository must not replace it.
        if rel.endswith('_data.js') and os.path.isfile(dst):
            print('  Kept existing: %s' % rel)
            continue
        shutil.copy2(os.path.join(MOD_DIR, rel), dst)
        print('  Copied: %s' % rel)

    if with_repl:
        print('The development REPL is installed: it runs any code sent to 127.0.0.1:2222.')
    print('Development install complete.')


def main():
    parser = argparse.ArgumentParser(description='Build or install the Style Catalogue mod')
    parser.add_argument('--dev', action='store_true',
                        help='install into <game>/res_mods/<version> instead of building a package')
    parser.add_argument('--repl', action='store_true',
                        help='with --dev: also install the development REPL (mod_debug_repl)')
    parser.add_argument('--wot-path',
                        help='the game folder, for --dev (default: the WOT_PATH environment variable)')
    parser.add_argument('--version',
                        help='client version, for --dev (default: read from the game\'s version.xml)')
    parser.add_argument('--python27',
                        help='path to a Python 2.7 interpreter (default: PYTHON27, then a search)')
    args = parser.parse_args()

    python27 = find_python27(args.python27)

    if not args.dev:
        if args.repl:
            raise SystemExit('ERROR: --repl only goes with --dev; the REPL is never packaged.')
        build_wotmod(python27)
        return

    wot_path = args.wot_path or os.environ.get('WOT_PATH')
    if not wot_path or not os.path.isdir(wot_path):
        raise SystemExit('ERROR: give the game folder with --wot-path (or set WOT_PATH).')
    version = args.version or client_version(wot_path)
    if not version:
        raise SystemExit('ERROR: could not read the client version from version.xml. Use --version.')
    dev_install(python27, wot_path, version, args.repl)


if __name__ == '__main__':
    main()
