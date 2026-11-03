"""Who is nearby: registry matching and discovered / lost tracking.

Pure logic, no Bluetooth and no socket, so it can be tested offline
(test_presence.py).

  Registry        - users.json; turns a seen device into a user, or None.
  PresenceTracker - sightings in, "discovered" / "lost" events out.

A user is discovered on the first sighting at or above RSSI_MIN and lost
after LOST_AFTER seconds without one. A weak sighting counts as not seen,
so a phone carried out of the room is lost even if it is still faintly
in range. The reported RSSI is the median of the last few sightings,
which smooths the signal so the context module can pick the nearest user.
"""
from __future__ import annotations

import json
import statistics
from dataclasses import dataclass, field

RSSI_MIN = -80        # dBm; roughly "same room"
LOST_AFTER = 20.0     # seconds without a sighting before "lost"
SMOOTH_OVER = 3       # sightings in the RSSI median


@dataclass
class Device:
    """One device seen by a scanner. rssi is None when the scanner cannot
    measure it (classic name requests)."""
    address: str
    name: str | None
    rssi: int | None


@dataclass
class User:
    user_id: str
    name: str
    ble_name: str | None = None
    device_address: str | None = None
    device_name: str | None = None


@dataclass
class Event:
    kind: str            # "discovered" or "lost"
    user_id: str
    data: dict           # message payload, as in message-format.json


class Registry:
    """Registered users from users.json. Only these are ever reported."""

    def __init__(self, users):
        self.users = list(users)

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            return cls(User(**entry) for entry in json.load(f))

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump([u.__dict__ for u in self.users], f, indent=2)
            f.write("\n")

    def get(self, user_id):
        return next((u for u in self.users if u.user_id == user_id), None)

    def match(self, device):
        """The registered user this device belongs to, or None.
        Advertised name first (survives address randomisation), then the
        paired address, then the paired device name."""
        name = (device.name or "").strip().lower()
        address = device.address.upper()
        for user in self.users:
            if user.ble_name and name == user.ble_name.lower():
                return user
        for user in self.users:
            if user.device_address and address == user.device_address.upper():
                return user
        for user in self.users:
            if user.device_name and name == user.device_name.lower():
                return user
        return None

    def addresses(self):
        return [u.device_address for u in self.users if u.device_address]


@dataclass
class _Seen:
    user: User
    device: Device
    last_seen: float
    rssi_history: list = field(default_factory=list)

    @property
    def rssi(self):
        return int(statistics.median(self.rssi_history)) if self.rssi_history else None


class PresenceTracker:
    def __init__(self, registry, rssi_min=RSSI_MIN, lost_after=LOST_AFTER, smooth_over=SMOOTH_OVER):
        self.registry = registry
        self.rssi_min = rssi_min
        self.lost_after = lost_after
        self.smooth_over = smooth_over
        self._present = {}      # user_id -> _Seen

    def update(self, devices, now):
        """Feed one scan's devices; returns the events it causes."""
        events = []
        for device in devices:
            user = self.registry.match(device)
            if user is None:
                continue                      # not ours: never reported or stored
            if device.rssi is not None and device.rssi < self.rssi_min:
                continue                      # too far: counts as not seen
            seen = self._present.get(user.user_id)
            if seen is None:
                seen = self._present[user.user_id] = _Seen(user, device, now)
                self._push_rssi(seen, device.rssi)
                events.append(Event("discovered", user.user_id, self.discovered_data(seen)))
            else:
                seen.device, seen.last_seen = device, now
                self._push_rssi(seen, device.rssi)
        for user_id, seen in list(self._present.items()):
            if now - seen.last_seen >= self.lost_after:
                del self._present[user_id]
                events.append(Event("lost", user_id, {"user_id": user_id, "device_address": seen.device.address}))
        return events

    def present(self):
        """Users in range, nearest (strongest signal) first, as user_discovered payloads."""
        seen = sorted(self._present.values(), key=lambda s: -(s.rssi if s.rssi is not None else -999))
        return [self.discovered_data(s) for s in seen]

    def _push_rssi(self, seen, rssi):
        if rssi is not None:
            seen.rssi_history = (seen.rssi_history + [rssi])[-self.smooth_over:]

    @staticmethod
    def discovered_data(seen):
        data = {"user_id": seen.user.user_id, "device_address": seen.device.address, "name": seen.user.name}
        if seen.device.name:
            data["device_name"] = seen.device.name
        if seen.rssi is not None:
            data["rssi"] = seen.rssi
        return data
