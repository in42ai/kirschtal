"""Loopback Nostr signalling and WebRTC. Run .tools/net/venv/bin/python tests/net/nostr.py [3..16] [--relay]."""

import argparse
import asyncio
import base64
from contextlib import ExitStack
import hashlib
import json
import os
import re
import secrets
import subprocess as sp
from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed
from run import COTURN, ROOT, WORK, relay_traffic, stop, wait_for


class Relay:
    """NIP-01 subset for kind 24883. Never store messages for later subscribers."""

    def __init__(self, release, forged):
        self.release = release
        self.forged = forged
        self.subs = {}
        self.host = None
        self.answered_early = False
        self.publications = set()
        self.frames = []

    async def __call__(self, ws):
        try:
            async for frame in ws:
                self.frames.append(frame.encode())
                op, key, *rest = json.loads(frame)
                if op == "REQ":
                    if self.host is None:
                        self.host = ws
                    assert 0 < len(key) <= 64 and rest
                    for query in rest:
                        assert query["kinds"] == [24883] and query["#p"]
                    self.subs[ws, key] = rest
                    await ws.send(json.dumps(["EVENT", {}, {}]))  # Ignore malformed subscription IDs.
                    await ws.send(json.dumps(["EOSE", key]))
                elif op == "CLOSE":
                    self.subs.pop((ws, key), None)
                elif op == "EVENT":
                    await self.publish(ws, key)
                else:
                    raise ValueError(f"Unexpected Nostr operation {op}")
        except ConnectionClosed:
            pass
        finally:
            for entry in list(self.subs):
                if entry[0] == ws:
                    del self.subs[entry]

    async def publish(self, sender, event):
        if sender == self.host and not self.release.is_set():
            self.answered_early = True
        tag, = event["tags"]
        assert tag[0] == "p" and re.fullmatch("[0-9a-f]{64}", tag[1])
        assert event["kind"] == 24883 and re.fullmatch("[0-9a-f]{64}", event["pubkey"])
        assert re.fullmatch("[0-9a-f]{128}", event["sig"])
        # Also inspect the decoded body so plain JSON in base64 fails the privacy check.
        assert event["content"][0] in ("j", "e")
        self.frames.append(base64.b64decode(event["content"][1:], validate=True))
        values = [0, event["pubkey"], event["created_at"], event["kind"], event["tags"], event["content"]]
        encoded = json.dumps(values, separators=(",", ":"), ensure_ascii=False).encode()
        assert hashlib.sha256(encoded).hexdigest() == event["id"], "Wrong NIP-01 event ID"
        self.publications.add(event["id"])
        await sender.send(json.dumps(["OK", event["id"], True, ""]))
        for (peer, key), queries in list(self.subs.items()):
            if not any(tag[1] in q["#p"] and q.get("since", 0) <= event["created_at"] <= q.get("until", float("inf"))
                       for q in queries):
                continue
            if peer == self.host and sender != self.host and not self.release.is_set():
                # The authentic event with the same ID must still work after signature rejection.
                await peer.send(json.dumps(["EVENT", key, dict(event, sig="0" * 128)]))
                self.forged.set()
                await self.release.wait()
            message = json.dumps(["EVENT", key, event])
            await peer.send(message)
            await peer.send(message)


def local_turn(stack, env):
    secret = secrets.token_hex(32)
    container = sp.check_output([
        "docker", "run", "-d", "--rm", "-p", "127.0.0.1:13484:3478/udp",
        "--entrypoint", "turnserver", COTURN, "-n", "--no-tcp", "--no-tls", "--no-tcp-relay",
        "--use-auth-secret", "--realm=kirschtal.test", "--static-auth-secret=" + secret,
        "--fingerprint", "--unauthorized-ratelimit-rps=80",
        "--pidfile=/tmp/coturn.pid", "--log-file=stdout",
    ], text=True).strip()
    stack.callback(sp.run, ["docker", "stop", "-t", "1", container], stdout=sp.DEVNULL, check=True)
    env["TEST_NOSTR_TURN_SECRET"] = secret
    return container, secret


async def probe(args, relays, urls):
    work = WORK / "nostr"
    work.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.pop("TEST_NOSTR_TURN_SECRET", None)
    forbidden = [b"candidate:", b"a=ice-", b"a=fingerprint:", b"m=application", b"127.0.0.1", b'"sdp"', b'"type"']
    with ExitStack() as stack:
        if args.relay:
            container, secret = local_turn(stack, env)
            forbidden.append(secret.encode())
            before = relay_traffic(container)

        def launch(role, invitation):
            log = work / f"{role}.log"
            with log.open("w") as out:
                proc = sp.Popen([
                    ROOT / "scripts/godot", "--headless", "--script", "../tests/net/nostr.gd",
                    "--log-file", work / f"{role}-engine.log", "--", str(args.count), invitation, role, *urls,
                ], cwd=ROOT, env=env, stdout=out, stderr=sp.STDOUT)
            stack.callback(stop, proc)
            return log, proc

        host = launch("host", "host")
        room = await asyncio.to_thread(wait_for, *host, r"ROOM [A-Za-z0-9_-]{43}(?=\s|$)")
        code = room.split()[1]
        forbidden.extend([code.encode(), base64.urlsafe_b64decode(code + "=")[:16]])
        async with asyncio.timeout(5):
            while not all(relay.subs for relay in relays):
                await asyncio.sleep(.01)
        guests = [launch("guest-1", code)]
        await asyncio.wait_for(relays[0].forged.wait(), 10)
        await asyncio.sleep(.4)
        # Until this point only the forged join has reached the host on either relay.
        assert not any(r.answered_early for r in relays), "Host answered forged join"
        relays[0].release.set()
        guests.extend(launch(f"guest-{i}", code) for i in range(2, args.count - 1))
        await asyncio.to_thread(wait_for, *host, "NOSTR_LATE_READY")
        guests.append(launch("late", code))
        terrain = set()
        for log, proc in [host, *guests]:
            status = await asyncio.to_thread(proc.wait, 70)
            text = log.read_text()
            assert status == 0 and "ERROR:" not in text, text
            assert ("NOSTR_COMPLETE" if proc == host[1] else "NOSTR_CLOSED") in text, text
            assert all(f"WAVE {i} {args.count}" in text for i in (0, 1)), text
            terrain.add(re.search(r"TERRAIN (-?\d+)", text).group(1))
            if args.relay:
                assert "TURN_CANDIDATE" in text, text
        assert len(terrain) == 1, terrain
        assert relays[0].publications & relays[1].publications, "No shared events on the two relays"
        for relay in relays:
            assert not any(token in frame for token in forbidden for frame in relay.frames), "Plaintext signalling leak"
        if args.relay:
            traffic = [n - previous for n, previous in zip(relay_traffic(container), before)]
            assert min(traffic) > 0, "No traffic at coturn"
            print("TURN bytes received/sent", *traffic)
        print(f"PASS Nostr {args.count} players, encrypted signalling, forged and duplicated events, late join, shared terrain, two waves across rematch, host departure")


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("count", type=int, nargs="?", choices=range(3, 17), default=3)
    parser.add_argument("--relay", action="store_true")
    args = parser.parse_args()
    # Godot may log a type error and still exit successfully with an empty Dictionary.
    result = sp.run([ROOT / "scripts/godot", "--headless", "--script", "../tests/net/nostr_envelope.gd"],
                    cwd=ROOT, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, timeout=15)
    assert result.returncode == 0 and "ERROR:" not in result.stdout and "NOSTR_ENVELOPE failures 0" in result.stdout, result.stdout
    release, forged = asyncio.Event(), asyncio.Event()
    relays = [Relay(release, forged), Relay(release, forged)]
    async with serve(relays[0], "127.0.0.1", 0, compression=None) as a, serve(relays[1], "127.0.0.1", 0, compression=None) as b:
        urls = [f"ws://127.0.0.1:{s.sockets[0].getsockname()[1]}" for s in (a, b)]
        try:
            await probe(args, relays, urls)
        finally:
            release.set()


if __name__ == "__main__":
    asyncio.run(main())
