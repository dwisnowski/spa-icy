"""Runtime play-area bounds — persisted on device as bounds.json."""

import config

try:
    import ujson as json
except ImportError:
    import json

BOUNDS_PATH = "bounds.json"
_KEYS = ("pan_min", "pan_max", "tilt_min", "tilt_max")
_EDGE_TO_KEY = {
    "left": "pan_min",
    "right": "pan_max",
    "top": "tilt_max",
    "bottom": "tilt_min",
}
_saved = {}  # only keys explicitly set by the user


def _config_defaults():
    return {
        "pan_min": float(config.PAN_MIN_DEG),
        "pan_max": float(config.PAN_MAX_DEG),
        "tilt_min": float(config.TILT_MIN_DEG),
        "tilt_max": float(config.TILT_MAX_DEG),
    }


def _clamp_hw(value):
    return max(0.0, min(180.0, float(value)))


def load():
    global _saved
    _saved = {}
    try:
        with open(BOUNDS_PATH) as fh:
            data = json.load(fh)
    except (OSError, ValueError, TypeError):
        return
    if not isinstance(data, dict):
        return
    for key in _KEYS:
        if key in data and data[key] is not None:
            _saved[key] = _clamp_hw(data[key])


def effective():
    eff = _config_defaults()
    for key in _KEYS:
        if key in _saved:
            eff[key] = _saved[key]
    _normalize_axis(eff, "pan_min", "pan_max")
    _normalize_axis(eff, "tilt_min", "tilt_max")
    return eff


def saved_flags():
    flags = {}
    for key in _KEYS:
        flags[key] = key in _saved
    return flags


def _normalize_axis(eff, min_key, max_key):
    lo = eff[min_key]
    hi = eff[max_key]
    if lo > hi:
        eff[min_key], eff[max_key] = hi, lo


def set_edge(edge_name, value_deg):
    key = _EDGE_TO_KEY.get((edge_name or "").lower())
    if not key:
        raise ValueError("edge")
    _saved[key] = _clamp_hw(value_deg)
    save()


def save():
    try:
        with open(BOUNDS_PATH, "w") as fh:
            json.dump(_saved, fh)
    except OSError:
        pass


def clear():
    global _saved
    _saved = {}
    try:
        import os

        os.remove(BOUNDS_PATH)
    except OSError:
        pass


def canvas_to_degrees(x_norm, y_norm):
    """Map normalized canvas coords (0–1) to pan/tilt using effective bounds."""
    eff = effective()
    pan_n = (float(x_norm) - 0.12) / 0.76
    tilt_n = 1.0 - (float(y_norm) - 0.22) / 0.52
    pan_n = max(0.0, min(1.0, pan_n))
    tilt_n = max(0.0, min(1.0, tilt_n))
    pan_span = eff["pan_max"] - eff["pan_min"] or 1.0
    tilt_span = eff["tilt_max"] - eff["tilt_min"] or 1.0
    pan = eff["pan_min"] + pan_n * pan_span
    tilt = eff["tilt_min"] + tilt_n * tilt_span
    return _clamp_hw(pan), _clamp_hw(tilt)


def status_payload():
    cfg = _config_defaults()
    eff = effective()
    return {
        "effective": eff,
        "saved": saved_flags(),
        "config": cfg,
    }