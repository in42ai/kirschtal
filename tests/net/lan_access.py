"""Password-protected LAN discovery, direct join and drop-in. Run python3 tests/net/lan_access.py."""

from contextlib import ExitStack
import os
import secrets
import socket
import subprocess as sp
from run import ROOT, WORK, stop, wait_for

work = WORK / "lan-access"
work.mkdir(parents=True, exist_ok=True)
password = secrets.token_urlsafe(18)
with ExitStack() as stack:
    # Reserve an unused local port without listening. LAN discovery must work
    # even when no Nostr relay accepts a connection.
    offline = stack.enter_context(socket.socket())
    offline.bind(("127.0.0.1", 0))
    relay = f"ws://127.0.0.1:{offline.getsockname()[1]}"

    def launch(role):
        log = work / f"{role}.log"
        with log.open("w") as out:
            proc = sp.Popen([
                ROOT / "scripts/godot", "--headless", "--script", "../tests/net/lan_access.gd",
                "--log-file", work / f"{role}-engine.log", "--", role, relay,
            ], cwd=ROOT, stdout=out, stderr=sp.STDOUT,
                env={**os.environ, "KIRSCHTAL_TEST_PASSWORD": password})
        stack.callback(stop, proc)
        return log, proc

    host = launch("host")
    wait_for(*host, "LAN_ACCESS_OPEN")
    guest = launch("guest")
    for (log, proc), marker in [(guest, "LAN_ACCESS_REJOINED"), (host, "LAN_ACCESS_COMPLETE")]:
        status = proc.wait(timeout=70)
        text = log.read_text()
        assert password not in text, "Password leaked into the console log"
        assert status == 0 and marker in text and "ERROR:" not in text, text
    print("PASS protected LAN, rejected missing/wrong passwords, direct IP, discovery, late join and departure")
