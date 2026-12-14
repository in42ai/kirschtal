"""Ephemeral room codes and WebRTC signalling. Only the player's host runs game logic."""

import asyncio
import base64
import hmac
import json
import os
import secrets
import ssl
import time

from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed


ROOMS = {}
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
TURN = os.getenv("TURN_ADDRESS")
SECRET = os.getenv("TURN_SECRET")
RELAY_ONLY = os.getenv("RELAY_ONLY") == "1"


def ice_servers():
    if not TURN:
        return []
    user = f"{int(time.time()) + 3600}:{secrets.token_hex(8)}"
    password = base64.b64encode(hmac.digest(SECRET.encode(), user.encode(), "sha1")).decode()
    return [{"urls": [f"stun:{TURN}"]},
            {"urls": [f"turn:{TURN}"], "username": user, "credential": password}]


async def send(ws, kind, **fields):
    try:
        await ws.send(json.dumps(dict(type=kind, **fields)))
    except ConnectionClosed:
        pass  # The receiving socket's handler owns its cleanup.


class Room:
    def __init__(self, host):
        self.host = host
        self.guests = {}
        self.locked = False
        self.next_id = 2

    async def route(self, sender, msg):
        kind = msg["type"]
        if sender == 1:
            if kind in ("lock", "unlock"):
                self.locked = kind == "lock"
                return
            target = self.guests.get(msg["id"])
            if target is None:
                return  # Guest left while an ICE candidate was in flight.
            if kind == "reject":
                await target.close(4000, "Verbindung vom Host abgelehnt.")
                return
        else:
            target = self.host  # Guests can only address the host.
        if kind == ("offer" if sender == 1 else "answer") and isinstance(msg["sdp"], str):
            await send(target, kind, id=sender, sdp=msg["sdp"])
        elif (kind == "ice" and isinstance(msg["candidate"], str)
              and isinstance(msg["mid"], str) and isinstance(msg["index"], int)):
            if not RELAY_ONLY or " typ relay " in msg["candidate"] + " ":
                await send(target, "ice", id=sender, candidate=msg["candidate"],
                           mid=msg["mid"], index=msg["index"])
        else:
            raise ValueError("Invalid signal")


async def connect(ws):
    first = json.loads(await asyncio.wait_for(ws.recv(), 10))
    if first["type"] == "host":
        while True:
            code = "".join(secrets.choice(ALPHABET) for _ in range(6))
            if code not in ROOMS:
                break
        room = ROOMS[code] = Room(ws)
        peer_id = 1
    elif first["type"] == "join":
        code = first["code"]
        room = ROOMS.get(code)
        if room is None:
            return await ws.close(4000, "Raumcode nicht gefunden.")
        if room.locked:
            return await ws.close(4000, "Der Raum ist gesperrt.")
        if len(room.guests) >= 15:
            return await ws.close(4000, "Der Raum ist voll.")
        peer_id = room.next_id
        room.next_id += 1
        room.guests[peer_id] = ws
    else:
        raise ValueError("Expected host or join")

    try:
        await send(ws, "open", id=peer_id, code=code, ice=ice_servers())
        if peer_id != 1:
            await send(room.host, "add", id=peer_id, ice=ice_servers())
        async for message in ws:
            await room.route(peer_id, json.loads(message))
    finally:
        if peer_id == 1:
            del ROOMS[code]
            guests = list(room.guests.values())
            await asyncio.gather(*(g.close(4000, "Der Host hat die Partie verlassen.")
                                   for g in guests))
        else:
            del room.guests[peer_id]
            await send(room.host, "left", id=peer_id)


async def handle(ws):
    try:
        await connect(ws)
    except ConnectionClosed:
        pass
    except (ValueError, KeyError, TypeError, TimeoutError):
        await ws.close(1008, "Invalid signalling request")


async def main():
    if bool(TURN) != bool(SECRET) or (RELAY_ONLY and not TURN):
        raise SystemExit("Set TURN_ADDRESS and TURN_SECRET together for TURN.")
    port = int(os.getenv("PORT", "8765"))
    tls = None
    address = "127.0.0.1"
    if "TLS_CERT" in os.environ or "TLS_KEY" in os.environ:
        if not TURN:
            raise SystemExit("Public rooms require TURN_ADDRESS and TURN_SECRET.")
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.load_cert_chain(os.environ["TLS_CERT"], os.environ["TLS_KEY"])
        address = "0.0.0.0"
    async with serve(handle, address, port, ssl=tls, max_size=16384, compression=None,
                     origins=[None], close_timeout=2) as server:
        print(f"{'wss' if tls else 'ws'}://{address}:{port} ready", flush=True)
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
