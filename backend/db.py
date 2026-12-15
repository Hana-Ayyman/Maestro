"""SQLite storage for the Maestro backend. Plain sqlite3, one file (data/maestro.db).

Playlists keep the web app's shape: {id, name, ownerId, art, songIds, kind}. Their order in
the Library is `position`. Experiment data (trials, SUS, gaze samples) lives in the same file.
"""
import json
import sqlite3
import threading
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, doc TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS songs (id TEXT PRIMARY KEY, doc TEXT NOT NULL, mood TEXT NOT NULL, n INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS playlists (
  id TEXT PRIMARY KEY, owner TEXT NOT NULL, name TEXT NOT NULL, art INTEGER NOT NULL,
  kind TEXT NOT NULL, song_ids TEXT NOT NULL, position REAL NOT NULL);
CREATE TABLE IF NOT EXISTS recent (owner TEXT PRIMARY KEY, song_ids TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS visited (owner TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS trials (
  participant TEXT, condition TEXT, ord INTEGER, task TEXT, start_ts REAL, end_ts REAL,
  duration_s REAL, errors INTEGER, undo_count INTEGER, success INTEGER);
CREATE TABLE IF NOT EXISTS sus (participant TEXT, condition TEXT, answers TEXT);
CREATE TABLE IF NOT EXISTS gaze (user TEXT, screen TEXT, condition TEXT, x REAL, y REAL, ts REAL);
"""
MUSIC_TABLES = ("users", "songs", "playlists", "recent", "visited")


class Database:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.con = sqlite3.connect(str(path), check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        with self.lock:
            self.con.executescript(SCHEMA)

    # ---- setup ------------------------------------------------------------
    def reset_music(self):
        with self.lock, self.con:
            for t in MUSIC_TABLES:
                self.con.execute(f"DELETE FROM {t}")

    def wipe_experiments(self):
        with self.lock, self.con:
            for t in ("trials", "sus", "gaze"):
                self.con.execute(f"DELETE FROM {t}")

    def seed_if_empty(self, data):
        with self.lock, self.con:
            if self.con.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
                return
            for u in data["users"] + [data["guest"]]:
                self.con.execute("INSERT INTO users VALUES (?, ?)", (u["id"], json.dumps(u)))
            for n, s in enumerate(data["songs"]):
                self.con.execute("INSERT INTO songs VALUES (?, ?, ?, ?)", (s["id"], json.dumps(s), s["mood"], n))
            for pos, p in enumerate(data["playlists"]):
                self._insert_playlist(p, pos)
            for owner, ids in data["recent"].items():
                self.con.execute("INSERT INTO recent VALUES (?, ?)", (owner, json.dumps(ids)))
            self.con.execute("INSERT INTO visited VALUES ('U2')")   # as in the web app's mocks

    def _insert_playlist(self, p, position):
        self.con.execute("INSERT INTO playlists VALUES (?, ?, ?, ?, ?, ?, ?)",
                         (p["id"], p["ownerId"], p["name"], p["art"], p["kind"], json.dumps(p["songIds"]), position))

    # ---- users and songs ----------------------------------------------------
    def users(self):
        with self.lock:
            return [json.loads(r["doc"]) for r in self.con.execute("SELECT doc FROM users WHERE id != 'guest' ORDER BY id")]

    def user(self, uid):
        with self.lock:
            r = self.con.execute("SELECT doc FROM users WHERE id = ?", (uid,)).fetchone()
        return json.loads(r["doc"]) if r else None

    def songs(self, ids=None):
        with self.lock:
            rows = self.con.execute("SELECT doc FROM songs ORDER BY n").fetchall()
        all_songs = [json.loads(r["doc"]) for r in rows]
        if ids is None:
            return all_songs
        by_id = {s["id"]: s for s in all_songs}
        return [by_id[i] for i in ids if i in by_id]

    def song(self, sid):
        found = self.songs([sid])
        return found[0] if found else None

    def songs_by_mood(self, mood):
        with self.lock:
            return [json.loads(r["doc"]) for r in self.con.execute("SELECT doc FROM songs WHERE mood = ? ORDER BY n", (mood,))]

    # ---- playlists ----------------------------------------------------------
    @staticmethod
    def _playlist(r):
        return {"id": r["id"], "name": r["name"], "ownerId": r["owner"], "art": r["art"],
                "songIds": json.loads(r["song_ids"]), "kind": r["kind"]}

    def playlists(self, owner):
        with self.lock:
            rows = self.con.execute("SELECT * FROM playlists WHERE owner = ? ORDER BY position", (owner,)).fetchall()
        return [self._playlist(r) for r in rows]

    def playlist(self, owner, pid):
        with self.lock:
            r = self.con.execute("SELECT * FROM playlists WHERE owner = ? AND id = ?", (owner, pid)).fetchone()
        return self._playlist(r) if r else None

    def create_playlist(self, owner, name, art):
        with self.lock, self.con:
            base = f"{owner}-" + ("".join(c if c.isalnum() else "-" for c in name.lower()).strip("-") or "playlist")
            pid = base
            while self.con.execute("SELECT 1 FROM playlists WHERE id = ?", (pid,)).fetchone():
                pid += "-2"
            top = self.con.execute("SELECT COALESCE(MAX(position), 0) FROM playlists").fetchone()[0]
            p = {"id": pid, "name": name, "ownerId": owner, "art": art, "songIds": [], "kind": "normal"}
            self._insert_playlist(p, top + 1)
        return p

    def update_playlist(self, owner, pid, name=None, song_ids=None):
        with self.lock, self.con:
            if name is not None:
                self.con.execute("UPDATE playlists SET name = ? WHERE owner = ? AND id = ?", (name, owner, pid))
            if song_ids is not None:
                self.con.execute("UPDATE playlists SET song_ids = ? WHERE owner = ? AND id = ?", (json.dumps(song_ids), owner, pid))
        return self.playlist(owner, pid)

    def delete_playlist(self, owner, pid):
        """Returns {playlist, index} so the web app can restore it (undo)."""
        with self.lock, self.con:
            mine = self.playlists(owner)
            index = next(i for i, p in enumerate(mine) if p["id"] == pid)
            pos = self.con.execute("SELECT position FROM playlists WHERE id = ?", (pid,)).fetchone()[0]
            self.con.execute("DELETE FROM playlists WHERE id = ?", (pid,))
        return {"playlist": mine[index], "index": index, "position": pos}

    def restore_playlist(self, deleted):
        p = deleted["playlist"]
        with self.lock, self.con:
            if self.con.execute("SELECT 1 FROM playlists WHERE id = ?", (p["id"],)).fetchone():
                return
            self._insert_playlist(p, deleted.get("position", deleted.get("index", 0)))

    def wipe_owner(self, owner):
        with self.lock, self.con:
            self.con.execute("DELETE FROM playlists WHERE owner = ?", (owner,))
            self.con.execute("DELETE FROM recent WHERE owner = ?", (owner,))

    # ---- recent and visited ---------------------------------------------------
    def recent(self, owner):
        with self.lock:
            r = self.con.execute("SELECT song_ids FROM recent WHERE owner = ?", (owner,)).fetchone()
        return json.loads(r["song_ids"]) if r else []

    def add_recent(self, owner, sid):
        ids = [sid] + [i for i in self.recent(owner) if i != sid]
        with self.lock, self.con:
            self.con.execute("INSERT OR REPLACE INTO recent VALUES (?, ?)", (owner, json.dumps(ids[:12])))

    def visit(self, owner):
        """True if the user had signed in before; marks them as visited."""
        with self.lock, self.con:
            seen = bool(self.con.execute("SELECT 1 FROM visited WHERE owner = ?", (owner,)).fetchone())
            self.con.execute("INSERT OR IGNORE INTO visited VALUES (?)", (owner,))
        return seen

    # ---- experiments ------------------------------------------------------------
    def add_trial(self, t):
        with self.lock, self.con:
            self.con.execute("INSERT INTO trials VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                             (t["participant"], t["condition"], t["order"], t["task"], t["start_ts"], t["end_ts"],
                              round(t["end_ts"] - t["start_ts"], 3), t["errors"], t["undo_count"], int(t["success"])))

    def trials(self):
        with self.lock:
            return [dict(r) for r in self.con.execute("SELECT * FROM trials ORDER BY rowid")]

    def add_sus(self, participant, condition, answers):
        with self.lock, self.con:
            self.con.execute("INSERT INTO sus VALUES (?, ?, ?)", (participant, condition, json.dumps(answers)))

    def sus(self):
        with self.lock:
            return [(r["participant"], r["condition"], json.loads(r["answers"]))
                    for r in self.con.execute("SELECT * FROM sus ORDER BY rowid")]

    def add_gaze(self, samples):
        with self.lock, self.con:
            self.con.executemany("INSERT INTO gaze VALUES (?, ?, ?, ?, ?, ?)",
                                 [(s["user"], s["screen"], s.get("condition", ""), s["x"], s["y"], s["ts"]) for s in samples])

    def gaze(self, user=None, screen=None, condition=None):
        q, args = "SELECT * FROM gaze WHERE 1=1", []
        for col, val in (("user", user), ("screen", screen), ("condition", condition)):
            if val is not None:
                q += f" AND {col} = ?"
                args.append(val)
        with self.lock:
            return [dict(r) for r in self.con.execute(q + " ORDER BY rowid", args)]
