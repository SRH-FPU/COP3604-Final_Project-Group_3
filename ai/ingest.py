import json
import urllib.request
import os
import uuid
from pathlib import Path

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")

DOCUMENTS = Path(__file__).resolve().parent / "documents"

def request(url, data=None, method="POST"):
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Content-Type": "application/json"},
        method=method
    )

    with urllib.request.urlopen(req, timeout=120) as response:
        return json.load(response)

# Create the collection if it does not exist
collections = request(
    QDRANT_URL + "/collections",
    method="GET"
)["result"]["collections"]

if not any(c["name"] == "documents" for c in collections):
    request(
        QDRANT_URL + "/collections/documents",
        {"vectors": {"size": 768, "distance": "Cosine"}},
        "PUT"
    )

# Read and store each document
count = 0

for file in sorted(DOCUMENTS.glob("*.txt")):
    text = file.read_text().strip()

    if not text:
        continue

    embedding = request(
        OLLAMA_URL + "/api/embeddings",
        {
            "model": "nomic-embed-text",
            "prompt": "search_document: " + text
        }
    )["embedding"]

    document_id = str(uuid.uuid5(uuid.NAMESPACE_URL, file.name))

    request(
        QDRANT_URL + "/collections/documents/points?wait=true",
        {
            "points": [{
                "id": document_id,
                "vector": embedding,
                "payload": {
                    "text": text,
                    "source": file.name
                }
            }]
        },
        "PUT"
    )

    count += 1
    print("Stored:", file.name)

print("Total documents processed:", count)
