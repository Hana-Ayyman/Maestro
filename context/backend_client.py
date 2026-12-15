"""The context module's client for the Maestro backend (backend/app.py, http://127.0.0.1:8000).

Context-driven CRUD (context-rules §8.2) goes through here: create Happy Moments, refill and
rename the time-of-day mix, remove a frowned-at song, delete a guest's data. Every method
raises on failure; the engine catches it and skips the CRUD step (it never blocks a rule).
"""
import json
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT_S = 2.0


class BackendClient:
    def __init__(self, base_url="http://127.0.0.1:8000"):
        self.base = base_url.rstrip("/")

    def _call(self, method, path, body=None):
        data = None if body is None else json.dumps(body).encode("utf-8")
        req = urllib.request.Request(self.base + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"} if data else {})
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            return json.loads(r.read() or b"null")

    def get_user(self, uid):
        try:
            return self._call("GET", f"/users/{urllib.parse.quote(uid)}")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise

    def playlists_of(self, uid):
        return self._call("GET", f"/users/{uid}/playlists")

    def create_playlist(self, uid, name, art=3):
        return self._call("POST", f"/users/{uid}/playlists", {"name": name, "art": art})

    def add_song(self, uid, pid, sid):
        return self._call("POST", f"/users/{uid}/playlists/{pid}/songs/{sid}")["added"]

    def remove_song(self, uid, pid, sid):
        self._call("DELETE", f"/users/{uid}/playlists/{pid}/songs/{sid}")

    def update_playlist(self, uid, pid, name=None, song_ids=None):
        body = {}
        if name is not None:
            body["name"] = name
        if song_ids is not None:
            body["songIds"] = list(song_ids)
        return self._call("PATCH", f"/users/{uid}/playlists/{pid}", body)

    def songs_by_mood(self, mood, limit=8):
        return [s["id"] for s in self._call("GET", f"/songs?mood={urllib.parse.quote(mood)}&limit={limit}")]

    def wipe_guest(self):
        self._call("DELETE", "/users/guest/data")
