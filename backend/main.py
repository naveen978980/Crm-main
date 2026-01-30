import json
import requests
import os
from datetime import datetime

API_URL = "https://router.huggingface.co/v1/chat/completions"
MODEL = "meta-llama/Meta-Llama-3-8B-Instruct"

HF_TOKEN = os.getenv('HF_TOKEN', '')  # Set your Hugging Face token in environment variable

HEADERS = {
    "Authorization": f"Bearer {HF_TOKEN}",
    "Content-Type": "application/json"
}
def call_llama(prompt: str) -> str:
    body = {
        "model": MODEL,
        "temperature": 0.3, 
        "max_tokens": 300,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a CRM assistant writing like a real human agent. "
                    "Your language should sound natural, professional, and realistic. "
                    "Do NOT sound robotic or like keywords. "
                    "Still be concise."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
    }

    response = requests.post(
        API_URL,
        headers=HEADERS,
        json=body,
        timeout=60
    )

    if not response.ok:
        raise RuntimeError(
            f"Hugging Face API error {response.status_code}: {response.text}"
        )

    return response.json()["choices"][0]["message"]["content"].strip()

def analyze_email(role: str, body: str) -> dict:
    prompt = f"""
Analyze the CRM email below and respond like a human support agent.

Role: {role}

Return STRICT JSON in this format:
{{
  "sentiment": "Positive | Negative | Neutral",
  "action": "short natural phrase describing what the customer wants",
  "outcome": "short natural phrase describing what the agent/team is doing"
}}

Guidelines:
- Use short, human-sounding phrases
- No keywords-only output
- No explanations
- Keep it realistic (as if written by a support team lead)

Email:
{body}
"""
    raw = call_llama(prompt)

    start = raw.find("{")
    end = raw.rfind("}") + 1
    return json.loads(raw[start:end])

# ============================================================
# Load CRM email data
# ============================================================
with open("hi.json", "r", encoding="utf-8") as f:
    data = json.load(f)

messages = []

for msg in data["customer"]["messages"]:
    messages.append({
        "role": "customer",
        "email": data["customer"]["email"],
        "body": msg["body"],
        "timestamp": msg["timestamp"]
    })

for collab in data["collaborators"]:
    for msg in collab["messages"]:
        messages.append({
            "role": "collaborator",
            "email": collab["email"],
            "body": msg["body"],
            "timestamp": msg["timestamp"]
        })

messages.sort(
    key=lambda x: datetime.fromisoformat(x["timestamp"].replace("Z", ""))
)

# ============================================================
# Execute CRM Job
# ============================================================
print("\n===== CRM EMAIL TIMELINE (HUMAN-STYLE LLaMA-3) =====\n")

for msg in messages:
    analysis = analyze_email(msg["role"], msg["body"])

    print(f"{msg['timestamp']} | {msg['role'].upper()}")
    print(f"From      : {msg['email']}")
    print(f"Sentiment : {analysis['sentiment']}")

    if msg["role"] == "customer":
        print(f"Action    : {analysis['action']}")
    else:
        print(f"Outcome   : {analysis['outcome']}")

    print("-" * 60)
