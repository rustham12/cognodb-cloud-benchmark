import os
import csv
import time
from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load environment variables
load_dotenv()
URI = os.getenv("MEMGRAPH_URI")
USER = os.getenv("MEMGRAPH_USER")
PASSWORD = os.getenv("MEMGRAPH_PASSWORD")

DATA_FILE = "../pokec_subset.csv"
BATCH_SIZE = 5000  # Safe batch size for 256MB RAM

def create_constraints(driver):
    """Creates a unique constraint to ensure MERGE operations are fast."""
    with driver.session() as session:
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE")
        print("Ensured unique index on User(id).")

def load_batch(tx, batch):
    """Cypher query to batch-merge nodes and relationships."""
    query = """
    UNWIND $batch AS row
    MERGE (s:User {id: row.source})
    MERGE (t:User {id: row.target})
    MERGE (s)-[:FOLLOWS]->(t)
    """
    tx.run(query, batch=batch)

def ingest_data():
    driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
    create_constraints(driver)
    
    print("Starting data ingestion. This will take a few minutes...")
    start_time = time.time()
    
    relationships_processed = 0
    batch = []
    
    # Read the CSV and batch the requests
    with open(DATA_FILE, 'r') as f:
        reader = csv.DictReader(f)
        with driver.session() as session:
            for row in reader:
                batch.append({"source": row['source'], "target": row['target']})
                if len(batch) >= BATCH_SIZE:
                    session.execute_write(load_batch, batch)
                    relationships_processed += len(batch)
                    print(f"Loaded {relationships_processed} relationships...")
                    batch = []
            
            # Load any remaining rows
            if batch:
                session.execute_write(load_batch, batch)
                relationships_processed += len(batch)
                print(f"Loaded {relationships_processed} relationships...")

    end_time = time.time()
    total_time = end_time - start_time
    
    # Query the database for the exact number of unique nodes created
    with driver.session() as session:
        result = session.run("MATCH (n:User) RETURN count(n) AS node_count")
        node_count = result.single()["node_count"]

    # Print the exact metrics required for the README
    print("\n--- Ingestion Metrics ---")
    print(f"Total Wall-Clock Time: {total_time:.2f} seconds")
    print(f"Total Nodes: {node_count}")
    print(f"Total Relationships: {relationships_processed}")
    print(f"Throughput (Nodes/sec): {node_count / total_time:.2f}")
    print(f"Throughput (Relationships/sec): {relationships_processed / total_time:.2f}")
    
    driver.close()

if __name__ == "__main__":
    ingest_data()