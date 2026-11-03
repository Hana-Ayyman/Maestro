"""Offline tests for registry matching, discovered / lost tracking and the
mock scanner. No Bluetooth hardware and no socket needed.

Run:  python test_presence.py
"""
import unittest

from presence import Device, PresenceTracker, Registry, User
from scanners import MockScanner


def registry():
    return Registry([
        User("U1", "Adel", ble_name="MAESTRO-U1"),
        User("U2", "Hana", ble_name="MAESTRO-U2"),
        User("U3", "Mazen", device_address="AA:BB:CC:DD:EE:03", device_name="Mazen's Phone"),
    ])


HANA = Device("11:11:11:11:11:02", "MAESTRO-U2", -60)
ADEL = Device("11:11:11:11:11:01", "MAESTRO-U1", -70)
STRANGER = Device("99:99:99:99:99:99", "Someone's Watch", -40)


def kinds(events):
    return [(e.kind, e.user_id) for e in events]


class RegistryTest(unittest.TestCase):
    def test_matches_advertised_name_any_case(self):
        self.assertEqual(registry().match(Device("x", "maestro-u2", -50)).user_id, "U2")

    def test_matches_paired_address_even_with_another_name(self):
        self.assertEqual(registry().match(Device("aa:bb:cc:dd:ee:03", "Galaxy", None)).user_id, "U3")

    def test_matches_paired_device_name(self):
        self.assertEqual(registry().match(Device("new:address", "Mazen's Phone", None)).user_id, "U3")

    def test_unregistered_device_is_not_matched(self):
        self.assertIsNone(registry().match(STRANGER))
        self.assertIsNone(registry().match(Device("x", None, -50)))


class TrackerTest(unittest.TestCase):
    def setUp(self):
        self.t = PresenceTracker(registry(), rssi_min=-80, lost_after=20)

    def test_first_sighting_discovers_once(self):
        self.assertEqual(kinds(self.t.update([HANA], 0)), [("discovered", "U2")])
        self.assertEqual(self.t.update([HANA], 4), [])

    def test_discovered_payload_matches_message_format(self):
        data = self.t.update([HANA], 0)[0].data
        self.assertEqual(data, {"user_id": "U2", "device_address": HANA.address, "name": "Hana",
                                "device_name": "MAESTRO-U2", "rssi": -60})

    def test_weak_signal_is_not_nearby(self):
        self.assertEqual(self.t.update([Device(HANA.address, "MAESTRO-U2", -90)], 0), [])

    def test_lost_after_timeout_not_before(self):
        self.t.update([HANA], 0)
        self.assertEqual(self.t.update([], 19.9), [])
        events = self.t.update([], 20)
        self.assertEqual(kinds(events), [("lost", "U2")])
        self.assertEqual(events[0].data, {"user_id": "U2", "device_address": HANA.address})

    def test_missed_scans_shorter_than_timeout_do_not_lose(self):
        for now in (0, 15, 30, 45):          # seen every 15 s, scans in between miss it
            self.t.update([HANA], now)
            self.assertEqual(self.t.update([], now + 8), [])

    def test_weak_sighting_does_not_keep_user_present(self):
        self.t.update([HANA], 0)
        weak = Device(HANA.address, "MAESTRO-U2", -95)
        self.assertEqual(self.t.update([weak], 10), [])
        self.assertEqual(kinds(self.t.update([weak], 20)), [("lost", "U2")])

    def test_comes_back_after_lost(self):
        self.t.update([HANA], 0)
        self.t.update([], 25)
        self.assertEqual(kinds(self.t.update([HANA], 30)), [("discovered", "U2")])

    def test_stranger_is_never_reported_or_kept(self):
        self.assertEqual(self.t.update([STRANGER], 0), [])
        self.assertEqual(self.t.present(), [])

    def test_rssi_is_median_of_recent_sightings(self):
        for now, rssi in enumerate([-60, -75, -62, -61]):
            self.t.update([Device(HANA.address, "MAESTRO-U2", rssi)], now)
        self.assertEqual(self.t.present()[0]["rssi"], -62)   # median of -75, -62, -61

    def test_present_lists_nearest_first(self):
        self.t.update([ADEL, HANA], 0)
        self.assertEqual([d["user_id"] for d in self.t.present()], ["U2", "U1"])

    def test_classic_sighting_without_rssi(self):
        events = self.t.update([Device("AA:BB:CC:DD:EE:03", "Mazen's Phone", None)], 0)
        self.assertEqual(kinds(events), [("discovered", "U3")])
        self.assertNotIn("rssi", events[0].data)


class MockScannerTest(unittest.TestCase):
    def test_script_plays_the_scenario(self):
        """U2 arrives, U3 arrives, U2 leaves, U3 leaves; the watch and the
        far-away U5 are never reported."""
        reg = Registry([User(f"U{i}", f"User {i}", ble_name=f"MAESTRO-U{i}") for i in range(1, 6)])
        tracker = PresenceTracker(reg, rssi_min=-80, lost_after=20)
        scanner = MockScanner()
        timeline = []
        for now in range(0, 100, 2):
            for e in tracker.update(scanner.devices_at(now), now):
                timeline.append((now, e.kind, e.user_id))
        self.assertEqual([(k, u) for _, k, u in timeline],
                         [("discovered", "U2"), ("discovered", "U3"), ("lost", "U2"), ("lost", "U3")])
        self.assertEqual([t for t, _, _ in timeline], [2, 16, 58, 84])


if __name__ == "__main__":
    unittest.main(verbosity=1)
