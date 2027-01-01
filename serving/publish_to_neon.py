"""Copy small, dashboard-ready tables from the local warehouse into Neon Postgres."""
import os

import duckdb
from dotenv import load_dotenv

TABLES = {
    "dim_scheme": "select scheme_code, scheme_name, plan_type, option_type, scheme_type, category, asset_class, amc from warehouse.main.int_scheme",
    "cost_gap": "select * from warehouse.main.mart_plan_cost_gap",
    "category_ranks": "select * from warehouse.main.mart_category_ranks",
    "rank_persistence": "select * from warehouse.main.mart_rank_persistence",
    "risk_latest": """select * from warehouse.main.mart_rolling_risk
                      qualify row_number() over (partition by scheme_code order by nav_date desc) = 1""",
}


def main():
    load_dotenv(".env")
    con = duckdb.connect()
    con.sql("attach 'data/warehouse.duckdb' as warehouse (read_only)")
    con.sql("install postgres; load postgres")
    con.sql(f"attach '{os.environ['NEON_DATABASE_URL']}' as neon (type postgres)")
    con.sql("call postgres_execute('neon', 'create schema if not exists serving')")

    for name, query in TABLES.items():
        con.sql(f"drop table if exists neon.serving.{name}")
        con.sql(f"create table neon.serving.{name} as {query}")
        rows = con.sql(f"select count(*) from neon.serving.{name}").fetchall()[0][0]
        print(f"serving.{name}: {rows} rows")

    size = con.sql("select * from postgres_query('neon', 'select pg_size_pretty(pg_database_size(current_database()))')")
    print("neon database size:", size.fetchall()[0][0])


if __name__ == "__main__":
    main()
