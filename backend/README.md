# Maestro backend

The REST API that `ui/src/services/api.ts` names in its JSDoc, on FastAPI + SQLite
(`data/maestro.db`). Phase IV rubric item **CRUD Content based on the Context**: playlists
are created, read, updated (renamed, refilled) and deleted here, by the web app and by the
context module (`context/backend_client.py`), and survive restarts.

```
python -m backend.app                  # http://127.0.0.1:8000  (API docs: /docs)
python -m backend.seed --reset         # rebuild the music data (keeps experiment data)
python backend/test_backend.py         # 13 offline tests
```

- Seed: `backend/seed.json` is exported from the web app's mocks (`ui/scripts/export-mocks.ts`),
  then `seed.py` adds gender and age band per profile, a mood per song, and the Comfort /
  Calm playlists.
- The web app works without the backend: every call falls back to the mocks
  (`ui/src/services/http.ts`). `?backend=off` forces the mocks.
- Experiment data: `POST /experiments/trials`, `POST /experiments/sus`,
  `GET /experiments/trials.csv`, `GET /experiments/sus.csv`; gaze samples:
  `POST /gaze/samples`, `GET /gaze/samples?user=&screen=&condition=`.
