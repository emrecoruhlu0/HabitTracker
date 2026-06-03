"""E2E test fixtures — uvicorn'u arka planda başlatır, Playwright ile bağlanır."""

import os
import socket
import subprocess
import sys
import time
from collections.abc import Iterator

import httpx
import pytest


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def live_server(tmp_path_factory) -> Iterator[str]:
    db_path = tmp_path_factory.mktemp("e2e-db") / "e2e.db"
    port = _free_port()
    env = {
        **os.environ,
        "DATABASE_URL": f"sqlite:///{db_path}",
        "S3_ENDPOINT_URL": "http://localhost:4566",
        # E2E HTTP üzerinden çalışır; secure cookie aksi halde set edilmez.
        "COOKIE_SECURE": "false",
        "JWT_SECRET": "e2e-test-secret",
    }
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "src.main:app", "--host", "127.0.0.1", "--port", str(port)],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    base = f"http://127.0.0.1:{port}"
    deadline = time.time() + 20
    while time.time() < deadline:
        try:
            r = httpx.get(f"{base}/health", timeout=1.0)
            if r.status_code == 200:
                break
        except httpx.HTTPError:
            time.sleep(0.3)
    else:
        proc.terminate()
        out, err = proc.communicate(timeout=5)
        raise RuntimeError(f"uvicorn boot failed:\nSTDOUT:{out}\nSTDERR:{err}")

    yield base

    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


@pytest.fixture(scope="session")
def base_url(live_server: str) -> str:
    return live_server
