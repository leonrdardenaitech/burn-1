"""Sync git-tracked heavy media (.mp4/.mp3/.gif/.webm/.wav) to Cloudflare R2."""
from __future__ import annotations

import os
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import boto3
from botocore.config import Config

REPO_ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = REPO_ROOT / ".env"

CONTENT_TYPES = {
    ".mp4": "video/mp4",
    ".mp3": "audio/mpeg",
    ".gif": "image/gif",
    ".webm": "video/webm",
    ".wav": "audio/wav",
}


def load_env(path: Path) -> dict[str, str]:
    """Parse KEY=VALUE pairs from a local .env file without mutating os.environ."""
    env: dict[str, str] = {}
    if not path.exists():
        return env
    for raw_line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def collect_tracked_media(repo_root: Path) -> list[tuple[Path, str]]:
    """Return (local_path, r2_key) pairs for tracked media excluding downloads/."""
    raw = subprocess.check_output(["git", "-C", str(repo_root), "ls-files", "-z"])
    items: list[tuple[Path, str]] = []
    for entry in raw.split(b"\x00"):
        if not entry:
            continue
        rel = entry.decode("utf-8", errors="replace").replace("\\", "/")
        if rel.startswith("downloads/"):
            continue
        ext = Path(rel).suffix.lower()
        if ext not in CONTENT_TYPES:
            continue
        local_path = repo_root / rel
        if local_path.is_file():
            items.append((local_path, rel))
    return items


def list_existing_objects(s3, bucket: str) -> dict[str, int]:
    """Return {key: size_bytes} currently stored in the R2 bucket."""
    existing: dict[str, int] = {}
    paginator = s3.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket):
        for obj in page.get("Contents", []):
            existing[obj["Key"]] = int(obj["Size"])
    return existing


def configure_cors(s3, bucket: str) -> None:
    """Allow cross-origin GET/HEAD video & range requests from burn-1.com."""
    try:
        s3.put_bucket_cors(
            Bucket=bucket,
            CORSConfiguration={
                "CORSRules": [
                    {
                        "AllowedOrigins": ["*"],
                        "AllowedMethods": ["GET", "HEAD"],
                        "AllowedHeaders": ["*"],
                        "ExposeHeaders": [
                            "Content-Length",
                            "Content-Range",
                            "Accept-Ranges",
                            "ETag",
                        ],
                        "MaxAgeSeconds": 86400,
                    }
                ]
            },
        )
        print("CORS_CONFIGURED: OK", flush=True)
    except Exception as exc:
        print(f"CORS_WARN: {exc}", flush=True)


def upload_one(s3, bucket: str, local_path: Path, key: str) -> tuple[str, int]:
    """Upload one media asset to R2 with explicit MIME type and immutable cache."""
    content_type = CONTENT_TYPES[local_path.suffix.lower()]
    size_bytes = local_path.stat().st_size
    s3.upload_file(
        Filename=str(local_path),
        Bucket=bucket,
        Key=key,
        ExtraArgs={
            "ContentType": content_type,
            "CacheControl": "public, max-age=31536000, immutable",
        },
    )
    return key, size_bytes


def main() -> int:
    env = load_env(ENV_PATH)
    account_id = env.get("R2_ACCOUNT_ID") or os.environ.get("R2_ACCOUNT_ID", "")
    access_key = env.get("R2_ACCESS_KEY_ID") or os.environ.get("R2_ACCESS_KEY_ID", "")
    secret_key = env.get("R2_SECRET_ACCESS_KEY") or os.environ.get("R2_SECRET_ACCESS_KEY", "")
    bucket = env.get("R2_BUCKET") or os.environ.get("R2_BUCKET", "burn1-media")
    if not (account_id and access_key and secret_key and bucket):
        raise SystemExit("Missing R2_ACCOUNT_ID / R2_ACCESS_KEY_ID / R2_SECRET_ACCESS_KEY / R2_BUCKET")

    s3 = boto3.client(
        "s3",
        endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name="auto",
        config=Config(retries={"max_attempts": 4, "mode": "standard"}),
    )

    configure_cors(s3, bucket)
    existing = list_existing_objects(s3, bucket)
    media_items = collect_tracked_media(REPO_ROOT)

    to_upload: list[tuple[Path, str]] = []
    skipped = 0
    total_target_bytes = 0
    for local_path, key in media_items:
        sz = local_path.stat().st_size
        total_target_bytes += sz
        if existing.get(key) == sz:
            skipped += 1
        else:
            to_upload.append((local_path, key))

    print(
        f"MEDIA_FOUND: {len(media_items)} files ({total_target_bytes / 1048576:.2f} MB) | "
        f"TO_UPLOAD: {len(to_upload)} | ALREADY_SYNCED: {skipped}",
        flush=True,
    )

    uploaded = 0
    failed = 0
    uploaded_bytes = 0
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {
            pool.submit(upload_one, s3, bucket, lp, key): key for lp, key in to_upload
        }
        for fut in as_completed(futures):
            key = futures[fut]
            try:
                _, sz = fut.result()
                uploaded += 1
                uploaded_bytes += sz
                if uploaded % 10 == 0 or uploaded == len(to_upload):
                    print(
                        f"PROGRESS: {uploaded}/{len(to_upload)} uploaded "
                        f"({uploaded_bytes / 1048576:.2f} MB)",
                        flush=True,
                    )
            except Exception as exc:
                failed += 1
                print(f"UPLOAD_FAIL: {key} -> {exc}", flush=True)

    final_objects = list_existing_objects(s3, bucket)
    total_r2_mb = sum(final_objects.values()) / 1048576
    print(
        f"SYNC_SUMMARY: found={len(media_items)} uploaded={uploaded} skipped={skipped} "
        f"failed={failed} r2_objects={len(final_objects)} r2_total_mb={total_r2_mb:.2f}",
        flush=True,
    )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
