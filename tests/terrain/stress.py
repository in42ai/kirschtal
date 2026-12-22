"""Exercise terrain edits and repair across direct WebRTC connections."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "net"))
from run import run_peers, wait_for


def check_terrain(host, guests, join):
    wait_for(*host, r"COMPLETE 384 edits, 1 repaired section, 196 matched hashes", 95)
    print(host[0].read_text())
    for log, proc in [host, *guests]:
        status = proc.wait(timeout=10)
        text = log.read_text()
        assert status == 0 and "ERROR:" not in text, text
        if proc != host[1]:
            assert "MATCH 384" in text, text


run_peers("terrain/stress", 15, check_terrain)
