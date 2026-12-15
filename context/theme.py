"""Context theme (docs/context-rules.md §8.3): every load_content carries content.theme.

    base   <- time of day      morning / afternoon / evening / night
    accent <- gender           female / male / neutral   (profile, or estimated for guests)
    tint   <- object, else emotion   focus (cup) / energetic (bottle) / happy / sad / angry / surprise / None
    scale  <- age band         1.25 for seniors, else 1.0

The web app maps these names to colours (ui/src/config/themes.ts, themeFor() there is the
same rule). Gesture feedback is never themed.
"""
from dataclasses import asdict, dataclass
from typing import Optional

OBJECT_TINT = {"cup": "focus", "bottle": "energetic"}
EMOTION_TINT = {"happy": "happy", "sad": "sad", "fear": "sad", "angry": "angry", "disgust": "angry",
                "contempt": "angry", "surprise": "surprise"}
SENIOR_SCALE = 1.25


@dataclass(frozen=True)
class Theme:
    base: str
    accent: str
    tint: Optional[str]
    scale: float

    def as_dict(self):
        return asdict(self)


def band_of(hour):
    """R8 time bands; night wraps past midnight."""
    h = hour + 24 if hour < 5 else hour
    return "morning" if h < 12 else "afternoon" if h < 18 else "evening" if h < 23 else "night"


def theme_for(hour, gender=None, emotion=None, object_label=None, age_band=None):
    tint = OBJECT_TINT.get(object_label) or EMOTION_TINT.get(emotion)
    accent = gender if gender in ("female", "male") else "neutral"
    return Theme(band_of(hour), accent, tint, SENIOR_SCALE if age_band == "senior" else 1.0)
