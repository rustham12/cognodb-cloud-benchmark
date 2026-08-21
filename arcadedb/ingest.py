import os
import time
import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()
URL = os.getenv("ARCADE_URL", "http://localhost:2480")
DB = os.getenv("ARCADE_DB", "cognodb_benchmark")
USER = os.getenv("ARCADE_USER", "root")
PWD = os.getenv("ARCADE_PASSWORD", "benchpassword")

session = requests.Session()
session.auth = (USER, PWD)

def arcade_query(command, language="cypher"):
    res = session.post(
        f"{URL}/api/v1/command/{DB}",
        json={"language": language, "command": command}
    )
    return res.json()

def ingest_data():
    print("=== 1. DATA LOADING & INGESTION (ARCADEDB) ===")
    DATA_FILE = "../pokec_subset.csv"
    
    # 1. Initialize database and schema
    session.post(f"{URL}/api/v1/server?command=create database {DB}")
    try:
        arcade_query("CREATE VERTEX TYPE User IF NOT EXISTS", language="sql")
        arcade_query("CREATE EDGE TYPE Follows IF NOT EXISTS", language="sql")
        arcade_query("CREATE PROPERTY User.id IF NOT EXISTS STRING", language="sql")
        arcade_query("CREATE INDEX ON User (id) UNIQUE IF NOT EXISTS", language="sql")
    except Exception:
        pass

    edges_df = pd.read_csv(DATA_FILE)
    unique_nodes = pd.concat([edges_df['source'], edges_df['target']]).unique()
    print(f"Loaded {len(unique_nodes)} unique nodes and {len(edges_df)} relationships.")

    print("Starting batched ingestion into ArcadeDB...")
    start_time = time.time()

    # 2. Batch insert nodes
    nodes_list = [str(n) for n in unique_nodes]
    node_batch_size = 500
    for i in range(0, len(nodes_list), node_batch_size):
        chunk = nodes_list[i:i+node_batch_size]
        nodes_str = ", ".join([f"('{node}')" for node in chunk])
        arcade_query(f"UNWIND [{nodes_str}] AS id MERGE (u:User {{id: id}})")

    print("Nodes loaded. Batch inserting edges...")

    # 3. Batch insert edges using UNWIND
    edge_batch_size = 500
    edges_processed = 0
    records = edges_df.to_dict('records')
    
    for i in range(0, len(records), edge_batch_size):
        chunk = records[i:i+edge_batch_size]
        pairs = ", ".join([f"['{r['source']}', '{r['target']}']" for r in chunk])
        arcade_query(f"""
            UNWIND [{pairs}] AS pair
            MATCH (a:User {{id: pair[0]}}), (b:User {{id: pair[1]}})
            CREATE (a)-[:Follows]->(b)
        """)
        edges_processed += len(chunk)
        if edges_processed % 10000 == 0:
            print(f"Processed {edges_processed}/{len(records)} relationships...")

    end_time = time.time()
    total_time = end_time - start_time
    
    print("\n--- Ingestion Metrics ---")
    print(f"Total Wall-Clock Time: {total_time:.2f} seconds")
    print(f"Total Relationships Processed: {edges_processed}")
    print(f"Throughput (Relationships/sec): {edges_processed / total_time:.2f}")

if __name__ == "__main__":
    ingest_data()