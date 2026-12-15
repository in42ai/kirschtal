"""Run the Linux export on two isolated LAN peers with distinct addresses."""

from contextlib import ExitStack
import os
from pathlib import Path
import secrets
import shutil
import subprocess as sp
import tempfile
import time
from run import ROOT, WORK


def docker(*args, timeout=15):
    stderr = sp.STDOUT if args[0] == "logs" else None
    return sp.check_output(["docker", *args], text=True, timeout=timeout, stderr=stderr).strip()


with ExitStack() as stack:
    # Keep the exported game intact. Only this test copy loads the controller.
    directory = stack.enter_context(tempfile.TemporaryDirectory(dir=WORK))
    app = Path(directory) / "app"
    shutil.copytree(ROOT / "build/linux-x86_64", app)
    shutil.copyfile(Path(__file__).with_suffix(".gd"), app / "probe.gd")
    (app / "override.cfg").write_text('[autoload]\nLanTest="*/app/probe.gd"\n')

    network = "kirschtal-lan-" + secrets.token_hex(5)
    docker("network", "create", "--internal", network)
    stack.callback(docker, "network", "rm", network)
    password = os.environ["KIRSCHTAL_TEST_PASSWORD"] = secrets.token_urlsafe(18)

    def launch(role, *args):
        peer = docker(
            "run", "-d", "--pull=never", "--platform", "linux/amd64", "--network", network,
            "--user", "1000:1000", "--cap-drop=ALL", "-w", "/app", "-v", f"{app}:/app:ro",
            "-e", "HOME=/tmp", "-e", "KIRSCHTAL_TEST_PASSWORD", "debian:13-slim",
            "/app/Kirschtal.x86_64", "--headless", "--", role, "ws://127.0.0.1:28768", *args,
        )
        stack.callback(docker, "rm", "-f", peer)
        return peer

    host = launch("host")
    for _ in range(50):
        if "LAN_ACCESS_OPEN" in docker("logs", host):
            break
        time.sleep(0.2)
    else:
        raise RuntimeError(docker("logs", host))

    address = docker("inspect", "-f", "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}", host)
    guest = launch("guest", address)
    for peer, marker in [(guest, "LAN_ACCESS_REJOINED"), (host, "LAN_ACCESS_COMPLETE")]:
        status = docker("wait", peer, timeout=75)
        log = docker("logs", peer)
        assert password not in log, "Password leaked into the console log"
        assert status == "0" and marker in log and "ERROR:" not in log, log
    print("PASS isolated Linux LAN, discovery in lobby and wave, password checks and direct IP")
