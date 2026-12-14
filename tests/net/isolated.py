"""Prove WSS and TURN across two disconnected Docker networks without publishing ports."""

from contextlib import ExitStack
import re
import secrets
import subprocess as sp
import sys
import time
from run import COTURN, PYTHON_IMAGE, ROOT, WORK


def docker(*args):
    # A first run prints image download progress to stderr. Keep the container ID clean.
    stderr = sp.STDOUT if args[0] == "logs" else None
    return sp.check_output(["docker", *args], text=True, stderr=stderr, timeout=40).strip()


def launch(*args):
    container = docker("run", "-d", *args)
    stack.callback(docker, "rm", "-f", container)
    return container


def wait_for(container, pattern):
    for _ in range(50):
        log = docker("logs", container)
        match = re.search(pattern, log)
        if match:
            return match.group(0)
        if docker("inspect", "-f", "{{.State.Running}}", container) != "true":
            break
        time.sleep(0.15)
    raise RuntimeError(log)


def traffic(container):
    counters = docker("exec", container, "cat", "/sys/class/net/eth0/statistics/rx_bytes",
                      "/sys/class/net/eth1/statistics/rx_bytes")
    return tuple(map(int, counters.split()))


with ExitStack() as stack:
    networks = ["kirschtal-" + secrets.token_hex(5) for _ in range(2)]
    for net in networks:
        docker("network", "create", "--internal", net)
        stack.callback(docker, "network", "rm", net)

    def both(alias):
        return [f"--network=name={net},alias={alias}" for net in networks]

    secret = secrets.token_hex(32)
    turn = launch(*both("turn.test"), "--entrypoint", "turnserver", COTURN,
                  "-n", "--no-tcp", "--no-tls", "--no-tcp-relay", "--realm=kirschtal.test",
                  "--use-auth-secret", f"--static-auth-secret={secret}", "--log-file=stdout")
    links = []
    if "--wan" in sys.argv:
        for i, net in enumerate(networks):
            link = launch("--network", net, "--network-alias", "delay.test",
                          "-v", f"{ROOT}/tests/net/udp_link.py:/link.py:ro",
                          "--user", "65534", "--cap-drop=ALL", PYTHON_IMAGE, "python", "-u", "/link.py", str(101+i))
            wait_for(link, "READY")
            links.append(link)
    endpoint = "delay.test" if links else "turn.test"
    signal = launch(*both("rooms.test"),
                    "-v", f"{ROOT}/server:/server:ro", "-v", f"{WORK}/linux-packages:/packages:ro",
                    "-v", f"{WORK}/tls/key.pem:/key.pem:ro", "-v", f"{WORK}/linux/rooms.crt:/rooms.crt:ro",
                    "-e", "PYTHONPATH=/packages", "-e", f"TURN_ADDRESS={endpoint}:3478",
                    "-e", f"TURN_SECRET={secret}", "-e", "TLS_CERT=/rooms.crt", "-e", "TLS_KEY=/key.pem",
                    PYTHON_IMAGE, "python", "/server/rooms.py")
    wait_for(signal, "wss://0.0.0.0:8765 ready")
    before = traffic(turn)
    probe = ["-v", f"{WORK}/linux:/probe:ro", "-w", "/probe", PYTHON_IMAGE, "./net.arm64",
             "--headless", "--", "wss://rooms.test:8765"]
    host = launch("--network", networks[0], *probe, "host", "1")
    code = wait_for(host, r"ROOM [A-Z2-9]{6}").split()[1]
    guest = launch("--network", networks[1], *probe, code)
    for process, result in [(guest, "RECEIVED 32768"), (host, "COMPLETE 1 32768")]:
        status = docker("wait", process)
        log = docker("logs", process)
        assert status == "0" and result in log and "ERROR:" not in log, log
    received = [n - previous for n, previous in zip(traffic(turn), before)]
    assert min(received) > 32768, received
    if links:
        dropped = sum(docker("logs", link).count("DROP") for link in links)
        first = int(re.search(r"ECHO_MS (\d+)", docker("logs", guest)).group(1))
        assert first >= 100 and dropped > 0, (first, dropped)
        print(f"100 ms simulated RTT, 2% expected one-way loss, first RPC echo {first} ms, dropped {dropped} datagrams")
    print(f"PASS WSS, two isolated networks, coturn received {received} B incl. protocol")
