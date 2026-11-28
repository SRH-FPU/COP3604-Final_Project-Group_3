import json
import urllib.request
import urllib.error
import http.client
import os
import time

try:
    from prometheus_client import Histogram, Counter

    AI_TTFT = Histogram("ai_first_token_seconds", "Time to first AI token")
    AI_DURATION = Histogram("ai_generation_seconds", "AI generation duration",
                            buckets=(1, 2, 5, 10, 20, 30, 60, 120, 180, 240))
    AI_SPEED = Histogram("ai_tokens_per_second", "AI generation speed",
                         buckets=(1, 2, 3, 5, 10, 20, 50))
    AI_REQUESTS = Counter("ai_generation_requests", "AI generation requests")
    AI_ERRORS = Counter("ai_generation_errors", "AI generation errors")
except ImportError:
    AI_TTFT = AI_DURATION = AI_SPEED = AI_REQUESTS = AI_ERRORS = None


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

def ask_once(question):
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

    data = {
        "model": "llama3.2:1b",
        "prompt": prompt,
        "stream": True,
        "options": {
            "temperature": 0,
            "num_ctx": 2048,
            "num_predict": 64
        }
    }

    req = urllib.request.Request(
        OLLAMA_URL + "/api/generate",
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"}
    )

    started = time.monotonic()
    tokens = []
    completed = False

    if AI_REQUESTS is not None:
        AI_REQUESTS.inc()

    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            for line in response:
                chunk = json.loads(line)

                if chunk.get("error"):
                    raise RuntimeError(chunk["error"])

                token = chunk.get("response", "")

                if token:
                    if not tokens and AI_TTFT is not None:
                        AI_TTFT.observe(time.monotonic() - started)
                    tokens.append(token)

                if chunk.get("done"):
                    completed = True
                    duration = chunk.get("eval_duration", 0)

                    if duration and AI_SPEED is not None:
                        AI_SPEED.observe(
                            chunk.get("eval_count", 0) / (duration / 1e9)
                        )

        if not completed:
            raise RuntimeError("Incomplete AI response")

    except Exception:
        if AI_ERRORS is not None:
            AI_ERRORS.inc()
        raise

    finally:
        if AI_DURATION is not None:
            AI_DURATION.observe(time.monotonic() - started)

    return "".join(tokens).strip() + "\nSource: " + document["source"]



def ask(question):
    for attempt in range(2):
        try:
            return ask_once(question)
        except (urllib.error.URLError, ConnectionError,
                TimeoutError, http.client.HTTPException,
                RuntimeError) as error:
            if isinstance(error, urllib.error.HTTPError):
                if error.code not in (502, 503, 504):
                    raise
            if attempt == 1:
                raise
            print("Temporary AI failure. Retrying in 6 seconds.", flush=True)
            time.sleep(6)

if __name__ == "__main__":
    question = input("Enter your question: ")
    print(ask(question))
