import os
import socket
import sys
from flask import Flask, request, render_template, jsonify

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../ai"))

from rag import ask
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
metrics = PrometheusMetrics(app, buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 20, 30, 60, 120, 180, 240, 300))

@app.route("/")
def home():
    return render_template("index.html", hostname=socket.gethostname())

@app.route("/health")
def health():
    return jsonify({"status": "healthy"})

@app.route("/ask", methods=["POST"])
def question():
    data = request.get_json(silent=True) or {}
    text = data.get("question", "").strip()

    if not text:
        return jsonify({"error": "Enter a question"}), 400

    try:
        answer = ask(text)
        return jsonify({
            "answer": answer,
            "server": socket.gethostname()
        })
    except Exception:
        return jsonify({"error": "AI service unavailable"}), 503

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
