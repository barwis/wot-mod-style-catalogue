# -*- coding: utf-8 -*-
"""
Lightweight TCP REPL for WoT mod development.
Listens on localhost:2222 for Python code to exec.
Remove this mod for production builds.
"""
from __future__ import print_function

import BigWorld
import socket
import threading
import sys
import traceback

_PORT = 2222
_server_thread = None
_running = False


def init():
    global _server_thread, _running
    _running = True
    _server_thread = threading.Thread(target=_serve)
    _server_thread.daemon = True
    _server_thread.start()
    BigWorld.logInfo('DebugREPL', 'REPL server starting on port %d' % _PORT, '')


def fini():
    global _running
    _running = False
    BigWorld.logInfo('DebugREPL', 'REPL server stopping.', '')


def _serve():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        srv.bind(('127.0.0.1', _PORT))
    except socket.error as e:
        BigWorld.logInfo('DebugREPL', 'Cannot bind port %d: %s' % (_PORT, e), '')
        return
    srv.listen(1)
    srv.settimeout(2.0)
    BigWorld.logInfo('DebugREPL', 'Listening on 127.0.0.1:%d' % _PORT, '')

    while _running:
        try:
            conn, addr = srv.accept()
        except socket.timeout:
            continue
        except Exception:
            break

        try:
            _handle_connection(conn)
        except Exception as e:
            BigWorld.logInfo('DebugREPL', 'Connection error: %s' % e, '')
        finally:
            try:
                conn.close()
            except Exception:
                pass

    srv.close()


def _handle_connection(conn):
    conn.settimeout(30.0)
    buf = b''
    while True:
        try:
            chunk = conn.recv(4096)
        except socket.timeout:
            break
        if not chunk:
            break
        buf += chunk
        if b'\n---END---\n' in buf:
            break

    code = buf.replace(b'\n---END---\n', b'').decode('utf-8', errors='replace').strip()
    if not code:
        return

    output = _exec_code(code)
    try:
        conn.sendall(output.encode('utf-8', errors='replace'))
    except Exception:
        pass


def _exec_code(code):
    out_lines = []

    def echo(msg):
        out_lines.append(str(msg))
        BigWorld.logInfo('DebugREPL', str(msg), '')

    ns = {
        '__builtins__': __builtins__,
        'BigWorld': BigWorld,
        'echo': echo,
        'reload': reload,
        'sys': sys,
    }

    try:
        exec(code, ns)
    except Exception:
        out_lines.append(traceback.format_exc())

    return '\n'.join(out_lines) + '\n'
