"""LocalStack S3 backup integration testi.

Docker + LocalStack çalışıyorsa S3 upload + presigned URL doğrulanır.
Yoksa skip edilir.
"""

import json
from datetime import date

import pytest
import requests

try:
    from testcontainers.localstack import LocalStackContainer
except ImportError:  # pragma: no cover
    LocalStackContainer = None  # type: ignore[assignment]

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def localstack_url():
    if LocalStackContainer is None:
        pytest.skip("testcontainers-localstack not installed")
    try:
        with LocalStackContainer("localstack/localstack:3.0").with_services("s3") as ls:
            yield ls.get_url()
    except Exception as exc:
        pytest.skip(f"LocalStack başlatılamadı: {exc}")


def test_backup_uploads_and_url_works(localstack_url, monkeypatch):
    monkeypatch.setenv("S3_ENDPOINT_URL", localstack_url)
    monkeypatch.setenv("S3_BUCKET", "test-bucket")

    from importlib import reload

    import src.config
    import src.services.backup as backup_mod

    reload(src.config)
    reload(backup_mod)

    from src.models import Entry

    entries = [
        Entry(date=date(2026, 5, 17), sport=True, creatine=True),
        Entry(date=date(2026, 5, 16), sport=False, creatine=True),
    ]
    result = backup_mod.upload_backup(entries)
    assert result.bucket == "test-bucket"
    assert result.entry_count == 2
    assert result.key.endswith(".json")

    res = requests.get(result.url, timeout=10)
    assert res.status_code == 200
    data = json.loads(res.text)
    assert len(data["entries"]) == 2
    assert data["entries"][0]["date"] == "2026-05-17"
