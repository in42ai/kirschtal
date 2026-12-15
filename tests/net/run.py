"""Launch Godot peers on a fresh loopback Nostr relay and direct WebRTC links."""

import argparse
import asyncio
from contextlib import ExitStack
from pathlib import Path
import re
import subprocess as sp
import time

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / ".tools/net"


def wait_for(log, process, pattern, seconds=30):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        found = re.search(pattern, log.read_text())
        if found:
            return found.group(0)
        if process.poll() is not None:
            break
        time.sleep(0.05)
    raise RuntimeError(f"Missing {pattern} in {log}\n{log.read_text()[-2000:]}")


def stop(process):
    if process.poll() is None:
        process.terminate()
    process.wait(timeout=10)


def run_peers(script, guests, check):
    # lan.py imports the process helpers without needing the websocket package.
    from websockets.asyncio.server import serve
    from nostr import Relay

    work = WORK / Path(script).stem
    work.mkdir(parents=True, exist_ok=True)

    def launch_group(url):
        with ExitStack() as stack:
            def launch(name, identity):
                log = work / f"{name}.log"
                with log.open("w") as out:
                    proc = sp.Popen([
                        ROOT / "scripts/godot", "--headless", "--script", f"../tests/{script}.gd",
                        "--log-file", work / f"{name}-engine.log",
                        "--", url, identity, name, str(guests),
                    ], cwd=ROOT, stdout=out, stderr=sp.STDOUT)
                stack.callback(stop, proc)
                return log, proc

            host = launch("host", "host")
            pubkey = wait_for(*host, r"ADVERTISED [0-9a-f]{64}").split()[1]

            def join(name):
                return launch(name, pubkey)

            check(host, [join(f"guest-{i}") for i in range(guests)], join)

    async def run():
        async with serve(Relay(), "127.0.0.1", 0, compression=None) as relay:
            port = relay.sockets[0].getsockname()[1]
            await asyncio.to_thread(launch_group, f"ws://127.0.0.1:{port}")

    asyncio.run(run())


def check_echo(host, guests, join):
    def check_rejected(reason):
        log, proc = join(f"rejection-{reason}")
        status = proc.wait(timeout=8)
        text = log.read_text()
        assert status == 1 and reason in text and "ERROR:" not in text, text

    size = len(guests) * 32768
    wait_for(*host, f"COMPLETE {len(guests)} {size}")
    if len(guests) == 15:
        check_rejected("belegt")
    wait_for(*host, "LOCKED")
    check_rejected("gesperrt")
    for log, proc in [host, *guests]:
        status = proc.wait(timeout=12)
        text = log.read_text()
        assert status == 0 and "ERROR:" not in text, text
        if proc != host[1]:
            assert "RECEIVED 32768" in text and "HOST LEFT" in text, text
    print(f"PASS {1 + len(guests)} processes, {size} echoed bytes, join refusal and host departure")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--guests", type=int, default=1, choices=range(1, 16))
    run_peers("net/probe", parser.parse_args().guests, check_echo)
