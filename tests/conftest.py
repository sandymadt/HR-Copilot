"""Re-export shared backend test fixtures for top-level tests/."""

import sys
from pathlib import Path

BACKEND_TESTS_DIR = Path(__file__).resolve().parents[1] / "backend" / "tests"
if str(BACKEND_TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_TESTS_DIR))

from conftest import client, db_session, seeded_data  # noqa: E402, F401
