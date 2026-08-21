import os
import csv
import time
from dotenv import load_dotenv
from arango import ArangoClient

# Load environment variables
load_dotenv("../.env")
URL = os.getenv("ARANGO_URL")
USER = os.getenv("ARANGO_USER")
PASSWORD = os.getenv("ARANGO_PASSWORD")
DB_NAME = os.getenv("ARANGO_DB_NAME", "_system")

DATA_FILE = "../pokec_subset.csv"
BATCH_SIZE = 5000

def setup_database(db):
    """Creates the graph, vertices, and edges if they do not exist."""
    if not db.has_graph('SocialGraph'):
        graph = db.create_graph('SocialGraph')
    else:
        graph = db.graph('SocialGraph')
        
    if not graph.has_vertex_collection('Users'):
        graph.create_vertex_collection('Users')
        
    if not graph.has_edge_definition('Follows'):
        graph.create_edge_definition(
            edge_collection='Follows',
            from_vertex_collections=['Users'],
            to_vertex_collections=['Users']
        )
    print("Database collections and graph ensured.")

def ingest_data():
    client = ArangoClient(hosts=URL)
    db = client.db(DB_NAME, username=USER, password=PASSWORD)
    
    setup_database(db)
    
    print("Starting data ingestion. This will take a few minutes...")
    start_time = time.time()
    
    relationships_processed = 0
    batch = []
    
    # 1. Upsert all unique nodes in the batch
    aql_nodes = """
    LET nodes = UNIQUE(FLATTEN(FOR row IN @batch RETURN [TO_STRING(row.source), TO_STRING(row.target)]))
    FOR n IN nodes
        UPSERT { _key: n } 
        INSERT { _key: n } 
        UPDATE {} IN Users
    """
    
    # 2. Insert the edges
    aql_edges = """
    FOR row IN @batch
        INSERT { _from: CONCAT('Users/', TO_STRING(row.source)), _to: CONCAT('Users/', TO_STRING(row.target)) } INTO Follows
    """
    
    with open(DATA_FILE, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            batch.append({"source": row['source'], "target": row['target']})
            if len(batch) >= BATCH_SIZE:
                # Execute nodes first, then edges
                db.aql.execute(aql_nodes, bind_vars={'batch': batch})
                db.aql.execute(aql_edges, bind_vars={'batch': batch})
                relationships_processed += len(batch)
                print(f"Loaded {relationships_processed} relationships...")
                batch = []
                
        # Load any remaining rows in the final batch
        if batch:
            db.aql.execute(aql_nodes, bind_vars={'batch': batch})
            db.aql.execute(aql_edges, bind_vars={'batch': batch})
            relationships_processed += len(batch)
            print(f"Loaded {relationships_processed} relationships...")

    end_time = time.time()
    total_time = end_time - start_time
    
    # Get exact counts
    node_count = db.collection('Users').count()
    
    # Print metrics
    print("\n--- Ingestion Metrics ---")
    print(f"Total Wall-Clock Time: {total_time:.2f} seconds")
    print(f"Total Nodes: {node_count}")
    print(f"Total Relationships: {relationships_processed}")
    print(f"Throughput (Nodes/sec): {node_count / total_time:.2f}")
    print(f"Throughput (Relationships/sec): {relationships_processed / total_time:.2f}")

if __name__ == "__main__":
    ingest_data()