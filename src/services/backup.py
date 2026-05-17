import json
from collections.abc import Iterable
from datetime import datetime, timezone

import boto3
from botocore.client import Config

from src.config import settings
from src.models import Entry
from src.schemas import BackupOut


def _client():
    return boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint_url,
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
        region_name=settings.s3_region,
        config=Config(signature_version="s3v4"),
    )


def ensure_bucket(bucket: str) -> None:
    s3 = _client()
    existing = {b["Name"] for b in s3.list_buckets().get("Buckets", [])}
    if bucket not in existing:
        s3.create_bucket(Bucket=bucket)


def upload_backup(entries: Iterable[Entry]) -> BackupOut:
    bucket = settings.s3_bucket
    ensure_bucket(bucket)

    items = [
        {"date": e.date.isoformat(), "sport": e.sport, "creatine": e.creatine}
        for e in entries
    ]
    payload = json.dumps({"entries": items}, indent=2).encode("utf-8")

    key = f"backups/{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
    s3 = _client()
    s3.put_object(Bucket=bucket, Key=key, Body=payload, ContentType="application/json")

    url = s3.generate_presigned_url(
        "get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=3600
    )
    return BackupOut(bucket=bucket, key=key, url=url, entry_count=len(items))
