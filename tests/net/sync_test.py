"""Live two-team replication, client prediction and terrain resynchronisation."""

from run import run_peers


def check_sync(host, guests, join):
    for log, proc in [host, *guests]:
        status = proc.wait(timeout=35)
        text = log.read_text()
        assert status == 0 and "ERROR:" not in text, text
        assert ("COMPLETE sync" if proc == host[1] else "MATCH") in text, text
    print("PASS 4 players, 2 arenas, private notices, movement, budget, enemy, pit and section repair")


run_peers("net/sync_test", 3, check_sync)
