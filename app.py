from flask import Flask, request, jsonify, send_from_directory
import json
import urllib.request
import urllib.error

app = Flask(__name__)

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
MODEL = "llama3.2:3b"


@app.route("/")
def home():
    return send_from_directory(".", "index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    messages = data.get("messages", [])

    if not isinstance(messages, list) or not messages:
        return jsonify({"reply": "Please type a message!"}), 400

    safe_messages = []

    for item in messages[-20:]:
        if not isinstance(item, dict):
            continue

        role = item.get("role")
        content = item.get("content")

        if role in ("user", "assistant") and isinstance(content, str):
            safe_messages.append({
                "role": role,
                "content": content[:4000]
            })

    if not safe_messages or safe_messages[-1]["role"] != "user":
        return jsonify({"reply": "Please send a valid message."}), 400

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are SUPER BLOOM PLANE AI HELPER. "
                    "Be friendly, professional, helpful, and accurate."
                )
            },
            *safe_messages
        ],
        "stream": False
    }

    try:
        body = json.dumps(payload).encode("utf-8")

        req = urllib.request.Request(
            OLLAMA_URL,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urllib.request.urlopen(req, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))

        reply = result.get("message", {}).get("content", "")

        return jsonify({
            "reply": reply or "The AI returned an empty response."
        })

    except urllib.error.URLError:
        return jsonify({
            "reply": "Cannot connect to Ollama. Check that Ollama is running."
        }), 503

    except Exception as error:
        print("AI ERROR:", error)
        return jsonify({
            "reply": "Something went wrong while generating the response."
        }), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=False)