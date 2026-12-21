"""Copy every file under data/lake/ to s3://fundlens-lake/lake/, keeping relative paths."""
import os
from pathlib import Path

import boto3
from botocore.config import Config
from dotenv import load_dotenv

load_dotenv(".env")
s3 = boto3.client(
    "s3",
    endpoint_url=os.environ["AWS_ENDPOINT_URL_S3"],
    region_name=os.environ["AWS_REGION"],
    config=Config(s3={"addressing_style": "path"}),
)

root = Path("data/lake")
files = [p for p in root.rglob("*") if p.is_file()]
total_mb = sum(p.stat().st_size for p in files) / 1e6
print(f"uploading {len(files)} files, {total_mb:.0f} MB")

for i, path in enumerate(files, start=1):
    key = "lake/" + path.relative_to(root).as_posix()
    s3.upload_file(str(path), "fundlens-lake", key)
    print(f"[{i}/{len(files)}] {key}", flush=True)
