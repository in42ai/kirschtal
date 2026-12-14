"""Live two-team replication, client prediction and terrain resynchronisation."""

from contextlib import ExitStack
import sys
from run import ROOT, WORK, start_server, wait_for

with ExitStack() as stack:
    start, container = start_server(stack, "--relay" in sys.argv, 18767)

    def launch(name, code):
        return start(name, [
            ROOT / ".tools/Godot.app/Contents/MacOS/Godot", "--headless", "--path", "game",
            "--script", "../tests/net/sync_test.gd", "--log-file", WORK / f"{name}-engine.log",
            "--", "ws://127.0.0.1:18767", code,
        ])

    host = launch("sync-host", "host")
    code = wait_for(*host, r"ROOM [A-Z2-9]{6}").split()[1]
    clients = [launch(f"sync-{i}", code) for i in range(3)]
    for log, proc in [host, *clients]:
        status = proc.wait(timeout=35)
        text = log.read_text()
        assert status == 0 and "ERROR:" not in text, text
        assert ("COMPLETE sync" if proc == host[1] else "MATCH") in text, text
    print("PASS 4 players, 2 arenas, private notices, movement, budget, enemy, pit and section repair")
