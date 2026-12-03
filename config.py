import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PHOTO_DIR = BASE_DIR / "photos"
SETTINGS_FILE = BASE_DIR / "settings.json"
HOST = "0.0.0.0"
PORT = 5000

DEFAULTS = {
    "sensitivity": 100,
    "rotation": 0,
    "autofocus": True,
    "lens_position": 2.0,
    "zoom": 0,
    "retention_days": 30,
    "motion_enabled": True,
    "cooldown_seconds": 10,
    "min_motion_frames": 2
}

PHOTO_DIR.mkdir(parents=True, exist_ok=True)

def load_settings():
    try:
        data = json.loads(SETTINGS_FILE.read_text())
        return {**DEFAULTS, **data}
    except (OSError, ValueError, TypeError):
        return DEFAULTS.copy()

def save_settings(settings):
    SETTINGS_FILE.write_text(json.dumps(settings, indent=2))
