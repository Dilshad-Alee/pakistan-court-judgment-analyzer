# Diagnostic script: test Azure OpenAI endpoint directly.
# Run from: C:/Users/HP/Documents/legal-ai-judgment-analyzer/
# Command:  python test_azure.py

import httpx
import json
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY    = os.getenv("AZURE_OPENAI_API_KEY", "")
ENDPOINT   = os.getenv("AZURE_OPENAI_ENDPOINT", "").rstrip("/")
DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-5.1-chat")
API_VER    = os.getenv("AZURE_OPENAI_API_VERSION", "2025-04-01-preview")

URL = f"{ENDPOINT}/openai/deployments/{DEPLOYMENT}/chat/completions?api-version={API_VER}"

print("=" * 60)
print(f"  Endpoint  : {ENDPOINT}")
print(f"  Deployment: {DEPLOYMENT}")
print(f"  API Ver   : {API_VER}")
print(f"  URL       : {URL}")
print(f"  Key set?  : {'YES (' + API_KEY[:6] + '...)' if API_KEY else 'NO — MISSING!'}")
print("=" * 60)

# Minimal payload — NO temperature, using max_completion_tokens
payload = {
    "messages": [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user",   "content": "Reply with exactly: OK"},
    ],
    "max_completion_tokens": 10,
}

headers = {
    "api-key": API_KEY,
    "Content-Type": "application/json",
}

print("\n[1] Sending minimal test request (no temperature, max_completion_tokens)...")
try:
    with httpx.Client(timeout=30) as client:
        r = client.post(URL, headers=headers, json=payload)
    
    print(f"\n    HTTP Status: {r.status_code}")
    print(f"\n    Response body:")
    try:
        print(json.dumps(r.json(), indent=2))
    except Exception:
        print(r.text)

    if r.status_code == 200:
        print("\n✅ SUCCESS — Azure is working correctly!")
        content = r.json()["choices"][0]["message"]["content"]
        print(f"   Model replied: {content!r}")
    else:
        print(f"\n❌ FAILED — HTTP {r.status_code}")

except Exception as e:
    print(f"\n❌ Connection error: {e}")

# Also list available deployments (management API)
print("\n" + "=" * 60)
print("[2] Listing deployments via management API...")
MGMT_URL = f"{ENDPOINT}/openai/deployments?api-version={API_VER}"
try:
    with httpx.Client(timeout=15) as client:
        r2 = client.get(MGMT_URL, headers=headers)
    print(f"    HTTP Status: {r2.status_code}")
    try:
        data = r2.json()
        print(json.dumps(data, indent=2))
        if "value" in data:
            print("\n  Available deployments:")
            for d in data["value"]:
                print(f"    - {d.get('id', d.get('model', '?'))}")
    except Exception:
        print(r2.text)
except Exception as e:
    print(f"    Could not list deployments: {e}")
