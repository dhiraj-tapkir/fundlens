"""Write a tiny Parquet file to the Neon bucket and read it back."""
import os

import duckdb
from dotenv import load_dotenv

load_dotenv(".env")
endpoint = os.environ["AWS_ENDPOINT_URL_S3"].removeprefix("https://")

con = duckdb.connect()
con.sql("install httpfs; load httpfs")
con.sql(f"""
    create secret neon_storage (
        type s3,
        key_id '{os.environ["AWS_ACCESS_KEY_ID"]}',
        secret '{os.environ["AWS_SECRET_ACCESS_KEY"]}',
        region '{os.environ["AWS_REGION"]}',
        endpoint '{endpoint}',
        url_style 'path'
    )
""")

path = "s3://fundlens-lake/smoke/hello.parquet"
con.sql(f"copy (select 'hello from fundlens' as msg, now() as at) to '{path}'")
print("read back:", con.sql(f"select msg from '{path}'").fetchall())
print("listing:", con.sql("select file from glob('s3://fundlens-lake/smoke/*')").fetchall())
