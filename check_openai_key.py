import os

api_key = os.getenv("OPENAI_API_KEY")

if api_key:
    print("✅ API key found! You're all set up.")
else:
    print("❌ API key not found. Try restarting PyCharm or re-running the setx command.")

