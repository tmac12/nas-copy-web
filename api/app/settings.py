import json
import os


def _load_json_env(name: str, default: str) -> dict[str, str]:
    raw = os.getenv(name, default)
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError(f"{name} must be a JSON object")
    out: dict[str, str] = {}
    for key, value in data.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise ValueError(f"{name} must map strings to strings")
        out[key] = value
    return out


DB_URL = os.getenv("DB_URL", "postgresql://app:app@localhost:5432/app")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
SOURCE_ROOTS = _load_json_env("SOURCE_ROOTS", '{"videos":"/srv/videos"}')
SOURCE_LABELS = _load_json_env("SOURCE_LABELS", '{"videos":"Videos"}')
NAS_ROOT = os.getenv("NAS_ROOT", "/mnt/nas/multimedia")
QUEUE_NAME = "copy_jobs"
