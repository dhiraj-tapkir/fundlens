from ingestion.lake import connect

con = connect()
con.sql("""
    select count(*) as rows,
           count(distinct _dlt_load_id) as loads
    from lake.bronze.nav_history
""").show()
