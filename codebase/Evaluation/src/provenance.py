"""Non-secret metadata for reproducible evaluation runs."""
from __future__ import annotations

import hashlib
import importlib.metadata
import platform
import os
import sqlite3
from pathlib import Path


def file_identity(path):
    p = Path(path).resolve()
    return {'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'bytes': p.stat().st_size}


def runtime_metadata():
    packages = {}
    for name in ('numpy', 'pandas', 'torch', 'sentence-transformers', 'transformers', 'scipy'):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    try:
        memory=os.sysconf('SC_PHYS_PAGES')*os.sysconf('SC_PAGE_SIZE')
    except (ValueError,OSError,AttributeError):
        memory=None
    return {'python': platform.python_version(), 'platform': platform.platform(), 'packages': packages,
            'hardware':{'architecture':platform.machine(),'logical_cpus':os.cpu_count(),
                        'physical_memory_bytes':memory},'sqlite_version':sqlite3.sqlite_version}
