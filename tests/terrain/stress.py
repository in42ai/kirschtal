"""Run after server/setup.sh and native/build.sh using .tools/net/venv/bin/python."""

import argparse
from contextlib import ExitStack
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/net"))
from run import relay_traffic, start_server, wait_for

parser = argparse.ArgumentParser()
parser.add_argument("--relay", action="store_true")
args = parser.parse_args()
work = ROOT / ".tools" / ("terrain-relay" if args.relay else "terrain-direct")
(work / "home").mkdir(parents=True, exist_ok=True)

with ExitStack() as stack:
    start, container = start_server(stack, args.relay, 18766, work)
    engine = [
        ROOT / ".tools/Godot.app/Contents/MacOS/Godot", "--headless", "--path", "game",
        "--script", "../tests/terrain/stress.gd",
    ]
    def launch(name, room):
        return start(name, [*engine, "--log-file", work / f"game-{name}.log",
                            "--", "ws://127.0.0.1:18766", room])

    if container:
        before = relay_traffic(container)
    host = launch("host", "host")
    code = wait_for(*host, r"ROOM [A-Z2-9]{6}").split()[1]
    clients = [launch(f"guest-{i}", code) for i in range(15)]
    wait_for(*host, r"COMPLETE 384 edits, 1 repaired section, 64 matched hashes", 95)
    print(host[0].read_text())
    for log, proc in [host, *clients]:
        status = proc.wait(timeout=10)
        text = log.read_text()
        assert status == 0 and "ERROR:" not in text, text
        if proc != host[1]:
            assert "MATCH 384" in text, text
    if container:
        rx, tx = [n - previous for n, previous in zip(relay_traffic(container), before)]
        assert min(rx, tx) > 0, "No relay traffic"
        print(f"TURN container traffic (incl. protocol) rx={rx} B tx={tx} B")
