# -*- coding: utf-8 -*-
"""
Talk to the development REPL inside a running World of Tanks client.

The REPL is dev/scripts/client/gui/mods/mod_debug_repl.py, installed by
`build_wotmod.py --dev --repl`. It listens on 127.0.0.1 only and runs the
Python 2.7 code it is sent inside the game. Never ship it.

Usage:
    python tools/repl_connect.py --reload          # hot-reload the mod
    python tools/repl_connect.py --exec "echo(BigWorld.time())"
    python tools/repl_connect.py --file snippet.py

Code runs on the REPL's own thread. Anything that touches the game's UI
belongs on the main thread: wrap it in BigWorld.callback(0.0, function).
echo(text) sends text back here and writes it to the game's log.

Works with Python 2.7 and Python 3.
"""
from __future__ import print_function

import argparse
import io
import socket
import sys

END_MARK = b'\n---END---\n'
RELOAD = ('from gui.mods.style_catalogue import hot_reload\n'
          'reload(hot_reload)\n'
          'hot_reload.reload_all()\n'
          'echo("Hot reload requested; see [StyleCatalogue] lines in the game log.")\n')


def send(code, host, port, timeout):
    """Send code to the REPL and return what it answers."""
    try:
        sock = socket.create_connection((host, port), timeout=5)
    except socket.error as e:
        print('Could not connect to %s:%d. Is the game running with mod_debug_repl installed?' % (host, port))
        print('Error: %s' % e)
        sys.exit(1)
    sock.sendall(code.encode('utf-8') + END_MARK)
    sock.settimeout(timeout)
    answer = b''
    while True:
        try:
            chunk = sock.recv(4096)
        except socket.timeout:
            break
        if not chunk:
            break
        answer += chunk
    sock.close()
    return answer.decode('utf-8', 'replace').strip()


def main():
    parser = argparse.ArgumentParser(description='Send Python code to the in-game development REPL')
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument('--reload', action='store_true', help='hot-reload the Style Catalogue mod')
    what.add_argument('--exec', dest='code', help='run this Python 2.7 code in the game')
    what.add_argument('--file', help='run the Python 2.7 code in this file in the game')
    parser.add_argument('--host', default='127.0.0.1', help='REPL host (default: 127.0.0.1)')
    parser.add_argument('--port', type=int, default=2222, help='REPL port (default: 2222)')
    parser.add_argument('--timeout', type=float, default=5.0, help='seconds to wait for the answer (default: 5)')
    args = parser.parse_args()

    if args.reload:
        code = RELOAD
    elif args.file:
        with io.open(args.file, 'r', encoding='utf-8') as f:
            code = f.read()
    else:
        code = args.code
    answer = send(code, args.host, args.port, args.timeout)
    if answer:
        print(answer)


if __name__ == '__main__':
    main()
