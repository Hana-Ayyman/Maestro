# Bluetooth module (Adel)

Rubric item: *Use Bluetooth to Capture UserID and discover*.

The module finds the phones of registered users near the laptop. It reads each user's ID from the phone and tells the Maestro server who arrived and who left:

- `user_discovered {user_id, device_address, name, device_name, rssi}`
- `user_lost {user_id, device_address}`

Devices that are not in `users.json` are ignored: they are never sent and never saved.

Design and reasoning: [DESIGN.md](DESIGN.md). Message format: Mazen's `message-format.json` (agreement #2).

## Setup

Use Python 3.10–3.12, the same range as Mazen's gesture module, so one environment can run both.

```
python -m venv .venv               # in the repo root: one environment for every module
.venv\Scripts\activate
pip install -r requirements.txt
```

**The computer needs Bluetooth.** If it has none, a USB Bluetooth dongle works. Without either, the module stops with "No Bluetooth adapter found". Use `--scanner mock` to test without hardware.

## Phone setup (once per person)

1. Install **nRF Connect for Mobile** (Android or iOS).
2. Open the *Advertiser* tab and add an advertiser.
3. Set its display name to your user's advertised name from `users.json`, for example `MAESTRO-U2` for Hana. Turn on the option to include the device name in the advertisement.
4. Start it. On iPhone, keep the app open in the foreground during the demo.

Because the user ID is in the advertised name, recognition still works when the phone changes its Bluetooth address.

**Classic Bluetooth instead (no app on the phone):**

1. Pair the phone with the laptop.
2. Run `python register_device.py --scanner classic` and pick the phone.
3. Run the module with `--scanner classic`.

This needs PyBluez (see the repo root's `requirements.txt`), which has to be compiled on Windows.

## Run

```
python bluetooth_module.py                     # BLE, sends to 127.0.0.1:65434
python bluetooth_module.py --scanner mock      # scripted phones, no hardware
python bluetooth_module.py --no-socket         # scan and print only
python register_device.py                      # list nearby devices, save one to users.json
python test_presence.py                        # offline tests
```

Useful flags:

| Flag | Default | Meaning |
|---|---|---|
| `--rssi-min` | -80 | Weakest signal (dBm) that counts as nearby. Tune it in the demo room. |
| `--lost-after` | 20 | Seconds a phone may go unseen before its user is lost |
| `--verbose` | off | Print who is nearby after every scan |

The module reconnects to the server every 2 s, so start order doesn't matter. When the server comes back, the module re-sends `user_discovered` for everyone already nearby. Otherwise the server would think nobody is here.

The mock scanner plays a 100 s loop:

- Hana (U2) arrives at 2 s and leaves at 40 s.
- Mazen (U3) arrives at 15 s and leaves at 65 s.
- A stranger's watch and a far-away U5 are always present, and are never reported.

## Files

| File | What it does |
|---|---|
| `bluetooth_module.py` | Main loop: scanner, presence tracking, socket messages |
| `presence.py` | `Registry` (users.json matching) and `PresenceTracker` (discovered / lost, signal smoothing). Pure logic. |
| `scanners.py` | `BleScanner` (bleak), `ClassicScanner` (PyBluez), `MockScanner` |
| `register_device.py` | Lists nearby devices and saves one to a user |
| `users.json` | Users U1–U5. The IDs are shared with the UI. |
| `test_presence.py` | Offline tests (16) |

## Tested

- `test_presence.py`: 16 tests pass.
- End to end against Mazen's `mock_server.py`, with the module started 6 s before the server. The server received `hello`, then U2 (re-sent on connect), U3 discovered, and U2 lost. The stranger and the far-away phone were never sent.
- On a laptop without Bluetooth, both scanners stop with a clear message (exit code 2).
- **Not yet tested with a real phone.** This development laptop has no Bluetooth adapter. Run the five demo steps in [DESIGN.md §7](DESIGN.md) on a laptop with Bluetooth before the demo.
