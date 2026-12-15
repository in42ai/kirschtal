"""A full 8v8 lobby, a real disconnect, AI replacement, mid-wave takeover and rematch."""

import re
from run import run_peers, wait_for


def check_match(host, guests, join):
    wait_for(*host, "BOT 16", 60)
    late = join("late")
    logs = []
    for log, proc in [host, *guests, late]:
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
    print("PASS 8v8, disconnect, AI replacement, mid-wave takeover, end and rematch lobby")


run_peers("net/match", 15, check_match)
