"""Run dedicated Godot probes, room service, and an optional local coturn container."""

import argparse
import os
from pathlib import Path
import re
import secrets
import subprocess as sp
import sys
import time
from contextlib import ExitStack

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / ".tools/net"
COTURN = "coturn/coturn:4"
PYTHON_IMAGE = "python:3-slim"
URL = "ws://127.0.0.1:18765"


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


def relay_traffic(container):
    counters = sp.check_output([
        "docker", "exec", container, "cat",
        "/sys/class/net/eth0/statistics/rx_bytes", "/sys/class/net/eth0/statistics/tx_bytes",
    ], text=True)
    return tuple(map(int, counters.split()))


def start_server(stack, relay: bool, port: int = 18765, work: Path = WORK, *, wan=False):
    env = dict(os.environ, PORT=str(port), HOME=str(work / "home"))
    container = None
    for name in ("TURN_ADDRESS", "TURN_SECRET", "RELAY_ONLY", "TLS_CERT", "TLS_KEY"):
        env.pop(name, None)
    server_env = env.copy()
    if relay:
        turn_port = 13478 + port - 18765
        secret = secrets.token_hex(32)
        publish = ["-p", f"127.0.0.1:{turn_port}:3478/udp"]
        if wan:
            network = "kirschtal-" + secrets.token_hex(5)
            sp.run(["docker", "network", "create", network], check=True, stdout=sp.DEVNULL)
            stack.callback(sp.run, ["docker", "network", "rm", network], stdout=sp.DEVNULL)
            routing = ["--network", network, "--network-alias", "turn.test"]
        else:
            routing = publish
        container = sp.check_output([
            "docker", "run", "-d", "--rm", "--entrypoint", "turnserver", *routing, COTURN,
            "-n", "--no-tcp", "--no-tls", "--no-tcp-relay",
            "--unauthorized-ratelimit-rps=80", "--pidfile=/tmp/coturn.pid",
            "--fingerprint", "--realm=kirschtal.test", "--use-auth-secret",
            f"--static-auth-secret={secret}", "--log-file=stdout", "--verbose",
        ], text=True).strip()
        stack.callback(sp.run, ["docker", "stop", "-t", "1", container], stdout=sp.DEVNULL)

        def collect_logs():
            (work / "coturn.log").write_bytes(sp.check_output(["docker", "logs", container]))

        stack.callback(collect_logs)
        if wan:
            proxy = sp.check_output([
                "docker", "run", "-d", "--rm", "--network", network, *publish,
                "--cap-drop=ALL", "--user", "65534", "-v", f"{ROOT}/tests/net/udp_link.py:/link.py:ro",
                PYTHON_IMAGE, "python", "-u", "/link.py", "317",
            ], text=True).strip()
            stack.callback(sp.run, ["docker", "stop", "-t", "1", proxy], stdout=sp.DEVNULL)
            stack.callback(lambda: (work / "link.log").write_bytes(sp.check_output(["docker", "logs", proxy])))
        server_env.update(TURN_ADDRESS=f"127.0.0.1:{turn_port}", TURN_SECRET=secret, RELAY_ONLY="1")

    def start(name, cmd, environment=env):
        log = work / f"{name}.log"
        with log.open("w") as out:
            process = sp.Popen(cmd, cwd=ROOT, env=environment, stdout=out, stderr=sp.STDOUT)
        stack.callback(stop, process)
        return log, process

    server = start("signal", [sys.executable, "server/rooms.py"], server_env)
    wait_for(*server, "ready", 5)
    return start, container


def run(args, stack):
    start, container = start_server(stack, args.relay)
    if args.export:
        engine = [WORK / "KirschtalNet.app/Contents/MacOS/KirschtalNet"]
    else:
        engine = [ROOT / ".tools/Godot.app/Contents/MacOS/Godot", "--path", WORK / "project"]
    engine += ["--headless", "--", URL]

    def check_rejected(code, reason):
        log, proc = start("rejection", [*engine, code])
        status = proc.wait(timeout=5)
        text = log.read_text()
        assert status == 1 and reason in text, text
        print("Rejected:", text.split("FAILED ")[-1].strip())

    check_rejected("BAD000", "nicht gefunden")
    if container:
        before = relay_traffic(container)
    host = start("host", [*engine, "host", str(args.guests)])
    code = wait_for(*host, r"ROOM [A-Z2-9]{6}").split()[1]
    clients = [start(f"guest-{i}", [*engine, code]) for i in range(args.guests)]
    result = wait_for(*host, r"COMPLETE \d+ \d+")
    print("Echoed application bytes:", result.split()[-1])
    if args.guests == 15:
        check_rejected(code, "voll")
    time.sleep(2.4)
    check_rejected(code, "gesperrt")
    for log, proc in [host, *clients]:
        status = proc.wait(timeout=8)
        text = log.read_text()
        assert status == 0 and "ERROR:" not in text, text
        if proc != host[1]:
            assert "RECEIVED 32768" in text and "HOST LEFT" in text, text
    if args.relay:
        rx, tx = [n - previous for n, previous in zip(relay_traffic(container), before)]
        print(f"TURN container traffic (incl. protocol) rx={rx} B tx={tx} B")
        assert min(rx, tx) >= 2 * args.guests * 32768, "Missing coturn traffic"
    print(f"PASS {1 + args.guests} processes, {'TURN' if args.relay else 'direct'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--relay", action="store_true")
    parser.add_argument("--export", action="store_true")
    parser.add_argument("--guests", type=int, default=1, choices=range(1, 16))
    with ExitStack() as stack:
        run(parser.parse_args(), stack)
