#!/usr/bin/env python3
"""Reusable Cloudflare R2 uploader for BURN-1 Systems media assets."""

from __future__ import annotations

import argparse
import mimetypes
import sys
from pathlib import Path
from typing import Dict

import boto3


DEFAULT_ENV_PATH = Path(__file__).resolve().parents[1] / ".env"
REQUIRED_ENV_KEYS = (
    "R2_ACCOUNT_ID",
    "R2_ACCESS_KEY_ID",
    "R2_SECRET_ACCESS_KEY",
    "R2_BUCKET",
    "R2_PUBLIC_URL",
)
CACHE_CONTROL_IMMUTABLE = "public, max-age=31536000, immutable"


def load_r2_env(env_path: Path) -> Dict[str, str]:
    """Load required R2 settings from a .env file without printing secrets."""
    if not env_path.is_file():
        raise FileNotFoundError(f"Missing .env file at {env_path}")

    config: Dict[str, str] = {}
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        config[key.strip()] = val.strip().strip('"').strip("'")

    missing = [key for key in REQUIRED_ENV_KEYS if not config.get(key)]
    if missing:
        raise ValueError(f"Missing required R2 keys in .env: {', '.join(missing)}")

    return config


def build_s3_client(config: Dict[str, str]):
    """Construct a boto3 S3 client pointed at Cloudflare R2."""
    endpoint = f"https://{config['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com"
    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=config["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=config["R2_SECRET_ACCESS_KEY"],
        region_name="auto",
    )


def upload_target(target: Path, prefix: str, env_path: Path) -> int:
    """Upload a single file or directory tree to Cloudflare R2."""
    config = load_r2_env(env_path)
    client = build_s3_client(config)
    bucket = config["R2_BUCKET"]
    public_base = config["R2_PUBLIC_URL"].rstrip("/")
    clean_prefix = prefix.strip("/")

    if target.is_file():
        files = [target]
        base_dir = target.parent
    elif target.is_dir():
        files = sorted(p for p in target.rglob("*") if p.is_file())
        base_dir = target
    else:
        raise FileNotFoundError(f"Target path does not exist: {target}")

    if not files:
        print(f"No files found under {target}", file=sys.stderr)
        return 1

    for file_path in files:
        rel_path = file_path.relative_to(base_dir).as_posix()
        key = f"{clean_prefix}/{rel_path}" if clean_prefix else rel_path
        content_type, _ = mimetypes.guess_type(str(file_path))
        extra_args = {"CacheControl": CACHE_CONTROL_IMMUTABLE}
        if content_type:
            extra_args["ContentType"] = content_type

        client.upload_file(str(file_path), bucket, key, ExtraArgs=extra_args)
        size_bytes = file_path.stat().st_size
        print(f"UPLOADED {key} ({size_bytes} bytes) -> {public_base}/{key}")

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Upload media files or directories to Cloudflare R2."
    )
    parser.add_argument("target", type=Path, help="Local media file or directory")
    parser.add_argument(
        "--prefix",
        default="assets/sizzlean",
        help="Destination R2 key prefix (default: assets/sizzlean)",
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        default=DEFAULT_ENV_PATH,
        help="Path to .env file with R2 credentials",
    )
    args = parser.parse_args()
    return upload_target(args.target, args.prefix, args.env_file)


if __name__ == "__main__":
    raise SystemExit(main())
