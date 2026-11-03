"""Bluetooth scanners. Each one has `async scan() -> list[Device]`.

  BleScanner     - BLE advertisements via bleak (default). Phones advertise
                   MAESTRO-U<n> from an advertiser app such as nRF Connect.
  ClassicScanner - classic Bluetooth via PyBluez: an inquiry scan plus a
                   name request to every registered (paired) address, which
                   finds a paired phone even when it is not discoverable.
                   No RSSI.
  MockScanner    - a scripted timeline, for testing without hardware.

A scanner that cannot run (no adapter, library missing) raises
ScannerUnavailable with a message saying what to do.
"""
from __future__ import annotations

import asyncio
import time

from presence import Device

BLE_SCAN_SECONDS = 4.0
CLASSIC_INQUIRY_SECONDS = 8
NAME_REQUEST_TIMEOUT = 3


class ScannerUnavailable(RuntimeError):
    pass


class BleScanner:
    name = "ble"

    def __init__(self, scan_seconds=BLE_SCAN_SECONDS):
        try:
            from bleak import BleakScanner
            from bleak.exc import BleakError
        except ImportError as e:
            raise ScannerUnavailable("bleak is not installed: pip install -r requirements.txt (repo root)") from e
        self._scanner_cls, self._error = BleakScanner, BleakError
        self.scan_seconds = scan_seconds

    async def scan(self):
        try:
            found = await self._scanner_cls.discover(timeout=self.scan_seconds, return_adv=True)
        except (self._error, OSError) as e:
            reason = e.args[0] if e.args else e
            raise ScannerUnavailable(
                f"BLE scan failed ({reason}). Is Bluetooth turned on, and does this computer have a "
                "Bluetooth adapter? Without one, use a USB Bluetooth dongle, or --scanner mock for testing.") from e
        return [Device(address, adv.local_name or device.name, adv.rssi)
                for address, (device, adv) in found.items()]


class ClassicScanner:
    name = "classic"

    def __init__(self, registered_addresses=()):
        try:
            import bluetooth  # PyBluez
        except ImportError as e:
            raise ScannerUnavailable(
                "PyBluez is not installed. It is only needed for --scanner classic; "
                "see README.md, or use the default BLE scanner.") from e
        self._bt = bluetooth
        self.registered_addresses = list(registered_addresses)

    def _scan_blocking(self):
        try:
            found = {addr.upper(): name for addr, name in
                     self._bt.discover_devices(duration=CLASSIC_INQUIRY_SECONDS, lookup_names=True, flush_cache=True)}
            for addr in self.registered_addresses:
                if addr.upper() not in found:
                    name = self._bt.lookup_name(addr, timeout=NAME_REQUEST_TIMEOUT)
                    if name:
                        found[addr.upper()] = name
        except (self._bt.BluetoothError, OSError) as e:
            raise ScannerUnavailable(
                f"Classic Bluetooth scan failed ({e}). Is Bluetooth turned on, and does this computer "
                "have a Bluetooth adapter?") from e
        return [Device(addr, name, None) for addr, name in found.items()]

    async def scan(self):
        return await asyncio.to_thread(self._scan_blocking)


# (from_s, to_s, advertised name, address, rssi) within one cycle of the script.
# U2 arrives, U3 arrives (newcomer), U2 leaves (switch), U3 leaves (nobody).
# A stranger's watch and a far-away U5 are always there and must never be reported.
MOCK_SCRIPT = [
    (2, 40, "MAESTRO-U2", "AA:BB:CC:DD:EE:02", -61),
    (15, 65, "MAESTRO-U3", "AA:BB:CC:DD:EE:03", -70),
    (0, 999, "Someone's Watch", "11:22:33:44:55:66", -55),
    (0, 999, "MAESTRO-U5", "AA:BB:CC:DD:EE:05", -92),
]
MOCK_CYCLE_SECONDS = 100


class MockScanner:
    name = "mock"

    def __init__(self, scan_seconds=2.0, script=MOCK_SCRIPT, cycle=MOCK_CYCLE_SECONDS, clock=time.monotonic):
        self.scan_seconds = scan_seconds
        self.script, self.cycle, self.clock = script, cycle, clock
        self.started = clock()

    def devices_at(self, t):
        t %= self.cycle
        return [Device(address, name, rssi) for start, end, name, address, rssi in self.script if start <= t < end]

    async def scan(self):
        await asyncio.sleep(self.scan_seconds)
        return self.devices_at(self.clock() - self.started)


def make_scanner(kind, registry, scan_seconds=None):
    if kind == "ble":
        return BleScanner(scan_seconds or BLE_SCAN_SECONDS)
    if kind == "classic":
        return ClassicScanner(registry.addresses())
    if kind == "mock":
        return MockScanner(scan_seconds or 2.0)
    raise ValueError(f"unknown scanner {kind!r}")
