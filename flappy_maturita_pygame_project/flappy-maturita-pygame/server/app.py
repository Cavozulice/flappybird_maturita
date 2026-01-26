from flask import Flask, request, jsonify, send_from_directory
from pathlib import Path
from db import init_db, insert_score, top_scores

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = (BASE_DIR.parent / "web").resolve()

app = Flask(__name__, static_folder=str(WEB_DIR), static_url_path="")

@app.before_first_request
def _init():
    init_db()

@app.get("/")
def index():
    return send_from_directory(str(WEB_DIR), "index.html")

@app.get("/api/health")
def health():
    return jsonify({"ok": True})

@app.get("/api/scores")
def get_scores():
    difficulty = request.args.get("difficulty", "normal").strip().lower()
    limit = int(request.args.get("limit", "10"))
    if difficulty not in {"easy","normal","hard","insane"}:
        return jsonify({"error": "Invalid difficulty"}), 400
    limit = max(1, min(limit, 50))
    return jsonify({"difficulty": difficulty, "items": top_scores(difficulty, limit)})

@app.post("/api/scores")
def post_score():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    difficulty = str(data.get("difficulty", "normal")).strip().lower()
    score = data.get("score", 0)

    if not name or len(name) > 20:
        return jsonify({"error": "Name must be 1-20 chars"}), 400
    if difficulty not in {"easy","normal","hard","insane"}:
        return jsonify({"error": "Invalid difficulty"}), 400
    try:
        score = int(score)
    except Exception:
        return jsonify({"error": "Score must be integer"}), 400
    if score < 0 or score > 999999:
        return jsonify({"error": "Score out of range"}), 400

    new_id = insert_score(name, difficulty, score)
    return jsonify({"ok": True, "id": new_id})

@app.get("/<path:path>")
def static_proxy(path):
    return send_from_directory(str(WEB_DIR), path)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
