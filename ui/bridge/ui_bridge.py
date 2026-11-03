"""Maestro UI bridge: browser (WebSocket) <-> team server (TCP).

A browser cannot open a raw TCP socket, so the web UI talks to this bridge instead.
The bridge joins the team server as module "ui" (sends hello first, like every module),
relays every line from the server to every connected browser, and every browser
message to the server, unchanged (one JSON object per line, message-format.json).
It reconnects to the server every 2 s, like the other modules, so start order
does not matter. Browser messages sent while the server is down are dropped, the
same as the other modules' clients.

It also tells browsers whether it reaches the server, with a local-only message
that never goes on the team socket:
  {"type": "bridge_status", "data": {"server": true, "host": "127.0.0.1", "port": 65434}}

Run:  python ui_bridge.py     (server 127.0.0.1:65434, browsers ws://127.0.0.1:8765)
"""
import argparse
import asyncio
import json
import time

from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

PROTOCOL_VERSION = 1
RETRY_EVERY = 2.0


def log(text):
    print(f"{time.strftime('%H:%M:%S')}  {text}", flush=True)


class Bridge:
    def __init__(self, host, port):
        self.host, self.port = host, port
        self.browsers = set()
        self.writer = None

    def status(self):
        return json.dumps({"type": "bridge_status",
                           "data": {"server": self.writer is not None, "host": self.host, "port": self.port}})

    async def to_browsers(self, text):
        for ws in list(self.browsers):
            try:
                await ws.send(text)
            except ConnectionClosed:
                self.browsers.discard(ws)

    async def to_server(self, message):
        if self.writer is None:
            return False
        try:
            self.writer.write((json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8"))
            await self.writer.drain()
            return True
        except (OSError, ConnectionError):
            return False

    async def server_loop(self):
        while True:
            try:
                reader, writer = await asyncio.open_connection(self.host, self.port)
            except OSError:
                await asyncio.sleep(RETRY_EVERY)
                continue
            self.writer = writer
            await self.to_server({"type": "hello", "source": "ui", "ts": time.time(),
                                  "data": {"module": "ui", "version": PROTOCOL_VERSION}})
            log(f"connected to server {self.host}:{self.port}")
            await self.to_browsers(self.status())
            try:
                while line := await reader.readline():
                    text = line.decode("utf-8").strip()
                    if not text:
                        continue
                    try:
                        json.loads(text)
                    except json.JSONDecodeError:
                        continue
                    await self.to_browsers(text)
            except (OSError, ConnectionError):
                pass
            self.writer = None
            writer.close()
            log("server connection lost; retrying every 2 s")
            await self.to_browsers(self.status())
            await asyncio.sleep(RETRY_EVERY)

    async def browser(self, ws):
        self.browsers.add(ws)
        log(f"browser connected ({len(self.browsers)} open)")
        try:
            await ws.send(self.status())
            async for text in ws:
                try:
                    message = json.loads(text)
                except (json.JSONDecodeError, TypeError):
                    continue
                if isinstance(message, dict) and message.get("type") not in (None, "bridge_status"):
                    await self.to_server(message)
        except ConnectionClosed:
            pass
        finally:
            self.browsers.discard(ws)
            log(f"browser disconnected ({len(self.browsers)} open)")


async def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--host", default="127.0.0.1", help="team server host")
    p.add_argument("--port", type=int, default=65434, help="team server port")
    p.add_argument("--ws-host", default="127.0.0.1", help="address browsers connect to")
    p.add_argument("--ws-port", type=int, default=8765)
    args = p.parse_args()
    bridge = Bridge(args.host, args.port)
    async with serve(bridge.browser, args.ws_host, args.ws_port):
        log(f"browsers: ws://{args.ws_host}:{args.ws_port}  ->  server: {args.host}:{args.port}")
        await bridge.server_loop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
