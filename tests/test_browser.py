"""Runs the drawing-tool test page (web/tests/plan_editor_test.html) in headless Chrome.

Skipped when Google Chrome isn't installed. Starts its own server on a free port.
"""

import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import pytest

CHROME = next((p for p in [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    shutil.which("google-chrome") or "", shutil.which("chrome") or "",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
] if p and Path(p).exists()), None)
ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def server_url():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "server.app:app", "--port", str(port)],
                            cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    for _ in range(50):
        try:
            urllib.request.urlopen(url + "/api/health")
            break
        except OSError:
            time.sleep(0.1)
    yield url
    proc.terminate()
    proc.wait()


@pytest.mark.skipif(CHROME is None, reason="Google Chrome not installed")
def test_drawing_tools_in_a_real_browser(server_url):
    with tempfile.TemporaryDirectory() as profile:
        out = subprocess.run([CHROME, "--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                              f"--user-data-dir={profile}", "--virtual-time-budget=15000", "--dump-dom",
                              f"{server_url}/tests/plan_editor_test.html"],
                             capture_output=True, text=True, timeout=60).stdout
    result = re.search(r'<pre id="result">(.*?)</pre>', out, re.S)
    assert result, "test page did not run"
    text = result.group(1)
    failures = [line for line in text.splitlines() if not line.startswith("PASS") and line != "DONE"]
    assert "DONE" in text and not failures, text
