"""Test doubles for the context engine: a settable clock and an in-memory backend."""
from datetime import datetime


class FakeClock:
    def __init__(self, hour=20, minute=0):
        self.t = datetime(2026, 12, 15, hour, minute).timestamp()

    def __call__(self):
        return self.t

    def advance(self, s):
        self.t += s


USERS = {
    "U1": {"id": "U1", "name": "Adel", "gender": "male", "ageBand": "adult"},
    "U2": {"id": "U2", "name": "Hana", "gender": "female", "ageBand": "adult"},
    "U3": {"id": "U3", "name": "Mazen", "gender": "male", "ageBand": "adult"},
}


class FakeBackend:
    def __init__(self, down=False):
        self.down = down
        self.calls = []
        self.playlists = {
            "U2": [{"id": "U2-chill", "name": "Chill", "songIds": ["s1", "s2", "s3"]},
                   {"id": "U2-daily-mix-1", "name": "Daily Mix 1", "songIds": ["s4"]}],
            "U3": [{"id": "U3-chill", "name": "Chill", "songIds": ["s1"]}],
            "guest": [],
        }

    def _check(self, name, *args):
        self.calls.append((name, *args))
        if self.down:
            raise ConnectionError("backend down")

    def get_user(self, uid):
        self._check("get_user", uid)
        return USERS.get(uid)

    def playlists_of(self, uid):
        self._check("playlists_of", uid)
        return self.playlists.setdefault(uid, [])

    def create_playlist(self, uid, name):
        self._check("create_playlist", uid, name)
        p = {"id": f"{uid}-{name.lower().replace(' ', '-')}", "name": name, "songIds": []}
        self.playlists.setdefault(uid, []).append(p)
        return p

    def add_song(self, uid, pid, sid):
        self._check("add_song", uid, pid, sid)
        p = next(p for p in self.playlists[uid] if p["id"] == pid)
        if sid in p["songIds"]:
            return False
        p["songIds"].append(sid)
        return True

    def remove_song(self, uid, pid, sid):
        self._check("remove_song", uid, pid, sid)
        p = next(p for p in self.playlists[uid] if p["id"] == pid)
        p["songIds"].remove(sid)

    def update_playlist(self, uid, pid, name=None, song_ids=None):
        self._check("update_playlist", uid, pid, name, song_ids)
        p = next(p for p in self.playlists[uid] if p["id"] == pid)
        if name:
            p["name"] = name
        if song_ids is not None:
            p["songIds"] = list(song_ids)
        return p

    def songs_by_mood(self, mood, limit=8):
        self._check("songs_by_mood", mood)
        return [f"{mood}-{i}" for i in range(limit)]

    def wipe_guest(self):
        self._check("wipe_guest")
        self.playlists["guest"] = []
