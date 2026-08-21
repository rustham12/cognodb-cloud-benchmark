import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load secrets from .env
load_dotenv()
URI = os.getenv("COGNO_URI")
USER = os.getenv("COGNO_USER")
PASSWORD = os.getenv("COGNO_PASSWORD")

def test_connection():
    # Connect using the official Neo4j driver
    driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
    try:
        driver.verify_connectivity()
        print("Successfully connected to CognoDB Cloud!")
    except Exception as e:
        print(f"Connection failed: {e}")
    finally:
        driver.close()

if __name__ == "__main__":
    test_connection()
    