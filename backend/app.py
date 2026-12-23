"""Maestro backend: the REST API named in ui/src/services/api.ts, on FastAPI + SQLite.

Phase IV rubric item *CRUD Content based on the Context*: playlists are created, read,
updated (renamed, refilled) and deleted here, by the web app and by the context module
(context/backend_client.py), and the data persists across restarts in data/maestro.db.
It also stores the experiment trials, SUS answers and gaze samples.

Run:   python -m backend.app            (http://127.0.0.1:8000, docs at /docs)
Reset: python -m backend.seed --reset
"""
import argparse
import csv
import io
import os
from pathlib import Path
from typing import Optional

from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, field_validator

from .db import Database
from .seed import DEFAULT_DB, load

QUICK_PICK_ORDER = ["Favorites", "Chill", "Workout", "Study Focus", "Road Trip", "Daily Mix 1"]
TRIAL_COLUMNS = ["participant", "condition", "order", "task", "start_ts", "end_ts", "duration_s", "errors", "undo_count", "success"]


class NewPlaylist(BaseModel):
    name: str
    art: int = 9

    @field_validator("name")
    @classmethod
    def not_blank(cls, v):
        if not v.strip():
            raise ValueError("name must not be empty")
        return v.strip()


class PlaylistPatch(BaseModel):
    name: Optional[str] = None
    songIds: Optional[list[str]] = None

    @field_validator("name")
    @classmethod
    def not_blank(cls, v):
        if v is not None and not v.strip():
            raise ValueError("name must not be empty")
        return v.strip() if v else v


class Favorite(BaseModel):
    on: bool


class Trial(BaseModel):
    participant: str
    condition: str
    order: int
    task: str
    start_ts: float
    end_ts: float
    errors: int = 0
    undo_count: int = 0
    success: bool


class Sus(BaseModel):
    participant: str
    condition: str
    answers: list[int]

    @field_validator("answers")
    @classmethod
    def ten_answers(cls, v):
        if len(v) != 10 or any(a < 1 or a > 5 for a in v):
            raise ValueError("SUS needs 10 answers from 1 to 5")
        return v


class GazeSample(BaseModel):
    user: str
    screen: str
    condition: str = ""
    x: float
    y: float
    ts: float


def create_app(db_path=DEFAULT_DB, seed=True):
    db = Database(db_path)
    if seed:
        db.seed_if_empty(load())
    app = FastAPI(title="Maestro backend", version="4.0")
    app.add_middleware(CORSMiddleware, allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
                       allow_methods=["*"], allow_headers=["*"])

    def owned(uid, pid):
        p = db.playlist(uid, pid)
        if not p:
            raise HTTPException(404, "playlist not found")
        return p

    # ---- users and songs --------------------------------------------------------
    @app.get("/users")
    def users():
        return db.users()

    @app.get("/users/{uid}")
    def user(uid: str):
        u = db.user(uid)
        if not u:
            raise HTTPException(404, "user not found")
        return u

    @app.get("/songs/suggest")
    def suggest(q: str = ""):
        q = q.strip().lower()
        if len(q) < 2:
            return []
        words = [w.lower() for s in db.songs() for w in (s["title"], s["artist"])]
        out = []
        for w in words:
            if (w.startswith(q) or any(part.startswith(q) for part in w.split())) and w not in out:
                out.append(w)
        return out[:3]

    @app.get("/songs/{sid}")
    def song(sid: str):
        s = db.song(sid)
        if not s:
            raise HTTPException(404, "song not found")
        return s

    @app.get("/songs")
    def songs(q: str = "", mood: Optional[str] = None, limit: int = 50):
        if mood:
            return db.songs_by_mood(mood)[:limit]
        q = q.strip().lower()
        if not q:
            return []
        return [s for s in db.songs() if q in s["title"].lower() or q in s["artist"].lower()][:limit]

    # ---- home, playlists ----------------------------------------------------------
    @app.get("/users/{uid}/home")
    def home(uid: str, suggested: Optional[str] = None):
        mine = db.playlists(uid)
        picks = [p for n in QUICK_PICK_ORDER for p in mine if p["name"] == n]
        for p in mine:
            if len(picks) < 6 and p not in picks:
                picks.append(p)
        picks = picks[:6]
        suggestion = next((p for p in mine if suggested and p["name"] == suggested), None)
        if suggestion and suggestion not in picks and picks:
            picks[-1] = suggestion
        return {"quickPicks": picks, "recentlyPlayed": db.songs(db.recent(uid)),
                "playlists": [p for p in mine if p["kind"] == "normal"]}

    @app.get("/users/{uid}/playlists")
    def playlists(uid: str, name: Optional[str] = None):
        mine = db.playlists(uid)
        if name is not None:
            return [p for p in mine if p["name"].lower() == name.lower() or p["id"] == name]
        return mine

    @app.get("/users/{uid}/playlists/{pid}")
    def playlist(uid: str, pid: str):
        p = owned(uid, pid)
        return {"playlist": p, "songs": db.songs(p["songIds"])}

    @app.post("/users/{uid}/playlists")
    def create(uid: str, body: NewPlaylist):
        return db.create_playlist(uid, body.name, body.art)

    @app.patch("/users/{uid}/playlists/{pid}")
    def update(uid: str, pid: str, body: PlaylistPatch):
        p = owned(uid, pid)
        if body.name is not None and p["kind"] == "favorites":
            raise HTTPException(409, "Favorites cannot be renamed")
        return db.update_playlist(uid, pid, body.name, body.songIds)

    @app.delete("/users/{uid}/playlists/{pid}")
    def delete(uid: str, pid: str):
        if owned(uid, pid)["kind"] == "favorites":
            raise HTTPException(409, "Favorites cannot be deleted")
        return db.delete_playlist(uid, pid)

    @app.post("/users/{uid}/playlists/{pid}/restore")
    def restore(uid: str, pid: str, deleted: dict = Body(...)):
        if deleted.get("playlist", {}).get("id") != pid or deleted["playlist"].get("ownerId") != uid:
            raise HTTPException(422, "restore body does not match the playlist")
        db.restore_playlist(deleted)
        return {"restored": True}

    @app.post("/users/{uid}/playlists/{pid}/songs/{sid}")
    def add_song(uid: str, pid: str, sid: str):
        p = owned(uid, pid)
        if sid in p["songIds"]:
            return {"added": False}
        db.update_playlist(uid, pid, song_ids=p["songIds"] + [sid])
        return {"added": True}

    @app.delete("/users/{uid}/playlists/{pid}/songs/{sid}")
    def remove_song(uid: str, pid: str, sid: str):
        p = owned(uid, pid)
        db.update_playlist(uid, pid, song_ids=[i for i in p["songIds"] if i != sid])
        return {"removed": sid in p["songIds"]}

    # ---- favorites, recent, visited ------------------------------------------------
    def favorites_of(uid):
        return next((p for p in db.playlists(uid) if p["kind"] == "favorites"), None)

    @app.get("/users/{uid}/favorites")
    def favorites(uid: str):
        fav = favorites_of(uid)
        return fav["songIds"] if fav else []

    @app.put("/users/{uid}/favorites/{sid}")
    def set_favorite(uid: str, sid: str, body: Favorite):
        fav = favorites_of(uid)
        if not fav:
            return {"liked": False}
        ids = [i for i in fav["songIds"] if i != sid]
        db.update_playlist(uid, fav["id"], song_ids=([sid] if body.on else []) + ids)
        return {"liked": body.on}

    @app.get("/users/{uid}/recent")
    def recent(uid: str):
        return db.songs(db.recent(uid))

    @app.post("/users/{uid}/recent/{sid}")
    def add_recent(uid: str, sid: str):
        db.add_recent(uid, sid)
        return {"ok": True}

    @app.get("/users/{uid}/visited")
    def visited(uid: str):
        return {"visited": db.visit(uid)}

    @app.delete("/users/guest/data")
    def wipe_guest():
        """R11b: a guest's session data is deleted when they leave."""
        db.wipe_owner("guest")
        return {"wiped": True}

    @app.post("/admin/reset")
    def reset():
        """Between experiment participants: music data back to the seed. Trials, SUS and gaze are kept."""
        db.reset_music()
        db.seed_if_empty(load())
        return {"reset": True}

    # ---- gaze and experiments -----------------------------------------------------
    def export_csvs():
        """data/experiments/*.csv next to the database: what analysis/anova.py reads."""
        out = Path(db_path).parent / "experiments"
        try:
            out.mkdir(exist_ok=True)
            (out / "trials.csv").write_text(trials_csv(), encoding="utf-8")
            (out / "sus.csv").write_text(sus_csv(), encoding="utf-8")
        except OSError as e:      # e.g. open in Excel; the row is already in the database
            print(f"could not write {out}: {e}")

    @app.post("/gaze/samples")
    def add_gaze(samples: list[GazeSample]):
        db.add_gaze([s.model_dump() for s in samples])
        return {"stored": len(samples)}

    @app.get("/gaze/samples")
    def gaze(user: Optional[str] = None, screen: Optional[str] = None, condition: Optional[str] = None):
        return db.gaze(user, screen, condition)

    @app.post("/experiments/trials")
    def add_trial(t: Trial):
        db.add_trial(t.model_dump())
        export_csvs()
        return {"stored": True}

    @app.get("/experiments/trials.csv", response_class=PlainTextResponse)
    def trials_csv():
        out = io.StringIO()
        w = csv.writer(out, lineterminator="\n")
        w.writerow(TRIAL_COLUMNS)
        for r in db.trials():
            w.writerow([r["participant"], r["condition"], r["ord"], r["task"], r["start_ts"], r["end_ts"],
                        r["duration_s"], r["errors"], r["undo_count"], r["success"]])
        return out.getvalue()

    @app.post("/experiments/sus")
    def add_sus(s: Sus):
        db.add_sus(s.participant, s.condition, s.answers)
        export_csvs()
        return {"stored": True}

    @app.get("/experiments/sus.csv", response_class=PlainTextResponse)
    def sus_csv():
        out = io.StringIO()
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["participant", "condition"] + [f"q{i}" for i in range(1, 11)])
        for participant, condition, answers in db.sus():
            w.writerow([participant, condition] + answers)
        return out.getvalue()

    export_csvs()
    return app


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--db", default=os.environ.get("MAESTRO_DB", str(DEFAULT_DB)))
    args = ap.parse_args()
    import uvicorn
    uvicorn.run(create_app(Path(args.db)), host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
