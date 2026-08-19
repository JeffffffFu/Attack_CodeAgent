from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parent.parent
CACHE_FILE = BACKEND_ROOT / ".cache" / "validation.json"


def main() -> None:
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": 1,
        "rebuilt_at": datetime.now(timezone.utc).isoformat(),
    }
    CACHE_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Rebuilt validation cache: {CACHE_FILE}")


if __name__ == "__main__":
    main()
