import os
import requests
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("LLM_API_KEY")
print("Key starts with:", (key or "")[:6])

r = requests.get(
    "https://api.groq.com/openai/v1/models",
    headers={"Authorization": f"Bearer {key}"},
    timeout=30,
)
print("HTTP status:", r.status_code)
if r.status_code == 200:
    for m in r.json()["data"]:
        print(m["id"])
else:
    print(r.text)