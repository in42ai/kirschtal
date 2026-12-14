"""A full 8v8 lobby, a real disconnect, AI replacement, mid-wave takeover and rematch."""

from contextlib import ExitStack
import re
import sys
from run import ROOT, WORK, relay_traffic, start_server, wait_for

relay = "--relay" in sys.argv
work = WORK / ("match-relay" if relay else "match-direct")
port = 18769 if relay else 18770
(work / "home").mkdir(parents=True, exist_ok=True)
with ExitStack() as stack:
    start, container = start_server(stack, relay, port, work)

    def launch(name, code):
        return start(name, [
            ROOT / ".tools/Godot.app/Contents/MacOS/Godot", "--headless", "--path", "game",
            "--script", "../tests/net/match.gd", "--log-file", work / f"{name}-engine.log",
            "--", f"ws://127.0.0.1:{port}", code, name,
        ])

    if container:
        before = relay_traffic(container)
    host = launch("host", "host")
    code = wait_for(*host, r"ROOM [A-Z2-9]{6}").split()[1]
    clients = [launch(f"guest-{i}", code) for i in range(15)]
    wait_for(*host, "BOT 16", 60)
    late = launch("late", code)
    logs = []
    for log, proc in [host, *clients, late]:
        status = proc.wait(timeout=240)
        text = log.read_text()
        assert status == 0 and "ERROR:" not in text, text
        assert "KIRSCHTAL_START" in text, text
        if "LEFT 16" not in text:
            assert "WAVE " in text and "KIRSCHTAL_END" in text and "REPLAY " in text, text
        logs.append(text)
    assert sum("LEFT 16" in text for text in logs) == 1
    slot = re.search(r"BOT 16 (.+)", logs[0]).group(1)
    assert f"RESUMED 17 {slot}" in logs[-1]
    for text in logs[:-1]:
        if "BOT 16" in text:
            assert f"BOT 16 {slot}" in text and f"RESUMED 17 {slot}" in text, text
    assert "COMPLETE match" in logs[0]
    print(logs[0])
    if container:
        rx, tx = [n - previous for n, previous in zip(relay_traffic(container), before)]
        print(f"TURN traffic (incl. protocol) rx={rx} B tx={tx} B")
        assert min(rx, tx) > 0
    print("PASS 8v8, disconnect, AI replacement, mid-wave takeover, end and rematch lobby")
