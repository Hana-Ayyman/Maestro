"""
Fake socket server to test context_module.py alone.
1) python fake_server.py       (terminal 1)
2) python context_module.py    (terminal 2)
It plays a short story and prints every load_content the context module sends back.
"""
import json
import socket
import threading
import time

HOST, PORT = "127.0.0.1", 65434


def msg(mtype, source, data):
    return {"type": mtype, "source": source, "ts": time.time(), "data": data}


def ui(screen, user="U2"):
    return msg("ui_state", "ui", {"screen": screen, "user_id": user, "playing": True, "undo_open": False})


STORY = [
    ("Nobody signed in: point_right moves the highlight on 'users' (expect focus_right)",
     msg("gesture_detected", "gesture", {"gesture": "thumb_right", "mode": "hand"})),
    ("Hana's phone found (expect: home, U2, greeting, first_visit)",
     msg("user_discovered", "bluetooth", {"user_id": "U2", "name": "Hana", "device_address": "AA:01", "rssi": -60})),
    ("UI reports home", ui("home")),
    ("point_down on home (expect focus_down)",
     msg("gesture_detected", "gesture", {"gesture": "point_down", "mode": "hand"})),
    ("UI reports now_playing", ui("now_playing")),
    ("thumb_right on now_playing (expect next_track)",
     msg("gesture_detected", "gesture", {"gesture": "thumb_right", "mode": "hand"})),
    ("Mazen's phone arrives (expect newcomer prompt, still U2)",
     msg("user_discovered", "bluetooth", {"user_id": "U3", "name": "Mazen", "device_address": "AA:02", "rssi": -70})),
    ("thumb_up confirms the switch (expect home, U3)",
     msg("gesture_detected", "gesture", {"gesture": "thumb_up", "mode": "hand"})),
    ("Nobody in camera view (expect overlay away at ~10 s, pause at ~60 s)",
     msg("presence_changed", "gesture", {"present": False})),
    ("Someone is back (expect overlay null)",
     msg("presence_changed", "gesture", {"present": True})),
    ("open_palm after long absence (expect resume)",
     msg("gesture_detected", "gesture", {"gesture": "open_palm", "mode": "hand"})),
    ("Mazen's phone lost; U2 still nearby (expect switch to U2)",
     msg("user_lost", "bluetooth", {"user_id": "U3"})),
    ("Hana's phone lost (expect users screen + pause)",
     msg("user_lost", "bluetooth", {"user_id": "U2"})),
]


def serve():
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(1)
    print(f"fake server on {HOST}:{PORT}, waiting for context_module.py ...")
    conn, _ = srv.accept()
    print("context module connected\n")

    def reader():
        buf = b""
        while True:
            chunk = conn.recv(4096)
            if not chunk:
                return
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                m = json.loads(line)
                print("   <= GOT:", m["type"], json.dumps(m["data"]))

    threading.Thread(target=reader, daemon=True).start()
    time.sleep(1)
    for label, m in STORY:
        print("=>", label)
        conn.sendall((json.dumps(m) + "\n").encode())
        if m["type"] == "presence_changed" and not m["data"]["present"]:
            time.sleep(62)
        else:
            time.sleep(1.2)
    print("\ndone")
    time.sleep(1)


if __name__ == "__main__":
    serve()
