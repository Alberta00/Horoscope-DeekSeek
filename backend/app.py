from pathlib import Path
import os, requests, traceback
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).with_name(".env"))

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

API_KEY = os.getenv("DEEPSEEK_API_KEY")      
BASE_URL = "https://api.deepseek.com"        

@app.get("/health")
def health():
    return jsonify({"ok": True})

@app.get("/env")
def env():
    return jsonify({"has_api_key": bool(API_KEY), "base_url": BASE_URL})

@app.get("/chat/test")
def chat_test():
    return jsonify({"answer": "ทดสอบผ่าน GET แล้วนะ 🎉"})

@app.post("/chat")
def chat():
    try:
        if not API_KEY:
            return jsonify({"error": "DEEPSEEK_API_KEY is missing"}), 500

        body = request.get_json(silent=True) or {}
        user_msg = (body.get("message") or "").strip()
        if not user_msg:
            return jsonify({"error": "Missing 'message' in JSON body"}), 400
        

        payload = {
            "model": "deepseek-chat",  
            "messages": [
                {"role": "system", "content": "คุณคือหมอดูภาษาไทย ตอบสั้น กระชับ สนุก มีอีโมจิ"},
                {"role": "user", "content": user_msg}
            ],
            "temperature": 0.7,
            "stream": False
        }

        resp = requests.post(
            f"{BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json",
                "Accept": "application/json"
            },
            json=payload,
            timeout=30
        )

        if resp.status_code >= 400:
            try:
                err = resp.json()
            except Exception:
                err = {"raw": resp.text}
            return jsonify({"error": "Upstream AI error", "status": resp.status_code, "details": err}), 502

        data = resp.json()
        content = (
            data.get("choices", [{}])[0]
                .get("message", {})
                .get("content")
        )
        if not content:
            return jsonify({"error": "No content in AI response", "raw": data}), 502

        return jsonify({"answer": content})

    except requests.Timeout:
        return jsonify({"error": "Upstream timeout"}), 504
    except Exception as e:
        return jsonify({"error": "Server exception", "details": str(e), "trace": traceback.format_exc()}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
