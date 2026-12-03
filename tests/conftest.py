"""Las pruebas usan una base SQLite temporal para no tocar los datos reales."""

import os
import tempfile
from pathlib import Path

os.environ["VIAJAIA_DB_PATH"] = str(Path(tempfile.mkdtemp(prefix="viajaia-test-")) / "test.db")
