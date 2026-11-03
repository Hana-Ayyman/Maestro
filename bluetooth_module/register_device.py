"""Register a phone to a Maestro user in users.json.

Scans once, lists the devices it sees (on screen only, nothing is saved
unless you pick one), and saves the device you choose against a user:
  - a BLE device advertising MAESTRO-U<n> is saved as that user's ble_name
  - any other device is saved by address and name (for --scanner classic,
    pair the phone with this computer first)

Run:  python register_device.py                  (BLE scan)
      python register_device.py --scanner classic
"""
import argparse
import asyncio
import sys
from pathlib import Path

from presence import Registry
from scanners import ScannerUnavailable, make_scanner

HERE = Path(__file__).parent


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scanner", choices=["ble", "classic", "mock"], default="ble")
    p.add_argument("--users", default=str(HERE / "users.json"))
    p.add_argument("--scan-seconds", type=float, default=10.0)
    args = p.parse_args()

    registry = Registry.load(args.users)
    try:
        scanner = make_scanner(args.scanner, registry, args.scan_seconds)
        print(f"Scanning for {args.scan_seconds:g} s...")
        devices = asyncio.run(scanner.scan())
    except ScannerUnavailable as e:
        print(f"Cannot scan: {e}", file=sys.stderr)
        sys.exit(2)

    devices.sort(key=lambda d: -(d.rssi if d.rssi is not None else -999))
    if not devices:
        print("No devices found. Is the phone's Bluetooth on (and the advertiser running for BLE)?")
        return
    for i, d in enumerate(devices, 1):
        owner = registry.match(d)
        rssi = f"{d.rssi} dBm" if d.rssi is not None else ""
        print(f"{i:>3}. {d.name or '(no name)':<28} {d.address:<20} {rssi:>8}  {('-> ' + owner.user_id) if owner else ''}")

    choice = input("\nNumber of the device to register (Enter to quit): ").strip()
    if not choice:
        return
    device = devices[int(choice) - 1]
    ids = ", ".join(u.user_id for u in registry.users)
    user = registry.get(input(f"User id ({ids}): ").strip().upper())
    if user is None:
        print("Unknown user id; nothing saved.")
        return
    if device.name and device.name.upper().startswith("MAESTRO-"):
        user.ble_name = device.name
    else:
        user.device_address, user.device_name = device.address, device.name
    registry.save(args.users)
    print(f"Saved {device.name or device.address} as {user.user_id} ({user.name}) in {args.users}.")


if __name__ == "__main__":
    main()
