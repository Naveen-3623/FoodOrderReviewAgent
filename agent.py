from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import requests
import json
import os

load_dotenv()

app = Flask(__name__)
CORS(app)

GROQ_API_KEY      = os.getenv("GROQ_API_KEY")
TWILIO_SID        = os.getenv("TWILIO_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_FROM       = os.getenv("TWILIO_FROM")
OWNER_WHATSAPP    = os.getenv("OWNER_WHATSAPP")


def analyze_review(name, rating, category, review_text):
    prompt = f"""You are a customer support manager for a restaurant.
Analyze this review. Respond in JSON only (no markdown, no backticks):

Customer : {name}
Rating   : {rating}/5
Category : {category}
Review   : "{review_text}"

Return this exact JSON:
{{
  "is_negative": true,
  "sentiment_score": 3,
  "issue_summary": "one line summary",
  "reply": "warm professional reply under 80 words",
  "improvement_tip": "one practical tip for the owner"
}}"""

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3
    }

    resp = requests.post(url, headers=headers, json=payload)
    data = resp.json()

    raw = data["choices"][0]["message"]["content"]
    raw = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(raw)


def send_whatsapp(name, rating, category, review_text, analysis):
    from twilio.rest import Client
    client = Client(TWILIO_SID, TWILIO_AUTH_TOKEN)
    stars = "⭐" * int(rating)
    message = f"""🚨 *New Negative Review!*

👤 *Customer:* {name}
{stars} *Rating:* {rating}/5
🏷️ *Category:* {category}
📝 *Summary:* {analysis['issue_summary']}

💬 *Review:*
_{review_text[:200]}_

✅ *Suggested Reply:*
"{analysis['reply']}"

💡 *Tip:* {analysis['improvement_tip']}"""

    client.messages.create(from_=TWILIO_FROM, body=message, to=OWNER_WHATSAPP)
    print("  WhatsApp alert sent!")


@app.route('/submit', methods=['POST'])
def submit():
    data = request.json
    name = data.get('name', 'Anonymous')
    rating = int(data.get('rating', 5))
    category = data.get('category', 'Other')
    review = data.get('review', '')

    print(f"\n New review from {name} ({rating} stars)")
    print(f" Category : {category}")
    print(f" Review   : {review[:80]}")

    try:
        analysis = analyze_review(name, rating, category, review)
        print(f" Sentiment: {analysis['sentiment_score']}/10")

        if rating <= 3 and analysis.get('is_negative'):
            send_whatsapp(name, rating, category, review, analysis)
        else:
            print(" Positive review - no alert needed")

        return jsonify({"status": "ok"})

    except Exception as e:
        print(f" Error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


if __name__ == '__main__':
    print("=" * 45)
    print("  Review Agent Started!")
    print("  Open form.html in browser")
    print("  Server: http://localhost:5000")
    print("=" * 45)
    app.run(debug=True, port=5000)
