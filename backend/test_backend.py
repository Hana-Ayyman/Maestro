import pytest
from fastapi.testclient import TestClient

from backend.app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app(tmp_path / "t.db", seed=True)
    return TestClient(app)


def test_users_have_gender(client):
    users = client.get("/users").json()
    hana = next(u for u in users if u["id"] == "U2")
    assert hana["gender"] == "female"
    assert next(u for u in users if u["id"] == "U1")["gender"] == "male"
    assert all(u["id"] != "guest" for u in users)


def test_songs_have_mood(client):
    s = client.get("/songs/s1").json()
    assert s["mood"] in {"calm", "upbeat", "focus", "energetic", "dark"}


def test_crud_playlist_full_cycle(client):
    created = client.post("/users/U2/playlists", json={"name": "Kitchen", "art": 3}).json()
    pid = created["id"]
    assert created["songIds"] == [] and created["kind"] == "normal"
    assert client.post(f"/users/U2/playlists/{pid}/songs/s4").json() == {"added": True}
    assert client.post(f"/users/U2/playlists/{pid}/songs/s4").json() == {"added": False}
    renamed = client.patch(f"/users/U2/playlists/{pid}", json={"name": "Kitchen 2"}).json()
    assert renamed["name"] == "Kitchen 2"
    got = client.get(f"/users/U2/playlists/{pid}").json()
    assert got["playlist"]["name"] == "Kitchen 2" and [s["id"] for s in got["songs"]] == ["s4"]
    deleted = client.delete(f"/users/U2/playlists/{pid}").json()
    assert client.get(f"/users/U2/playlists/{pid}").status_code == 404
    client.post(f"/users/U2/playlists/{pid}/restore", json=deleted)
    assert client.get(f"/users/U2/playlists/{pid}").json()["playlist"]["name"] == "Kitchen 2"


def test_rename_rejects_empty_name(client):
    pid = client.get("/users/U2/playlists").json()[1]["id"]
    assert client.patch(f"/users/U2/playlists/{pid}", json={"name": "  "}).status_code == 422


def test_favorites_cannot_be_deleted(client):
    fav = client.get("/users/U2/playlists").json()[0]
    assert fav["kind"] == "favorites"
    assert client.delete(f"/users/U2/playlists/{fav['id']}").status_code == 409


def test_favorite_toggle(client):
    assert client.put("/users/U2/favorites/s5", json={"on": True}).json() == {"liked": True}
    assert "s5" in client.get("/users/U2/favorites").json()
    client.put("/users/U2/favorites/s5", json={"on": False})
    assert "s5" not in client.get("/users/U2/favorites").json()


def test_home_puts_suggestion_in_quick_picks(client):
    home = client.get("/users/U2/home", params={"suggested": "Late Night"}).json()
    assert len(home["quickPicks"]) == 6
    assert any(p["name"] == "Late Night" for p in home["quickPicks"])


def test_search(client):
    names = [s["title"] for s in client.get("/songs", params={"q": "mid"}).json()]
    assert "Midnight Orchard" in names


def test_trials_csv_header(client):
    client.post("/experiments/trials", json={
        "participant": "P01", "condition": "hand", "order": 1, "task": "play_playlist",
        "start_ts": 10.0, "end_ts": 25.5, "errors": 1, "undo_count": 0, "success": True})
    csv = client.get("/experiments/trials.csv").text.splitlines()
    assert csv[0] == "participant,condition,order,task,start_ts,end_ts,duration_s,errors,undo_count,success"
    assert csv[1].startswith("P01,hand,1,play_playlist,10.0,25.5,15.5,1,0,")


def test_sus_csv(client):
    client.post("/experiments/sus", json={"participant": "P01", "condition": "gaze", "answers": [3] * 10})
    csv = client.get("/experiments/sus.csv").text.splitlines()
    assert csv[0] == "participant,condition,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10"


def test_gaze_samples_roundtrip(client):
    client.post("/gaze/samples", json=[{"user": "U2", "screen": "home", "condition": "", "x": 100, "y": 200, "ts": 1.0}])
    rows = client.get("/gaze/samples", params={"user": "U2", "screen": "home"}).json()
    assert rows == [{"user": "U2", "screen": "home", "condition": "", "x": 100.0, "y": 200.0, "ts": 1.0}]


def test_experiment_data_survives_a_restart(tmp_path):
    db = tmp_path / "m.db"
    first = TestClient(create_app(db))
    first.post("/experiments/trials", json={"participant": "P01", "condition": "hand", "order": 1, "task": "t",
                                            "start_ts": 1, "end_ts": 2, "success": True})
    first.post("/experiments/sus", json={"participant": "P01", "condition": "hand", "answers": [3] * 10})
    again = TestClient(create_app(db))
    for name in ("trials.csv", "sus.csv"):
        text = again.get(f"/experiments/{name}").text
        assert len(text.splitlines()) == 2
        assert (tmp_path / "experiments" / name).read_text(encoding="utf-8") == text


def test_guest_wipe(client):
    client.post("/users/guest/playlists", json={"name": "Temp", "art": 1})
    assert any(p["name"] == "Temp" for p in client.get("/users/guest/playlists").json())
    client.delete("/users/guest/data")
    assert not any(p["name"] == "Temp" for p in client.get("/users/guest/playlists").json())


def test_find_by_name(client):
    p = client.get("/users/U2/playlists", params={"name": "chill"}).json()
    assert len(p) == 1 and p[0]["name"] == "Chill"



def test_admin_reset_restores_music_but_keeps_trials(client):
    client.post("/users/U2/playlists", json={"name": "Temp", "art": 1})
    client.post("/experiments/trials", json={"participant": "P01", "condition": "hand", "order": 1, "task": "t",
                                             "start_ts": 1.0, "end_ts": 2.0, "success": True})
    assert client.post("/admin/reset").json() == {"reset": True}
    assert not any(p["name"] == "Temp" for p in client.get("/users/U2/playlists").json())
    assert len(client.get("/experiments/trials.csv").text.splitlines()) == 2


if __name__ == "__main__":
    import sys
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
