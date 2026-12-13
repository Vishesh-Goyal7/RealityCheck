"""Atomic Phase 6 writes with a phase-specific import name."""
import json
import os
from pathlib import Path
import tempfile


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def save_json(data, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=f'.{path.name}.',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as handle:
            json.dump(data,handle,indent=2,ensure_ascii=False,allow_nan=False)
            handle.write('\n');handle.flush();os.fsync(handle.fileno())
        os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)
