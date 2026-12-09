# -*- coding: utf-8 -*-
"""
Build or install the Styles Browser mod.

    python tools/build_wotmod.py
        Build build/com.github.styles_browser_<version>.wotmod, the package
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
      scripts/client/gui/mods/mod_styles_browser.pyc
      scripts/client/gui/mods/styles_browser/*.pyc
      gui/gameface/styles_browser/      the panel: HTML, CSS, JS
      gui/gen_resources/styles_browser.json   registers the two layouts
"""
from __future__ import print_function

import argparse
import os
import re
import shutil
import subprocess
import sys
import zipfile

MOD_ID = 'com.github.styles_browser'
MOD_VERSION = '0.1.0'

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD_DIR = os.path.join(PROJECT_ROOT, 'mod')
DEV_DIR = os.path.join(PROJECT_ROOT, 'dev')
BUILD_DIR = os.path.join(PROJECT_ROOT, 'build')

PYTHON_FILES = [
    'scripts/client/gui/mods/mod_styles_browser.py',
    'scripts/client/gui/mods/styles_browser/__init__.py',
    'scripts/client/gui/mods/styles_browser/core.py',
    'scripts/client/gui/mods/styles_browser/styles_data.py',
    'scripts/client/gui/mods/styles_browser/shop.py',
    'scripts/client/gui/mods/styles_browser/store.py',
    'scripts/client/gui/mods/styles_browser/ui_bridge.py',
    'scripts/client/gui/mods/styles_browser/preview.py',
    'scripts/client/gui/mods/styles_browser/preview_screen.py',
    'scripts/client/gui/mods/styles_browser/heading.py',
    'scripts/client/gui/mods/styles_browser/hot_reload.py',
]

# Development only: a REPL that runs code sent to 127.0.0.1:2222.
DEV_PYTHON_FILES = [
    'scripts/client/gui/mods/mod_debug_repl.py',
]

RESOURCE_FILES = [
    'gui/gameface/styles_browser/index.html',
    'gui/gameface/styles_browser/styles.css',
    'gui/gameface/styles_browser/app.js',
    'gui/gameface/styles_browser/heading.html',
    'gui/gameface/styles_browser/heading.css',
    'gui/gameface/styles_browser/heading.js',
    'gui/gameface/styles_browser/_data.js',
    'gui/gen_resources/styles_browser.json',
]

META_XML = '''<?xml version="1.0" encoding="utf-8"?>
<root>
    <id>{id}</id>
    <version>{version}</version>
    <name>Styles Browser</name>
    <description>Browse and preview tank styles in the garage.</description>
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
    wotmod_name = '%s_%s.wotmod' % (MOD_ID, MOD_VERSION)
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
        zf.writestr('meta.xml', META_XML.format(id=MOD_ID, version=MOD_VERSION))
        for folder in sorted(folders):
            zf.writestr(zipfile.ZipInfo(folder), b'')
        for name, path in entries:
            zf.write(path, name, zipfile.ZIP_STORED)
            print('  Added: %s' % name)

    shutil.rmtree(tmp_dir, ignore_errors=True)
    print('Built: %s' % wotmod_path)
    return wotmod_path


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
    if with_repl:
        sources += [(DEV_DIR, rel) for rel in DEV_PYTHON_FILES]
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
    parser = argparse.ArgumentParser(description='Build or install the Styles Browser mod')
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
