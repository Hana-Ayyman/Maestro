"""Maestro Bluetooth module: nearby phones -> user IDs -> socket.

Scans for Bluetooth devices, matches them against users.json, and sends
  user_discovered {user_id, device_address, name, device_name, rssi}
  user_lost       {user_id, device_address}
to the Maestro server (TCP, one JSON object per line, message-format.json).
Only registered devices are ever reported; everything else is ignored.

Scanners:
  ble     (default) phones advertise MAESTRO-U<n> from an app such as nRF Connect
  classic phones paired with this computer once; needs PyBluez
  mock    scripted phones, no Bluetooth hardware needed

Run:  python bluetooth_module.py                      (connects to 127.0.0.1:65434)
      python bluetooth_module.py --scanner mock       (no hardware)
      python bluetooth_module.py --no-socket          (scan and print only)
"""
import argparse
import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "shared"))   # shared/socket_client.py
from presence import LOST_AFTER, RSSI_MIN, PresenceTracker, Registry
from scanners import ScannerUnavailable, make_scanner
from socket_client import MaestroClient

HERE = Path(__file__).parent


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scanner", choices=["ble", "classic", "mock"], default="ble")
    p.add_argument("--users", default=str(HERE / "users.json"), help="registry of users and their phones")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=65434)
    p.add_argument("--no-socket", action="store_true", help="run without connecting to the server")
    p.add_argument("--rssi-min", type=int, default=RSSI_MIN, help="weakest signal (dBm) that counts as nearby")
    p.add_argument("--lost-after", type=float, default=LOST_AFTER, help="seconds unseen before a user is lost")
    p.add_argument("--scan-seconds", type=float, default=None, help="length of one scan")
    p.add_argument("--verbose", action="store_true", help="print a line after every scan")
    return p.parse_args()


def log(text):
    print(f"{time.strftime('%H:%M:%S')}  {text}", flush=True)


def describe(kind, data):
    if kind == "user_discovered":
        rssi = f" rssi={data['rssi']}" if "rssi" in data else ""
        return f"user_discovered {data['user_id']} {data['name']} ({data.get('device_name', data['device_address'])}){rssi}"
    return f"user_lost       {data['user_id']}"


async def run(args):
    registry = Registry.load(args.users)
    scanner = make_scanner(args.scanner, registry, args.scan_seconds)
    tracker = PresenceTracker(registry, args.rssi_min, args.lost_after)
    client = None if args.no_socket else MaestroClient(args.host, args.port, module="bluetooth").start()
    log(f"scanner={scanner.name}  users={len(registry.users)}  nearby at >= {args.rssi_min} dBm  "
        f"lost after {args.lost_after:g} s  " + ("no socket" if client is None else f"server {args.host}:{args.port}"))

    was_connected = False
    while True:
        devices = await scanner.scan()
        events = tracker.update(devices, time.monotonic())
        connected = client is not None and client.connected
        if connected and not was_connected:
            # The server just came up (or back): tell it who is already here.
            # Messages sent while it was down were dropped by the client.
            log("connected to server")
            for data in tracker.present():
                client.send("user_discovered", data)
            events = [e for e in events if e.kind == "lost"]
        elif was_connected and not connected:
            log("server connection lost; retrying every 2 s")
        was_connected = connected

        for event in events:
            kind = "user_discovered" if event.kind == "discovered" else "user_lost"
            log(describe(kind, event.data))
            if client is not None:
                client.send(kind, event.data)
        if args.verbose:
            nearby = ", ".join(d["user_id"] for d in tracker.present()) or "nobody"
            log(f"scan: {len(devices)} devices, nearby: {nearby}")


def main():
    args = parse_args()
    try:
        asyncio.run(run(args))
    except ScannerUnavailable as e:
        print(f"\nCannot scan: {e}", file=sys.stderr)
        sys.exit(2)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
