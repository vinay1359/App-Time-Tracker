import ctypes
from types import SimpleNamespace

import pytest

from backend.platform_utils import _get_idle_seconds_windows


class WindowsFunction:
    def __init__(self, implementation):
        self.implementation = implementation
        self.restype = ctypes.c_int
        self.argtypes = None

    def __call__(self, *args):
        result = self.implementation(*args)
        return self.restype(result).value


@pytest.mark.parametrize(("ticks", "last_input", "seconds"), [
    (0x80000100, 0x80000000, 0.256),
    (0x100000100, 0xFFFFFF00, 0.512),
    (0x200001000, 0x00000C00, 1.024),
])
def test_windows_idle_uses_unsigned_dword_elapsed(monkeypatch, ticks, last_input, seconds):
    def get_last_input(pointer):
        pointer._obj.dwTime = last_input
        return 1

    api = SimpleNamespace(
        user32=SimpleNamespace(GetLastInputInfo=WindowsFunction(get_last_input)),
        kernel32=SimpleNamespace(
            GetTickCount=WindowsFunction(lambda: ticks),
            GetTickCount64=WindowsFunction(lambda: ticks),
        ),
    )
    monkeypatch.setattr(ctypes, "windll", api, raising=False)
    assert _get_idle_seconds_windows() == pytest.approx(seconds)
