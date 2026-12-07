"""Tests never touch the user's real data folder: %LOCALAPPDATA% points to a throwaway folder for the
whole session, before any product module reads it (yollar.veri_dizini, the comtypes cache in
sistem/adres.py). Child processes get their own LOCALAPPDATA explicitly in each test."""

import os
import shutil
import tempfile

_GECICI = tempfile.mkdtemp(prefix="pgtest_localappdata_")
os.environ["LOCALAPPDATA"] = _GECICI


def pytest_sessionfinish(session, exitstatus):
    try:
        shutil.rmtree(_GECICI)
    except OSError as e:   # a file still held by a child process: say so, the folder is in %TEMP%
        print(f"\ntest LOCALAPPDATA not removed ({type(e).__name__}): {_GECICI}")
