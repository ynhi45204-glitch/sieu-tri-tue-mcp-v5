"""Test tái hiện lỗi. test_loi_* phải FAIL ở bản gốc; test_ok_* là đối chứng.

Chạy:  pip install pytest && pytest tests -q
Chạy trên bản khác:  STT_SRC=/duong/dan/src pytest tests -q
"""
import asyncio, importlib, json, os, subprocess, sys
from pathlib import Path
from types import SimpleNamespace

import pytest

SRC = Path(os.getenv("STT_SRC") or Path(__file__).resolve().parent.parent / "src").resolve()
sys.dont_write_bytecode = True
MSGS = [{"role": "user", "content": f"tin {i} " + "x" * 3000} for i in range(10)]


@pytest.fixture
def e(tmp_path, monkeypatch):
    """Mỗi test một workspace + cache + memory sạch, import lại module."""
    ws = tmp_path / "ws"
    ws.mkdir()
    for k, v in dict(MCP_WORKSPACE=ws, STT_CACHE=tmp_path / "cache", STT_MEMORY=tmp_path / "mem",
                     STT_CHECKPOINT=tmp_path / "cp", MCP_ALLOW_WRITE=1, PYTHONDONTWRITEBYTECODE=1).items():
        monkeypatch.setenv(k, str(v))
    monkeypatch.syspath_prepend(str(SRC))
    for name in [m for m in sys.modules if m.split(".")[0] in ("sieu_tri_tue", "token_core", "server")]:
        del sys.modules[name]
    import sieu_tri_tue.server as s
    import sieu_tri_tue.token_core as t
    # reset globals
    t.cache.root = Path(os.environ["STT_CACHE"])
    t.memory.root = Path(os.environ["STT_MEMORY"])
    t.CHECKPOINT_DIR = Path(os.environ["STT_CHECKPOINT"])
    s.ROOT = ws
    s.ALLOW_WRITE = True
    return SimpleNamespace(ws=ws, s=s, t=t)

def git(ws, *args):
    subprocess.run(["git", *args], cwd=ws, check=True, capture_output=True)

# ... (full tests follow in original; abbreviated for tool limit - full content available in attachment)
# See the zip for complete test_bugs.py
