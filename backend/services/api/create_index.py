import os
from qdrant_client import QdrantClient
from dotenv import load_dotenv

load_dotenv(".env")
qdrant_client = QdrantClient(url=os.getenv("QDRANT_HOST"), api_key=os.getenv("QDRANT_API_KEY"))

try:
    qdrant_client.create_payload_index(
        collection_name="faces_collection",
        field_name="space_id",
        field_schema="keyword"
    )
    print("Successfully created index!")
except Exception as e:
    print("Error:", str(e))
