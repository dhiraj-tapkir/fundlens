"""One place that knows how to open the FundLens lake (catalog in Neon, data in the bucket)."""
import os

import duckdb
from dotenv import load_dotenv


def connect(read_only=True):
    load_dotenv(".env")
    env = os.environ
    con = duckdb.connect()
    con.sql("install ducklake; install postgres; install httpfs")
    con.sql("load ducklake; load postgres; load httpfs")
    con.sql(f"""
        create secret neon_storage (
            type s3,
            key_id '{env["AWS_ACCESS_KEY_ID"]}',
            secret '{env["AWS_SECRET_ACCESS_KEY"]}',
            region '{env["AWS_REGION"]}',
            endpoint '{env["AWS_ENDPOINT_URL_S3"].removeprefix("https://")}',
            url_style 'path'
        )
    """)
    mode = ", read_only" if read_only else ""
    con.sql(f"attach 'ducklake:postgres:{env['NEON_DATABASE_URL']}' as lake (metadata_schema 'fundlens'{mode})")
    return con
