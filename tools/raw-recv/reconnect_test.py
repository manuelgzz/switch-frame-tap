#!/usr/bin/env python3
"""Loopback regression: malformed TCP header/payload must close, app reconnects.
Uses real viewer process, no Switch/GPU needed. The pinned host must remain
127.0.0.1 instead of falling back to another host on the LAN.
"""
import os
import signal
import socket
import struct
import subprocess
import tempfile
from pathlib import Path

VIEW = Path(__file__).resolve().with_name("raw-view")


def header(length=0, flags=0):
    return struct.pack("<IHHIIIIII", 0x52544653, 2, flags, 1280, 720, 0, length, 0, 1)


def await_close(conn):
    conn.settimeout(8)
    try:
        while conn.recv(4096):
            pass
    except ConnectionResetError:
        pass


with tempfile.TemporaryDirectory() as td, socket.socket() as server:
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 9950))
    server.listen(2)
    server.settimeout(15)
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_RENDER_DRIVER="software",
               SDL_AUDIODRIVER="dummy", XDG_DATA_HOME=td, XDG_STATE_HOME=td,
               XDG_CONFIG_HOME=td, HOME=td)
    config = Path(td) / "switch-frame-tap" / "viewer"
    config.mkdir(parents=True)
    (config / "viewer.ini").write_text("update_check=0\nhwdec=0\n")
    viewer = subprocess.Popen([str(VIEW), "--app", "--net", "127.0.0.1"], env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        # Header partially delivered; connection cannot be resynchronized.
        conn, _ = server.accept()
        with conn:
            conn.sendall(header(64, 2)[:11])
            await_close(conn)
        # Header completed, no body (zero bytes is NOT an idle header now).
        conn, _ = server.accept()
        with conn:
            conn.sendall(header(64, 2))
            await_close(conn)
        # Prove it accepted another session.
        conn, _ = server.accept()
        with conn:
            conn.sendall(header())
            conn.settimeout(5)
            assert conn.recv(4096).startswith(b"SFT")
            viewer.send_signal(signal.SIGINT)
            viewer.wait(timeout=8)
        log = (Path(td) / "switch-frame-tap" / "viewer.log").read_text()
        assert viewer.returncode == 0, log
        assert "partial packet timed out" in log, log
        assert "missing packet payload" in log, log
        assert log.count("network: connected to 127.0.0.1") >= 3, log
    except Exception:
        path = Path(td) / "switch-frame-tap" / "viewer.log"
        if path.exists(): print(path.read_text())
        raise
    finally:
        if viewer.poll() is None:
            viewer.kill()
            viewer.wait()
print("TCP reconnect: partial header, missing payload, third session OK")
