"""TEST STUB ONLY - stands in for Ahmed's socket server so the gesture module
can be tried on its own. It prints every message it receives and answers each
gesture_detected with a load_content, using the default mapping from
gestures.md. The real routing / context logic lives in the team's server.

Run:  python mock_server.py [--port 65434]
"""
import argparse
import json
import socket
import threading
import time

ACTIONS = {
    # hand mode
    "open_palm": "play_pause",
    "fist": "back",
    "thumb_up": "like",
    "thumb_down": "unlike",
    "thumb_right": "next_track",
    "thumb_left": "previous_track",
    "point_up": "volume_up",
    "point_down": "volume_down",
    # Maestro mode
    "swipe_right": "next_track",
    "swipe_left": "previous_track",
    "swipe_up": "volume_up",
    "swipe_down": "volume_down",
    "circle": "play_pause",
    "check": "like",
    "z": "back",
}

clients = []
lock = threading.Lock()


def broadcast(message):
    line = (json.dumps(message) + "\n").encode("utf-8")
    with lock:
        for conn in list(clients):
            try:
                conn.sendall(line)
            except OSError:
                clients.remove(conn)


def handle(conn, addr):
    with lock:
        clients.append(conn)
    buffer = b""
    try:
        while chunk := conn.recv(4096):
            buffer += chunk
            while b"\n" in buffer:
                line, buffer = buffer.split(b"\n", 1)
                message = json.loads(line)
                print(f"{addr[1]} -> {message['type']:<17} {message['data']}")
                if message["type"] == "gesture_detected":
                    gesture = message["data"]["gesture"]
                    broadcast({"type": "load_content", "source": "server", "ts": time.time(), "data": {
                        "screen": "now_playing", "user_id": None, "action": ACTIONS.get(gesture, "none"),
                        "content": {}, "trigger": {"kind": "gesture", "value": gesture}}})
    except (OSError, json.JSONDecodeError) as e:
        print(f"{addr[1]} error: {e}")
    finally:
        with lock:
            if conn in clients:
                clients.remove(conn)
        conn.close()
        print(f"{addr[1]} disconnected")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=65434)
    args = parser.parse_args()
    server = socket.socket()
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", args.port))
    server.listen(5)
    print(f"Mock Maestro server on 127.0.0.1:{args.port} (Ctrl+C to stop)")
    while True:
        conn, addr = server.accept()
        print(f"{addr[1]} connected")
        threading.Thread(target=handle, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    main()
