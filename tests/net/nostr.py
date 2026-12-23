"""Loopback Nostr discovery, password checks and WebRTC. Run tests/net/nostr.py [3..16]."""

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
from run import ROOT, WORK, stop, wait_for

LISTING = 34883
SIGNAL = 24883
VERSION = "kirschtal-11"


def event_id(event):
    values = [0, event["pubkey"], event["created_at"], event["kind"], event["tags"], event["content"]]
    encoded = json.dumps(values, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(encoded).hexdigest()


class Relay:
    """The latest signed listing per session is replayed. Signalling is live only."""

    def __init__(self, release=None, forged=None):
        self.release = release
        self.forged = forged
        self.subs = {}
        self.listings = {}
        self.answered_early = False
        self.publications = set()
        self.frames = []
        self.replayed = 0

    async def __call__(self, ws):
        try:
            async for frame in ws:
                self.frames.append(frame.encode())
                op, key, *rest = json.loads(frame)
                if op == "REQ":
                    assert 0 < len(key) <= 64
                    query, = rest
                    self.subs[ws, key] = query
                    await ws.send(json.dumps(["EVENT", {}, {}]))  # Ignore malformed subscription IDs.
                    if query["kinds"] == [LISTING]:
                        assert query["#d"] == [VERSION] and 0 < query["limit"] <= 512
                        for event in list(self.listings.values())[:query["limit"]]:
                            if event["created_at"] >= query["since"]:
                                self.replayed += 1
                                await self.deliver(ws, key, event)
                    else:
                        assert query["kinds"] == [SIGNAL] and query["#p"] and query["limit"] == 0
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

    async def deliver(self, peer, key, event):
        if self.release is not None:
            if event["kind"] == LISTING and event["content"] != "{}":
                # A forged, apparently newer listing must not replace the real one.
                stamp = event["created_at"] + 1
                content = dict(json.loads(event["content"]), title="Forged")
                invalid = dict(event, created_at=stamp, content=json.dumps(content), sig="0" * 128,
                               tags=[["d", VERSION], ["expiration", str(stamp + 90)]])
                invalid["id"] = event_id(invalid)
                await peer.send(json.dumps(["EVENT", key, invalid]))
            elif event["kind"] == SIGNAL and not self.release.is_set():
                # Keep the valid event with the same ID until the host has seen the forgery.
                await peer.send(json.dumps(["EVENT", key, dict(event, sig="0" * 128)]))
                self.forged.set()
                await self.release.wait()
        message = json.dumps(["EVENT", key, event])
        await peer.send(message)
        if self.release is not None:
            await peer.send(message)

    async def publish(self, sender, event):
        pubkey = event["pubkey"]
        assert re.fullmatch("[0-9a-f]{64}", pubkey)
        assert re.fullmatch("[0-9a-f]{128}", event["sig"])
        assert event_id(event) == event["id"], "Wrong NIP-01 event ID"
        self.publications.add(event["id"])
        if event["kind"] == LISTING:
            assert event["tags"] == [["d", VERSION], ["expiration", str(event["created_at"] + 90)]]
            info = json.loads(event["content"])
            if info != {}:
                assert set(info) == {"id", "title", "version", "locked", "players", "wave", "duel", "building"}
                assert info["id"] == pubkey and info["version"] == VERSION
            previous = self.listings.get(pubkey)
            if not previous or (-event["created_at"], event["id"]) < (-previous["created_at"], previous["id"]):
                self.listings[pubkey] = event
        else:
            assert event["kind"] == SIGNAL
            tag, = event["tags"]
            assert tag[0] == "p" and re.fullmatch("[0-9a-f]{64}", tag[1])
            # Also check decoded payloads for accidentally unencrypted signalling.
            self.frames.append(base64.b64decode(event["content"], validate=True))
            if self.release is not None and not self.release.is_set() and pubkey in self.listings:
                self.answered_early = True
        await sender.send(json.dumps(["OK", event["id"], True, ""]))
        for (peer, key), query in list(self.subs.items()):
            if event["kind"] not in query["kinds"] or event["created_at"] < query.get("since", 0):
                continue
            if event["kind"] == SIGNAL and event["tags"][0][1] not in query["#p"]:
                continue
            try:
                await self.deliver(peer, key, event)
            except ConnectionClosed:
                self.subs.pop((peer, key), None)


async def probe(count, password, relays, urls):
    kind = "protected" if password else "open"
    work = WORK / "nostr" / kind
    work.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, KIRSCHTAL_TEST_PASSWORD=password)
    forbidden = [b"candidate:", b"a=ice-", b"a=fingerprint:", b"m=application", b"127.0.0.1", b'"sdp"', b'"type"']
    if password:
        forbidden.append(password.encode())
    with ExitStack() as stack:
        def launch(role):
            log = work / f"{role}.log"
            with log.open("w") as out:
                proc = sp.Popen([
                    ROOT / "scripts/godot", "--headless", "--script", "../tests/net/nostr.gd",
                    "--log-file", work / f"{role}-engine.log", "--", str(count), role, *urls,
                ], cwd=ROOT, env=env, stdout=out, stderr=sp.STDOUT)
            stack.callback(stop, proc)
            return log, proc

        host = launch("host")
        await asyncio.to_thread(wait_for, *host, "NOSTR_ADVERTISED")
        async with asyncio.timeout(8):
            while not all(relay.listings for relay in relays):
                await asyncio.sleep(.01)
        first = launch("wrong" if password else "guest-1")
        await asyncio.wait_for(relays[0].forged.wait(), 10)
        await asyncio.sleep(.4)
        assert not any(r.answered_early for r in relays), "Host answered forged join"
        relays[0].release.set()
        if password:
            log, proc = first
            status = await asyncio.to_thread(proc.wait, 15)
            text = log.read_text()
            assert status == 0 and "WRONG_PASSWORD_REJECTED" in text and "ERROR:" not in text, text
            first = launch("guest-1")
        guests = [first, *(launch(f"guest-{i}") for i in range(2, count - 1))]
        await asyncio.to_thread(wait_for, *host, "NOSTR_LATE_READY")
        guests.append(launch("late"))
        terrain = set()
        for log, proc in [host, *guests]:
            status = await asyncio.to_thread(proc.wait, 70)
            text = log.read_text()
            assert status == 0 and "ERROR:" not in text, text
            assert ("NOSTR_COMPLETE" if proc == host[1] else "NOSTR_CLOSED") in text, text
            if proc != host[1]:
                assert "NOSTR_FOUND" in text, text
            assert all(f"WAVE {i} {count}" in text for i in (0, 1)), text
            terrain.add(re.search(r"TERRAIN (-?\d+)", text).group(1))
        assert len(terrain) == 1, terrain
        assert relays[0].publications & relays[1].publications, "No shared events on the two relays"
        assert sum(r.replayed for r in relays) >= count - 1, "Missing stored game listings"
        async with asyncio.timeout(3):
            while not any(e["content"] == "{}" for r in relays for e in r.listings.values()):
                await asyncio.sleep(.02)
        for relay in relays:
            assert not any(token in frame for token in forbidden for frame in relay.frames), "Plaintext signalling leak"
        print(f"PASS Nostr {kind} game, {count} players, discovery, encrypted signalling, forged and duplicated events, late join, shared terrain, rematch and listing withdrawal")


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("count", type=int, nargs="?", choices=range(3, 17), default=3)
    args = parser.parse_args()
    # Godot may log a type error and still exit successfully with an empty Dictionary.
    result = sp.run([ROOT / "scripts/godot", "--headless", "--script", "../tests/net/nostr_envelope.gd"],
                    cwd=ROOT, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, timeout=15)
    assert result.returncode == 0 and "ERROR:" not in result.stdout and "NOSTR_ENVELOPE failures 0" in result.stdout, result.stdout
    for password in ("", secrets.token_urlsafe(16)):
        release, forged = asyncio.Event(), asyncio.Event()
        relays = [Relay(release, forged), Relay(release, forged)]
        async with serve(relays[0], "127.0.0.1", 0, compression=None) as a, serve(relays[1], "127.0.0.1", 0, compression=None) as b:
            urls = [f"ws://127.0.0.1:{s.sockets[0].getsockname()[1]}" for s in (a, b)]
            try:
                await probe(args.count, password, relays, urls)
            finally:
                release.set()


if __name__ == "__main__":
    asyncio.run(main())
