from __future__ import annotations

import hashlib
import re
from pathlib import Path


def compute_md5(content: bytes) -> str:
    return hashlib.md5(content).hexdigest()


def sanitize_filename(filename: str) -> str:
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", Path(filename).name)
    return safe_name or "uploaded_file"

