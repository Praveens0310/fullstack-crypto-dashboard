"""Application settings.

Design pattern used here: **Singleton**.
Only one ``Settings`` instance exists per process. The first call builds it
from environment variables; every later call returns the same object, so the
API layer, the repositories and the service all share one configuration.
"""

import os
from threading import Lock

DEFAULT_SNAPSHOT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "tests",
    "fixtures",
    "snapshot.json",
)


class Settings:
    """Process-wide configuration (Singleton)."""

    _instance = None
    _lock = Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    inst = super().__new__(cls)
                    inst.coingecko_url = os.environ.get(
                        "COINGECKO_API_URL",
                        "https://api.coingecko.com/api/v3/coins/markets",
                    )
                    inst.default_limit = int(os.environ.get("DEFAULT_LIMIT", "20"))
                    inst.cache_ttl_seconds = int(
                        os.environ.get("CACHE_TTL_SECONDS", "300")
                    )
                    inst.snapshot_path = os.environ.get(
                        "SNAPSHOT_PATH", DEFAULT_SNAPSHOT
                    )
                    inst.market_source = os.environ.get("MARKET_SOURCE", "live")
                    cls._instance = inst
        return cls._instance

    @classmethod
    def reset(cls):
        """Test helper: drop the cached instance so env changes take effect."""
        with cls._lock:
            cls._instance = None
