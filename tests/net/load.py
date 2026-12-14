"""A 16-player, 150-enemy load test with delay and loss applied only in the UDP container."""

from contextlib import ExitStack
import re
import time
from run import ROOT, WORK, relay_traffic, start_server, wait_for

work = WORK / "load"
(work / "home").mkdir(parents=True, exist_ok=True)
with ExitStack() as stack:
    start, container = start_server(stack, True, 18771, work, wan=True)

    def launch(name, code):
        return start(name, [
            ROOT / ".tools/Godot.app/Contents/MacOS/Godot", "--headless", "--path", "game",
            "--script", "../tests/net/load.gd", "--log-file", work / f"{name}-engine.log",
            "--", "ws://127.0.0.1:18771", code,
        ])

    host = launch("host", "host")
    code = wait_for(*host, r"ROOM [A-Z2-9]{6}").split()[1]
    clients = [launch(f"guest-{i}", code) for i in range(15)]
    wait_for(*host, "LOAD start", 35)
    before = relay_traffic(container)
    begin = time.monotonic()
    wait_for(*host, "LOAD stop", 60)
    duration = time.monotonic() - begin
    rx, tx = [n - previous for n, previous in zip(relay_traffic(container), before)]
    print(f"TURN traffic during load rx={rx} B tx={tx} B over {duration:.2f} s")
    assert min(rx, tx) > 0
    updates = []
    for log, proc in [host, *clients]:
        status = proc.wait(timeout=10)
        text = log.read_text()
        assert status == 0 and "ERROR:" not in text, text
        if proc == host[1]:
            print(text)
            assert "COMPLETE 16 players 150 enemies" in text, text
        else:
            assert "MATCH " in text, text
            updates.append(int(re.search(r"updates=(\d+)", text).group(1)))
    assert sum("FAULT injected" in log.read_text() for log, _ in clients) == 1

stats = (work / "link.log").read_text()
drops = stats.count("DROP")
forwarded = int(re.findall(r"DATAGRAMS (\d+)", stats)[-1])
assert drops > 0
print(f"Proxy dropped {drops} datagrams among {forwarded}–{forwarded+999} link traversals")
print(f"PASS all guests converged, {min(updates)}–{max(updates)} distinct movement updates each")
