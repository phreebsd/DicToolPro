"""Shared fixtures for mediasweep_pro tests.

Mocks tkinter and other GUI dependencies so tests can run headless.
"""

import os
import sys
import json
import types
import tempfile
import shutil
from unittest.mock import MagicMock

# ── Mock GUI modules before importing mediasweep_pro ──────────────────────────
# tkinter and its submodules
_tk_mock = MagicMock()
_tk_mock.Tk = MagicMock
_tk_mock.Frame = MagicMock
_tk_mock.Label = MagicMock
_tk_mock.Button = MagicMock
_tk_mock.StringVar = MagicMock
_tk_mock.IntVar = MagicMock
_tk_mock.BooleanVar = MagicMock
_tk_mock.DoubleVar = MagicMock
_tk_mock.Canvas = MagicMock
_tk_mock.Toplevel = MagicMock
_tk_mock.Menu = MagicMock
_tk_mock.END = "end"
_tk_mock.BOTH = "both"
_tk_mock.LEFT = "left"
_tk_mock.RIGHT = "right"
_tk_mock.TOP = "top"
_tk_mock.BOTTOM = "bottom"
_tk_mock.X = "x"
_tk_mock.Y = "y"
_tk_mock.W = "w"
_tk_mock.E = "e"
_tk_mock.N = "n"
_tk_mock.S = "s"
_tk_mock.NW = "nw"
_tk_mock.HORIZONTAL = "horizontal"
_tk_mock.VERTICAL = "vertical"
_tk_mock.NORMAL = "normal"
_tk_mock.DISABLED = "disabled"
_tk_mock.FLAT = "flat"
_tk_mock.RAISED = "raised"
_tk_mock.SUNKEN = "sunken"
_tk_mock.CENTER = "center"

sys.modules.setdefault("tkinter", _tk_mock)
sys.modules.setdefault("tkinter.ttk", MagicMock())
sys.modules.setdefault("tkinter.filedialog", MagicMock())
sys.modules.setdefault("tkinter.messagebox", MagicMock())
sys.modules.setdefault("_tkinter", MagicMock())

# PIL/Pillow mocks (in case not fully installed)
try:
    from PIL import Image, ImageTk
except ImportError:
    _pil_mock = MagicMock()
    sys.modules.setdefault("PIL", _pil_mock)
    sys.modules.setdefault("PIL.Image", _pil_mock)
    sys.modules.setdefault("PIL.ImageTk", _pil_mock)

# pillow_heif mock
sys.modules.setdefault("pillow_heif", MagicMock())

# cv2 mock
sys.modules.setdefault("cv2", MagicMock())

import pytest

# Add repo root to path so we can import mediasweep_pro helpers
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture
def tmp_dir(tmp_path):
    """Provide a temporary directory that is cleaned up after the test."""
    return tmp_path


@pytest.fixture
def sample_files(tmp_path):
    """Create sample files of various sizes for duplicate detection tests."""
    files = {}

    # Create two identical files (duplicates)
    content_a = b"identical content for duplication test" * 100
    f1 = tmp_path / "file1.jpg"
    f2 = tmp_path / "file2.jpg"
    f1.write_bytes(content_a)
    f2.write_bytes(content_a)
    files["dup1"] = str(f1)
    files["dup2"] = str(f2)

    # Create a unique file
    content_b = b"unique content that differs" * 50
    f3 = tmp_path / "unique.png"
    f3.write_bytes(content_b)
    files["unique"] = str(f3)

    # Create a small file (under PARTIAL_BYTES)
    content_c = b"small file content"
    f4 = tmp_path / "small.gif"
    f4.write_bytes(content_c)
    files["small"] = str(f4)

    return files


@pytest.fixture
def cache_dir(tmp_path, monkeypatch):
    """Override CACHE_DIR to use a temp directory."""
    import mediasweep_pro
    cache = tmp_path / "cache"
    cache.mkdir()
    monkeypatch.setattr(mediasweep_pro, "CACHE_DIR", str(cache))
    monkeypatch.setattr(mediasweep_pro, "PREFS_FILE", str(cache / "dedup_prefs.json"))
    monkeypatch.setattr(mediasweep_pro, "HASH_CACHE_FILE", str(cache / "dedup_hash_cache.json"))
    monkeypatch.setattr(mediasweep_pro, "PAUSE_STATE_FILE", str(cache / "dedup_pause_state.json"))
    monkeypatch.setattr(mediasweep_pro, "RECYCLE_MANIFEST", str(cache / "recycle_manifest.json"))
    return str(cache)
