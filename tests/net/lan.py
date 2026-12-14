"""Direct LAN play with no signalling service. Run python3 tests/net/lan.py 16 for a full room."""

from contextlib import ExitStack
import re
import subprocess as sp
import sys
from run import ROOT, WORK, stop, wait_for

count = int(sys.argv[1]) if len(sys.argv) > 1 else 2
if not 2 <= count <= 16:
    raise SystemExit("Expected 2–16 players")
work = WORK / "lan"
work.mkdir(parents=True, exist_ok=True)

with ExitStack() as stack:
    def launch(role, script="lan"):
        log = work / f"{role}.log"
        with log.open("w") as out:
            proc = sp.Popen([
                ROOT / "scripts/godot", "--headless", "--script", f"../tests/net/{script}.gd",
                "--log-file", work / f"{role}-engine.log", "--", str(count), role,
            ], cwd=ROOT, stdout=out, stderr=sp.STDOUT)
        stack.callback(stop, proc)
        return log, proc

    host = launch("host")
    wait_for(*host, "LAN_OPEN")
    dig = launch("dig")
    guests = [launch(f"guest-{i}") for i in range(count - 2)]
    wait_for(*host, "LAN_LATE_READY", 60)
    late = launch("late")
    wait_for(*host, "LAN_REMATCH", 60)
    rejoin = launch("rejoin")
    terrain = set()
    takeover = set()
    markers = {host[1]: "LAN_COMPLETE", dig[1]: "LAN_LEFT", late[1]: "LAN_LATE_LEFT"}
    for log, proc in [host, dig, *guests, late, rejoin]:
        status = proc.wait(timeout=15)
        text = log.read_text()
        assert status == 0 and "ERROR:" not in text, text
        assert markers.get(proc, "LAN_CLOSED") in text, text
        if proc != rejoin[1]:
            terrain.add(re.search(r"TERRAIN (-?\d+)", text).group(1))
        if proc not in (dig[1], rejoin[1]):
            takeover.add(re.search(r"TAKEOVER (\d+) (-?\d+)", text).groups())
    assert len(terrain) == 1, terrain
    assert len(takeover) == 1 and next(iter(takeover))[1] not in terrain, takeover
    print(f"PASS LAN {count} players, wave, AI takeover, late join, shared terrain and tower, rematch, rejoin and host departure")

    host = launch("race-host", "join_race")
    wait_for(*host, "RACE_OPEN")
    cancelled = launch("cancel", "join_race")
    wait_for(*host, "CANCELLED")
    guests = [launch(f"racer-{i}", "join_race") for i in range(2)]
    wait_for(*host, "RACE_PASS", 55)
    for (log, proc), marker in [(host, "RACE_PASS"), (cancelled, "ABORTED"), *((peer, "JOINED") for peer in guests)]:
        status = proc.wait(timeout=10)
        text = log.read_text()
        assert status == 0 and marker in text and "ERROR:" not in text, text
    print("PASS cancelled join, concurrent duel joins, world changes while loading, wave transition")
