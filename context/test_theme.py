from theme import Theme, theme_for


def test_female_evening_theme():
    assert theme_for(hour=20, gender="female") == Theme("evening", "female", None, 1.0)


def test_male_morning_theme():
    assert theme_for(hour=8, gender="male") == Theme("morning", "male", None, 1.0)


def test_unknown_gender_is_neutral():
    assert theme_for(hour=14).accent == "neutral"
    assert theme_for(hour=14).base == "afternoon"


def test_night_band_wraps_midnight():
    assert theme_for(hour=2).base == "night"
    assert theme_for(hour=23).base == "night"
    assert theme_for(hour=5).base == "morning"


def test_object_overrides_emotion_tint():
    assert theme_for(hour=20, emotion="happy", object_label="cup").tint == "focus"
    assert theme_for(hour=20, emotion="happy", object_label="bottle").tint == "energetic"
    assert theme_for(hour=20, emotion="happy").tint == "happy"


def test_emotion_tints():
    assert theme_for(hour=20, emotion="neutral").tint is None
    assert theme_for(hour=20, emotion="disgust").tint == "angry"
    assert theme_for(hour=20, emotion="surprise").tint == "surprise"
    assert theme_for(hour=20, emotion="fear").tint == "sad"


def test_senior_scale():
    assert theme_for(hour=20, age_band="senior").scale == 1.25
    assert theme_for(hour=20, age_band="adult").scale == 1.0


def test_as_dict():
    assert theme_for(hour=20, gender="female").as_dict() == {"base": "evening", "accent": "female", "tint": None, "scale": 1.0}


if __name__ == "__main__":
    import sys
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
