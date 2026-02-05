import hashlib
import base64
import json
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# --- [ТВОИ КЛЮЧИ] ---
OPENAI_API_KEY = ""
MERCHANT_ID = "ТВОЙ_MERCHANT_ID_ОТ_CRYPTOMUS"
API_KEY_CRYPTOMUS = "ТВОЙ_PAYMENT_KEY_ОТ_CRYPTOMUS"

# --- [ФУНКЦИЯ ОБРАЩЕНИЯ К CHATGPT] ---
def ask_chatgpt(user_message):
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "gpt-4o", # Или "gpt-3.5-turbo"
        "messages": [
            {"role": "system", "content": "Ты — профессиональный учитель математики. Решай задачи пошагово и используй LaTeX для формул."},
            {"role": "user", "content": user_message}
        ]
    }
    try:
        response = requests.post(url, headers=headers, json=data)
        res_json = response.json()
        return res_json['choices'][0]['message']['content']
    except Exception as e:
        return f"Ошибка при запросе к нейронке: {e}"

# --- [ФУНКЦИЯ CRYPTOMUS] ---
def create_cryptomus_invoice(amount_usd):
    url = "https://api.cryptomus.com/v1/payment"
    order_id = f"order_{int(hashlib.md5(str(amount_usd).encode()).hexdigest()[:6], 16)}"
    data = {
        "amount": str(amount_usd),
        "currency": "USD",
        "order_id": order_id,
        "url_return": "http://localhost:8000"
    }
    json_data = json.dumps(data, separators=(',', ':'))
    sign = hashlib.md5(base64.b64encode(json_data.encode()).decode() + API_KEY_CRYPTOMUS).hexdigest()
    headers = {"merchant": MERCHANT_ID, "sign": sign, "Content-Type": "application/json"}
    
    response = requests.post(url, headers=headers, data=json_data)
    return response.json()

# --- [РОУТЫ] ---

@app.route('/ask', methods=['POST'])
def ask():
    user_query = request.json.get('query')
    if not user_query:
        return jsonify({"answer": "Пустой запрос"}), 400
    
    # ВЫЗЫВАЕМ НАСТОЯЩИЙ CHATGPT
    gpt_answer = ask_chatgpt(user_query)
    return jsonify({"answer": gpt_answer})

@app.route('/create-payment', methods=['POST'])
def handle_payment():
    result = create_cryptomus_invoice(5.00)
    if result and result.get('result'):
        return jsonify({"url": result['result']['url']})
    return jsonify({"error": "Ошибка оплаты"}), 400

if __name__ == "__main__":
    app.run(port=8000, debug=True)