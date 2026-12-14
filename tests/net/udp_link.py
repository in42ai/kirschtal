"""A single isolated client-to-TURN link. Each game packet traverses two links."""

import asyncio
import math
import random
import socket
import sys


async def run():
    loop = asyncio.get_running_loop()
    rng = random.Random(int(sys.argv[1]))
    upstream = (socket.gethostbyname("turn.test"), 3478)
    clients = {}
    count = 0
    local = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    local.bind(("0.0.0.0", 3478))

    def forward(send, data, *address):
        nonlocal count
        count += 1
        if count % 1000 == 0:
            print("DATAGRAMS", count)
        if rng.random() < 1 - math.sqrt(0.98):
            print("DROP")
        else:
            loop.call_later(0.025, send, data, *address)

    def receive():
        data, address = local.recvfrom(65535)
        if address not in clients:
            upstream_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            upstream_socket.connect(upstream)
            clients[address] = upstream_socket
            loop.add_reader(upstream_socket, lambda: forward(local.sendto, upstream_socket.recv(65535), address))
        forward(clients[address].send, data)

    loop.add_reader(local, receive)
    print("READY")
    await asyncio.Future()


asyncio.run(run())
