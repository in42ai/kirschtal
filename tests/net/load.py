"""A direct WebRTC load test with 16 players and 150 simultaneous enemies."""

import re
from run import run_peers, wait_for


def check_load(host, guests, join):
    wait_for(*host, "LOAD start", 35)
    wait_for(*host, "LOAD stop", 60)
    updates = []
    for log, proc in [host, *guests]:
        status = proc.wait(timeout=10)
        text = log.read_text()
        assert status == 0 and "ERROR:" not in text, text
        if proc == host[1]:
            print(text)
            assert "COMPLETE 16 players 150 enemies" in text, text
        else:
            assert "MATCH " in text, text
            updates.append(int(re.search(r"updates=(\d+)", text).group(1)))
    assert sum("FAULT injected" in log.read_text() for log, _ in guests) == 1
    print(f"PASS all guests converged, {min(updates)}–{max(updates)} distinct movement updates each")


run_peers("net/load", 15, check_load)
