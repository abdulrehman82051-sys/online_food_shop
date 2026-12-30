# Backend. food_agent.py aur index.html isi folder mein rakhein.
#   pip install anthropic flask
#   ANTHROPIC_API_KEY set karein, phir: python app.py
#   Browser mein kholein: http://127.0.0.1:5000
# Yeh local demo hai: ek waqt mein ek hi customer (cart sab ke liye ek hai).
import anthropic
from flask import Flask, jsonify, request, send_file

import food_agent as agent

# Flask alag threads use karta hai, aur server single-thread chal raha hai
agent.db.close()
agent.db = agent.sqlite3.connect("orders.db", check_same_thread=False)

app = Flask(__name__)
client = anthropic.Anthropic()
messages = []


def ask(text):
    messages.append({"role": "user", "content": text})
    answers = []
    while True:
        reply = client.messages.create(model="claude-sonnet-5-6", max_tokens=2000,
                                       system=agent.SYSTEM, tools=agent.TOOLS, messages=messages)
        messages.append({"role": "assistant", "content": reply.content})
        answers += [b.text for b in reply.content if b.type == "text"]
        if reply.stop_reason != "tool_use":
            return "\n".join(answers)
        results = [{"type": "tool_result", "tool_use_id": b.id,
                    "content": agent.FUNCTIONS[b.name](**b.input)}
                   for b in reply.content if b.type == "tool_use"]
        messages.append({"role": "user", "content": results})


@app.get("/")
def home():
    return send_file("index.html")


@app.post("/chat")
def chat():
    text = str((request.get_json(silent=True) or {}).get("message", "")).strip()
    if not text:
        return jsonify(error="Message khali hai."), 400
    start = len(messages)
    try:
        answer = ask(text)
    except Exception:
        app.logger.exception("Agent error")
        del messages[start:]
        answer = "Masla aa gaya. Cart check karein aur dobara koshish karein."
    return jsonify(reply=answer, cart=agent.cart, total=agent.total())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, threaded=False)
