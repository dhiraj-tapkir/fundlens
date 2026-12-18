"""Quick health check of the bronze NAV table."""
import os

import duckdb
from dotenv import load_dotenv

load_dotenv(".env")
con = duckdb.connect()
con.sql("install ducklake; install postgres; load ducklake; load postgres")
con.sql(f"""
    attach 'ducklake:postgres:{os.environ['NEON_DATABASE_URL']}' as lake
    (metadata_schema 'fundlens', read_only)
""")
con.sql("""
    select count(*) as rows,
           count(distinct scheme_code) as schemes,
           count(distinct nav_date) as days,
           count(distinct _dlt_load_id) as loads
    from lake.bronze.nav_history
""").show()
