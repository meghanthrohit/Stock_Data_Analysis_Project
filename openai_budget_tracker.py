import os
import csv
from datetime import datetime
from openai import OpenAI

# === CONFIGURATION ===
BUDGET_LIMIT = 10.00  # 💰 Your total monthly budget in USD
CSV_FILE = "api_usage_log.csv"
MODEL = "gpt-4o-mini"

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


# === COST ESTIMATION ===
def estimate_cost(prompt_tokens, response_tokens):
    """Estimate cost for gpt-4o-mini."""
    input_rate = 0.15 / 1000
    output_rate = 0.60 / 1000
    return round(prompt_tokens * input_rate + response_tokens * output_rate, 5)


# === USAGE LOGGING ===
def log_usage(prompt, response):
    """Logs timestamp, model, tokens, and cost to CSV."""
    prompt_tokens = len(prompt) / 4  # rough estimate
    response_tokens = len(response) / 4
    cost = estimate_cost(prompt_tokens, response_tokens)

    # Create CSV if not exists
    file_exists = os.path.isfile(CSV_FILE)
    with open(CSV_FILE, mode="a", newline="") as file:
        writer = csv.writer(file)
        if not file_exists:
            writer.writerow(["Timestamp", "Model", "PromptTokens", "ResponseTokens", "Cost(USD)"])
        writer.writerow([datetime.now(), MODEL, prompt_tokens, response_tokens, cost])

    print(f"✅ Estimated cost for this call: ${cost:.5f}")
    return cost


# === TOTAL SPENDING CALCULATION ===
def calculate_total_spent():
    """Reads CSV and sums all costs safely."""
    if not os.path.exists(CSV_FILE):
        return 0.0
    total = 0.0
    with open(CSV_FILE, mode="r") as file:
        reader = csv.reader(file)
        headers = next(reader, None)
        if headers and "Cost(USD)" in headers:
            cost_index = headers.index("Cost(USD)")
            for row in reader:
                try:
                    total += float(row[cost_index])
                except (ValueError, IndexError):
                    continue
    return round(total, 4)


# === MAIN ===
prompt = "Summarize today's top stock market trend in one line."

response = client.chat.completions.create(
    model=MODEL,
    messages=[
        {"role": "system", "content": "You are a financial analyst."},
        {"role": "user", "content": prompt}
    ]
)

answer = response.choices[0].message.content
print("\n📈 GPT-4o-mini Response:")
print(answer)

# Log cost
cost = log_usage(prompt, answer)

# Check total usage
total_spent = calculate_total_spent()
remaining = round(BUDGET_LIMIT - total_spent, 4)

print(f"\n💵 Total spent so far: ${total_spent}")
print(f"🪙 Remaining budget: ${remaining}")

if remaining <= 0:
    print("🚨 Budget limit reached! Stop further API calls.")
else:
    print("✅ You are within your budget — safe to continue.")
