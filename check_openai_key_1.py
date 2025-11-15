import os
from openai import OpenAI

try:
    # Load the API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("❌ API key not found! Did you set the environment variable correctly?")

    # Create client
    client = OpenAI(api_key=api_key)

    # Make the GPT call
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Write a 2-line summary of today’s stock market trends."}
        ]
    )

    print("✅ Response from GPT:")
    print(response.choices[0].message.content)

except Exception as e:
    print("🚨 An error occurred:")
    print(e)

