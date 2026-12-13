import os
import logging
import requests

from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)

# ==========================================
# SUPER BLOOM CONFIGURATION
# ==========================================

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://127.0.0.1:11434/api/chat"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "llama3.2:3b"
)

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():
    return send_from_directory(".", "index.html")


# ==========================================
# HEALTH CHECK
# ==========================================

@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "application": "SUPER BLOOM"
    })


# ==========================================
# CHAT ENDPOINT
# ==========================================

@app.route("/chat", methods=["POST"])
def chat():

    try:
        data = request.get_json(silent=True) or {}

        messages = data.get("messages", [])
        provider = data.get("provider", "local")

        if not isinstance(messages, list) or not messages:
            return jsonify({
                "error": "No messages provided."
            }), 400

        for message in messages:
            if not isinstance(message, dict):
                return jsonify({"error": "Invalid message."}), 400

            if message.get("role") not in (
                "user", "assistant", "system"
            ):
                return jsonify({"error": "Invalid message role."}), 400

            if not isinstance(message.get("content"), str):
                return jsonify({"error": "Invalid message content."}), 400

        # ======================================
        # LOCAL OLLAMA
        # ======================================

        if provider == "local":

            response = requests.post(
                OLLAMA_URL,
                json={
                    "model": OLLAMA_MODEL,
                    "messages": messages,
                    "stream": False
                },
                timeout=120
            )

            response.raise_for_status()

            result = response.json()

            reply = result.get(
                "message", {}
            ).get("content", "")

            if not reply:
                return jsonify({
                    "error": "Ollama returned an empty response."
                }), 502

            return jsonify({
                "reply": reply,
                "provider": "local"
            })

        # ======================================
        # OPENROUTER
        # ======================================

        elif provider == "openrouter":

            api_key = os.getenv("OPENROUTER_API_KEY")
            model = os.getenv("OPENROUTER_MODEL")

            if not api_key or not model:
                return jsonify({
                    "error": "OpenRouter server configuration is missing."
                }), 503

            response = requests.post(
                OPENROUTER_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "X-Title": "SUPER BLOOM"
                },
                json={
                    "model": model,
                    "messages": messages
                },
                timeout=120
            )

            response.raise_for_status()

            result = response.json()

            reply = result["choices"][0]["message"]["content"]

            if not isinstance(reply, str) or not reply:
                return jsonify({
                    "error": "OpenRouter returned an empty response."
                }), 502

            return jsonify({
                "reply": reply,
                "provider": "openrouter"
            })

        return jsonify({
            "error": "Unknown AI provider."
        }), 400

    except requests.exceptions.ConnectionError:

        return jsonify({
            "error": "Could not connect to the selected AI provider."
        }), 503

    except requests.exceptions.Timeout:

        return jsonify({
            "error": "The AI request timed out."
        }), 504

    except requests.exceptions.HTTPError:

        logging.exception("AI provider HTTP error")

        return jsonify({
            "error": "The AI provider returned an HTTP error."
        }), 502

    except Exception:

        logging.exception("SUPER BLOOM error")

        return jsonify({
            "error": "An unexpected server error occurred."
        }), 500
