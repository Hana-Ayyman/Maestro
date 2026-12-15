"""Run: python test_context.py   (no camera, no sockets needed)"""
import unittest
from datetime import datetime

import context_module as cm
from context_module import ContextEngine


def m(t, **data):
    return {"type": t, "source": "x", "ts": 0, "data": data}


def d(out):
    return out[0]["data"]


def core(content):
    """Phase II content keys only. Phase IV adds content.theme to every load_content
    (context-rules §8.3); test_context_phase4.py checks it."""
    return {k: v for k, v in content.items() if k != "theme"}


class Tests(unittest.TestCase):
    def setUp(self):
        self.e = ContextEngine()

    def login(self, uid="U2", rssi=-60, now=100):
        return self.e.handle(m("user_discovered", user_id=uid, device_address="AA", rssi=rssi), now=now)

    def g(self, name, now=500, **kw):
        return self.e.handle(m("gesture_detected", gesture=name, mode="hand", **kw), now=now)

    def ui(self, screen, user="U2"):
        self.e.handle(m("ui_state", screen=screen, user_id=user, playing=True, undo_open=False))

    # R1/R2 -----------------------------------------------------------------
    def test_sign_in_opens_home_with_greeting(self):
        out = self.login()
        self.assertEqual(d(out)["screen"], "home")
        self.assertEqual(d(out)["user_id"], "U2")
        self.assertIn("greeting", d(out)["content"])
        self.assertIn("suggested", d(out)["content"])
        self.assertEqual(d(out)["trigger"], {"kind": "user", "value": "U2"})

    def test_first_visit_only_once(self):
        self.assertTrue(d(self.login())["content"]["first_visit"])
        self.e.handle(m("user_lost", user_id="U2"))
        self.assertNotIn("first_visit", d(self.login(now=200))["content"])

    def test_same_user_again_is_quiet(self):
        self.login()
        self.assertEqual(self.login(now=101), [])

    def test_gestures_work_with_nobody_signed_in(self):
        # users screen is navigated by gesture (pick a profile), so do not ignore them
        out = self.g("thumb_right")
        self.assertEqual(d(out)["action"], "focus_right")
        self.assertEqual(d(out)["screen"], "users")

    def test_unknown_gesture_ignored(self):
        self.assertEqual(self.g("wave"), [])

    # R8 ---------------------------------------------------------------------
    def test_time_of_day(self):
        cases = {3: ("Good night", "Late Night"), 5: ("Good morning", "Study Focus"),
                 12: ("Good afternoon", "Workout"), 18: ("Good evening", "Chill"),
                 23: ("Good night", "Late Night")}
        for hour, want in cases.items():
            self.assertEqual(cm.time_of_day(datetime(2026, 11, 3, hour, 0)), want, hour)

    # R3/R4 ------------------------------------------------------------------
    def test_newcomer_does_not_take_over(self):
        self.login("U2")
        out = self.login("U3", now=110)
        self.assertEqual(core(d(out)["content"]), {"newcomer": "U3"})
        self.assertEqual(d(out)["user_id"], "U2")

    def test_thumb_up_confirms_switch(self):
        self.login("U2")
        self.login("U3", now=110)
        out = self.g("thumb_up", now=112)
        self.assertEqual(d(out)["user_id"], "U3")
        self.assertEqual(d(out)["screen"], "home")

    def test_newcomer_prompt_expires(self):
        self.login("U2")
        self.login("U3", now=110)
        out = self.e.tick(now=110 + cm.NEWCOMER_S)
        self.assertEqual(core(d(out)["content"]), {"newcomer": None})
        self.ui("home")
        out = self.g("thumb_up", now=120)
        self.assertEqual(d(out)["action"], "select")   # no longer a switch

    # R5 ---------------------------------------------------------------------
    def test_active_leaves_switches_to_strongest(self):
        self.login("U2", rssi=-50)
        self.e.nearby["U3"] = -70
        self.e.nearby["U4"] = -55
        out = self.e.handle(m("user_lost", user_id="U2"), now=200)
        self.assertEqual(d(out)["user_id"], "U4")
        self.assertEqual(d(out)["screen"], "home")

    def test_last_user_leaves_pauses_and_shows_users(self):
        self.login("U2")
        out = self.e.handle(m("user_lost", user_id="U2"), now=200)
        self.assertEqual(d(out)["screen"], "users")
        self.assertIsNone(d(out)["user_id"])
        self.assertEqual(d(out)["action"], "pause")

    def test_losing_non_active_user_is_quiet(self):
        self.login("U2")
        self.e.nearby["U3"] = -70
        self.assertEqual(self.e.handle(m("user_lost", user_id="U3")), [])

    # Gestures by screen ----------------------------------------------------
    def test_now_playing_uses_player_actions(self):
        self.login()
        self.ui("now_playing")
        self.assertEqual(d(self.g("thumb_right"))["action"], "next_track")
        self.assertEqual(d(self.g("swipe_left"))["action"], "previous_track")
        self.assertEqual(d(self.g("point_up"))["action"], "volume_up")
        self.assertEqual(d(self.g("swipe_down"))["action"], "volume_down")
        self.assertEqual(d(self.g("check"))["action"], "like")
        self.assertEqual(d(self.g("thumb_down"))["action"], "unlike")

    def test_browse_screens_move_highlight(self):
        self.login()
        for screen in ("home", "library", "search", "playlist", "add_to_playlist", "help"):
            self.ui(screen)
            self.assertEqual(d(self.g("point_down"))["action"], "focus_down", screen)
            self.assertEqual(d(self.g("thumb_up"))["action"], "select", screen)
        self.assertEqual(d(self.g("thumb_left"))["action"], "focus_left")

    def test_screen_field_is_current_screen(self):
        self.login()
        self.ui("library")
        self.assertEqual(d(self.g("fist"))["screen"], "library")
        self.assertEqual(d(self.g("fist"))["action"], "back")

    def test_play_pause_everywhere(self):
        self.login()
        for screen in ("home", "now_playing"):
            self.ui(screen)
            self.assertEqual(d(self.g("circle"))["action"], "play_pause")

    def test_all_15_gestures_mapped(self):
        names = {"open_palm", "fist", "thumb_up", "thumb_down", "thumb_left", "thumb_right",
                 "point_up", "point_down", "swipe_left", "swipe_right", "swipe_up",
                 "swipe_down", "circle", "check", "z"}
        self.assertEqual(names, set(cm.INTENT))

    def test_every_action_is_in_the_agreed_list(self):
        valid = {"play_pause", "next_track", "previous_track", "volume_up", "volume_down", "like",
                 "unlike", "back", "none", "focus_up", "focus_down", "focus_left",
                 "focus_right", "select", "pause", "resume"}
        for table in cm.ACTIONS.values():
            self.assertTrue(set(table.values()) <= valid)

    # Undo of sign-in -------------------------------------------------------
    def test_fist_within_3s_cancels_sign_in(self):
        self.login("U2", now=100)
        out = self.g("fist", now=102)
        self.assertEqual(d(out)["screen"], "users")
        self.assertIsNone(d(out)["user_id"])

    def test_fist_after_3s_is_normal_back(self):
        self.login("U2", now=100)
        self.ui("home")
        self.assertEqual(d(self.g("fist", now=110))["action"], "back")

    def test_fist_within_3s_of_switch_returns_to_previous(self):
        self.login("U2", now=100)
        self.login("U3", now=101)
        self.g("thumb_up", now=102)
        out = self.g("fist", now=104)
        self.assertEqual(d(out)["user_id"], "U2")

    # R7 presence -----------------------------------------------------------
    def test_away_dims_at_10s_then_pauses_at_60s(self):
        self.login()
        self.e.handle(m("presence_changed", present=False), now=1000)
        self.assertEqual(self.e.tick(now=1005), [])
        out = self.e.tick(now=1010)
        self.assertEqual(core(d(out)["content"]), {"overlay": "away"})
        self.assertEqual(d(out)["action"], "none")
        self.assertEqual(self.e.tick(now=1030), [])
        out = self.e.tick(now=1060)
        self.assertEqual(d(out)["action"], "pause")
        self.assertEqual(self.e.tick(now=2000), [])  # only once

    def test_back_in_time_cancels_everything(self):
        self.e.handle(m("presence_changed", present=False), now=1000)
        self.assertEqual(self.e.handle(m("presence_changed", present=True), now=1004), [])
        self.assertEqual(self.e.tick(now=1100), [])

    def test_back_after_dim_brightens(self):
        self.e.handle(m("presence_changed", present=False), now=1000)
        self.e.tick(now=1011)
        out = self.e.handle(m("presence_changed", present=True), now=1020)
        self.assertEqual(core(d(out)["content"]), {"overlay": None})

    def test_open_palm_resumes_after_long_absence(self):
        self.login()
        self.ui("home")
        self.e.handle(m("presence_changed", present=False), now=1000)
        self.e.tick(now=1061)
        self.e.handle(m("presence_changed", present=True), now=1070)
        self.assertEqual(d(self.g("open_palm", now=1071))["action"], "resume")
        self.assertEqual(d(self.g("open_palm", now=1072))["action"], "play_pause")

    # R9 + housekeeping -----------------------------------------------------
    def test_mode_changed_is_silent(self):
        self.assertEqual(self.e.handle(m("mode_changed", mode="maestro")), [])
        self.assertEqual(self.e.mode, "maestro")

    def test_ui_state_adopts_profile_chosen_in_ui(self):
        self.ui("home", user="guest")
        self.assertEqual(self.e.active_user, "guest")

    def test_ui_state_with_no_user_does_not_sign_out(self):
        self.login("U2")
        self.e.handle(m("ui_state", screen="home", user_id=None, playing=False, undo_open=False))
        self.assertEqual(self.e.active_user, "U2")

    def test_foreign_messages_ignored(self):
        for t in ("hello", "load_content", "set_mode"):
            self.assertEqual(self.e.handle(m(t, module="ui")), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
