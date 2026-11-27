import json
import urllib.request
import os

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")

def request(url, data):
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(req, timeout=180) as response:
        return json.load(response)

def ask(question):
    embedding = request(
        OLLAMA_URL + "/api/embeddings",
        {
            "model": "nomic-embed-text",
            "prompt": "search_query: " + question
        }
    )["embedding"]

    results = request(
        QDRANT_URL + "/collections/documents/points/search",
        {
            "vector": embedding,
            "limit": 1,
            "with_payload": True
        }
    )["result"]

    if not results:
        return "No documents found."

    document = results[0]["payload"]

    prompt = f"""Use the information below to answer the question in one short sentence.

Information: {document['text']}
Question: {question}
Answer:"""

    answer = request(
        OLLAMA_URL + "/api/generate",
        {
            "model": "llama3.2:1b",
            "prompt": prompt,
            "stream": False,
"options": {
    "temperature": 0,
    "num_ctx": 2048
}
        }
    )

    return answer["response"].strip() + "\nSource: " + document["source"]

if __name__ == "__main__":
    question = input("Enter your question: ")
    print(ask(question))
