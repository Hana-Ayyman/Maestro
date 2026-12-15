"""Seed data for the Maestro backend.

backend/seed.json is exported from the web app's mocks (ui/scripts/export-mocks.ts), so the
backend starts with exactly the users, songs and playlists the app shows without it.
This module adds what Phase IV needs on top:
  * gender and age band per profile (they drive the theme accent and scale, context-rules §8.3);
  * a mood per song (R8-U refills the time-of-day mix with songs of the band's mood);
  * "Comfort" and "Calm" playlists for every profile (R13 suggests them for sad / angry).

Run `python -m backend.seed --reset` to rebuild data/maestro.db. Experiment tables
(trials, SUS, gaze samples) are kept unless --wipe-experiments is given.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED_JSON = Path(__file__).with_name("seed.json")
DEFAULT_DB = ROOT / "data" / "maestro.db"

PROFILE = {  # Phase 1 profile cards; shared with bluetooth/users.json
    "U1": ("male", "adult"), "U2": ("female", "adult"), "U3": ("male", "adult"),
    "U4": ("male", "adult"), "U5": ("male", "adult"),
}

# Mood of a song = the first of Hana's mockup playlists it is in (same rule as ui/src/services/api.ts moodOf).
MOOD_BY_PLAYLIST = [("Workout", "energetic"), ("Study Focus", "focus"), ("Late Night", "dark"), ("Chill", "calm")]
MOODS = ("calm", "upbeat", "focus", "energetic", "dark")

# Extra playlists for R13's suggestions, filled by mood.
MOOD_PLAYLISTS = [("Comfort", "calm", 6), ("Calm", "focus", 7)]


def load():
    data = json.loads(SEED_JSON.read_text(encoding="utf-8"))
    hana = {p["name"]: p["songIds"] for p in data["playlists"] if p["ownerId"] == "U2"}

    def mood(song_id):
        for name, m in MOOD_BY_PLAYLIST:
            if song_id in hana.get(name, []):
                return m
        return "upbeat"

    for u in data["users"]:
        u["gender"], u["ageBand"] = PROFILE.get(u["id"], (None, None))
    data["guest"].update(gender=None, ageBand=None)
    for s in data["songs"]:
        s["mood"] = mood(s["id"])
    by_mood = {m: [s["id"] for s in data["songs"] if s["mood"] == m] for m in MOODS}
    for u in data["users"]:
        for name, m, art in MOOD_PLAYLISTS:
            pid = f"{u['id']}-{name.lower()}"
            if not any(p["id"] == pid for p in data["playlists"]):
                data["playlists"].append({"id": pid, "name": name, "ownerId": u["id"], "art": art,
                                          "songIds": by_mood[m][:8], "kind": "normal"})
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=str(DEFAULT_DB))
    ap.add_argument("--reset", action="store_true", help="drop the music data and seed it again")
    ap.add_argument("--wipe-experiments", action="store_true", help="also delete trials, SUS and gaze samples")
    args = ap.parse_args()
    from .db import Database
    db = Database(args.db)
    if args.reset:
        db.reset_music()
    if args.wipe_experiments:
        db.wipe_experiments()
    db.seed_if_empty(load())
    print(f"seeded {args.db}")


if __name__ == "__main__":
    main()
