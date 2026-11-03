# Bluetooth module: design (Adel)

**Rubric item:** *Use Bluetooth to Capture UserID and discover* (1 pt).
**Code:** `bluetooth_module/`. **Talks to:** Ahmed's server, using the message format in agreement #2 (Mazen's `message-format.json`).
**Used by:** the context rules R1–R6 ([docs/context-rules.md §2.1](../docs/context-rules.md)).
**Status:**
- Built: 16 offline tests pass, plus an end-to-end test against Mazen's `mock_server.py`.
- **Not yet tested with a real phone**, because the development laptop has no Bluetooth adapter.
- How to run it: [README.md](README.md).

## 1. What it does

1. It **discovers** Bluetooth devices near the laptop.
2. It **captures the user ID** by matching each device against a registry of the team's phones.
3. It **reports** arrivals and departures over the socket:
   - `user_discovered {user_id, device_address, name, device_name, rssi}`
   - `user_lost {user_id, device_address}`

Phase 1 identified users with a printed ArUco card held up to the camera. Phase II replaces that with the phone in the user's pocket. Sign-in needs no gesture at all, which matters for Nour, whose hands are covered in flour.

## 2. How a phone is recognised

Modern phones change their Bluetooth address over time for privacy (Becker et al., 2019), so matching on a fixed address alone is unreliable. The module supports three ways to recognise a phone. `users.json` says which applies to each user.

| Scanner | How the phone is set up | How it matches | Notes |
|---|---|---|---|
| **`ble`** (default) | The phone runs a free BLE advertiser app (e.g. nRF Connect) that advertises the name **`MAESTRO-U2`** | The advertised name carries the user ID, so the ID is literally captured over Bluetooth | Uses `bleak`, which installs with pip on Windows and Python 3.12. Unaffected by address changes. |
| **`classic`** | The phone is paired with the laptop once | Checks each registered address with a name request, plus a normal discovery scan | Uses PyBluez when it is installed. Works while the phone is not discoverable. Slower (about 10 s per cycle). |
| **`mock`** | None | Plays a script: U2 arrives, U3 arrives, U2 leaves… | Lets Ahmed, Marwan and Hana test without hardware |

## 3. Registry: `bluetooth_module/users.json`

The user IDs are shared with the UI's mock data (`ui/src/mocks/users.ts`). They are the Phase 1 profile cards #1–#5.

```json
[
  {"user_id": "U1", "name": "Adel",   "ble_name": "MAESTRO-U1", "device_address": null, "device_name": null},
  {"user_id": "U2", "name": "Hana",   "ble_name": "MAESTRO-U2", "device_address": null, "device_name": null},
  {"user_id": "U3", "name": "Mazen",  "ble_name": "MAESTRO-U3", "device_address": null, "device_name": null},
  {"user_id": "U4", "name": "Marwan", "ble_name": "MAESTRO-U4", "device_address": null, "device_name": null},
  {"user_id": "U5", "name": "Ahmed",  "ble_name": "MAESTRO-U5", "device_address": null, "device_name": null}
]
```

`register_device.py` scans for 10 s and lists the devices it sees, then saves the one you pick against a user. It fills in `device_address` and `device_name` for the `classic` scanner.

## 4. Discovery logic (`presence.py`, pure and unit-tested)

| Setting | Default | Why |
|---|---|---|
| Scan cycle | 4 s (BLE), about 10 s (classic) | Fast enough that sign-in feels immediate |
| Minimum signal for "nearby" | −80 dBm (`--rssi-min`) | Roughly the same room. A phone two rooms away does not sign in. |
| Discovered | First sighting at or above the minimum | One sighting is enough because the advertised name is specific |
| Lost | Not seen for 20 s (`--lost-after`) | Several missed scans in a row, so a single dropped packet never signs someone out |
| Signal value sent | Median of the last 3 sightings | Smooths the signal so the context module can pick the nearest user (R2, R5) |

Each message is sent once per change. The module also sends `hello {module: "bluetooth", version: 1}` on connect. It reuses Mazen's `socket_client.py` unchanged, so it reconnects every 2 s and drops messages while the server is down, the same as the gesture module. Because who is here is ongoing state, unlike a gesture, the module **re-sends `user_discovered` for everyone already nearby** each time it (re)connects. Mazen's module does the same with `mode_changed`.

## 5. Files

| File | Purpose |
|---|---|
| `bluetooth_module.py` | Main loop: scanner, presence tracking, socket messages. Flags: `--scanner ble\|classic\|mock`, `--host`, `--port`, `--rssi-min`, `--lost-after`, `--no-socket` |
| `scanners.py` | `BleScanner` (bleak), `ClassicScanner` (PyBluez), `MockScanner` |
| `presence.py` | `Registry` (users.json matching) and `PresenceTracker` (sightings in, discovered/lost events out) |
| `socket_client.py` | Copy of Mazen's newline-delimited JSON client |
| `register_device.py` | Lists nearby devices and saves one to `users.json` |
| `users.json` | Registry (§3) |
| `test_presence.py` | Offline tests: arrival, departure, weak signal ignored, flicker does not cause a "lost", nearest user |
| `requirements.txt` | `bleak`; PyBluez is optional and only needed for `classic` |
| `README.md` | Setup, phone setup, run, test |

## 6. Privacy

Phase 1's survey found privacy to be a main concern (Q8).

- Only **registered** devices are reported. Other devices are never sent over the socket and never written to disk.
- `register_device.py` shows nearby devices on screen only, and only while you are registering.
- The message carries a user ID and a phone name, nothing else.

## 7. How to demo it for the rubric

1. Start `mock_server.py` (Mazen's) or Ahmed's server.
2. Run `python bluetooth_module.py`. The server log shows `hello`.
3. Turn on Hana's advertiser on her phone. The log shows `user_discovered U2 … rssi=-61`, and the UI moves from **Who's listening?** to **Good evening, Hana** (R2).
4. Turn on Mazen's advertiser. The UI shows "Mazen is nearby. Controls stay with Hana" (R3).
5. Turn off Hana's advertiser and wait 20 s. The log shows `user_lost U2`, and the UI switches to Mazen (R5).

## 8. Known limits

- BLE signal strength varies with the body, walls and phone model. −80 dBm is a starting point; tune it on demo day with `--rssi-min`.
- iPhones only advertise from an app while the app is in the foreground. Keep nRF Connect open during the demo.
- A Windows laptop running classic and BLE scans at the same time can slow both down, so run one scanner at a time.
- **Needs a Bluetooth adapter.** Without one, the module stops with "No Bluetooth adapter found". A USB dongle is enough. Run it on a teammate's laptop if needed.
- **Classic scanning on Windows** needs PyBluez, which has no prebuilt package for Python 3.12 and must be compiled with Microsoft C++ Build Tools. That is why BLE is the default.
- **Python 3.10–3.12.** bleak 3 needs 3.10 or newer, and Mazen's mediapipe pin needs 3.12 or older.
