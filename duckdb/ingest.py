import os
import time
import pandas as pd
import duckdb

DATA_FILE = "../pokec_subset.csv"
DB_FILE = "./benchmark.duckdb"

def ingest_data():
    print("=== 1. DATA LOADING & INGESTION (DUCKDB) ===")
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)

    start_time = time.time()
    con = duckdb.connect(DB_FILE)

    # Load CSV directly into a DuckDB table using ultra-fast native CSV reader
    con.execute(f"""
        CREATE TABLE edges AS 
        SELECT CAST(source AS VARCHAR) AS source, CAST(target AS VARCHAR) AS target 
        FROM read_csv_auto('{DATA_FILE}')
    """)

    # Extract unique nodes
    con.execute("""
        CREATE TABLE users AS 
        SELECT DISTINCT id FROM (
            SELECT source AS id FROM edges
            UNION
            SELECT target AS id FROM edges
        )
    """)

    total_time = time.time() - start_time
    
    node_count = con.execute("SELECT count(*) FROM users").fetchone()[0]
    edge_count = con.execute("SELECT count(*) FROM edges").fetchone()[0]

    print(f"Total Wall-Clock Time: {total_time:.2f} seconds")
    print(f"Total Nodes: {node_count}")
    print(f"Total Relationships: {edge_count}")
    con.close()

if __name__ == "__main__":
    ingest_data()