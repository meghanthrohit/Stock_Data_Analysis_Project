import os
from openai import OpenAI

# Make sure you've set your API key as an environment variable:
# Windows (PowerShell): setx OPENAI_API_KEY "your_api_key_here"
# Mac/Linux: export OPENAI_API_KEY="your_api_key_here"

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

response = client.chat.completions.create(
    model="gpt-4o-mini",  # ✅ Cheapest and fast model
    messages=[
        {"role": "system", "content": "You are a helpful assistant specialized in finance and data analysis."},
        {"role": "user", "content": "Summarize today's top stock market trend in one line."}
    ]
)

print(response.choices[0].message.content)
