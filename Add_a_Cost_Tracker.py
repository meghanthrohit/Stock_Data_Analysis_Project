import os
import csv
from datetime import datetime
from openai import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def estimate_cost(prompt_tokens, response_tokens):
    # gpt-4o-mini pricing
    input_rate = 0.15 / 1000
    output_rate = 0.60 / 1000
    return round(prompt_tokens * input_rate + response_tokens * output_rate, 5)


def log_usage(prompt, response):
    # Rough estimate of tokens (1 token ≈ 4 chars)
    prompt_tokens = len(prompt) / 4
    response_tokens = len(response) / 4
    cost = estimate_cost(prompt_tokens, response_tokens)

    # Save to CSV
    with open("api_usage_log.csv", mode="a", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([datetime.now(), "gpt-4o-mini", prompt_tokens, response_tokens, cost])

    print(f"✅ Estimated cost: ${cost}")


# Example request
prompt = "Summarize today's top stock market trend in one line."
response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {"role": "system", "content": "You are a financial analyst."},
        {"role": "user", "content": prompt}
    ]
)

answer = response.choices[0].message.content
print(answer)

log_usage(prompt, answer)
