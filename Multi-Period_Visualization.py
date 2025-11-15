import pandas as pd

# --- Load cleaned CSV ---
df = pd.read_csv("data/stocks_cleaned.csv")

# --- Normalize column names (case-insensitive handling) ---
df.columns = df.columns.str.lower()

# --- Expected columns after lowercasing: ['date', 'company', 'open', 'high', 'low', 'close', 'volume'] ---

# Ensure date column is datetime
df["date"] = pd.to_datetime(df["date"], errors="coerce")

# Drop rows where date or close are missing
df = df.dropna(subset=["date", "close"])

# --- Define time periods (in days) ---
periods = {
    "3 Months": 90,
    "1 Year": 365,
    "5 Years": 365 * 5,
    "10 Years": 365 * 10
}

returns_data = []

# --- Loop through each company and calculate returns ---
for company in df["company"].unique():
    stock = df[df["company"] == company].sort_values("date")

    if stock.empty or len(stock) < 30:
        continue  # skip if too few rows

    first_price = stock["close"].iloc[0]
    last_price = stock["close"].iloc[-1]

    total_return = ((last_price - first_price) / first_price) * 100
    returns = {"Company": company, "Total Return": total_return}

    for label, days in periods.items():
        if len(stock) > days:
            past_price = stock["close"].iloc[-days]
            returns[label] = ((last_price - past_price) / past_price) * 100
        else:
            returns[label] = None

    returns_data.append(returns)

# --- Create DataFrame of returns ---
returns_df = pd.DataFrame(returns_data)

# --- Save to CSV ---
returns_df.to_csv("data/multi_period_returns.csv", index=False)

print("✅ multi_period_returns.csv created successfully!")
print(returns_df.head())


##Step 3 — Create Multi-Period Return Visualization

import pandas as pd
import matplotlib.pyplot as plt
import re

# --- Load the returns data ---
returns_df = pd.read_csv("data/multi_period_returns.csv")

# --- Normalize column names (lowercase, remove spaces & punctuation) ---
returns_df.columns = [re.sub(r'[^a-z0-9]', '', col.lower()) for col in returns_df.columns]

# --- Melt the DataFrame safely ---
returns_melted = returns_df.melt(
    id_vars="company",
    value_vars=["3months", "1year", "5years", "10years", "totalreturn"],
    var_name="period",
    value_name="returnpercent"
)

# --- Drop missing values ---
returns_melted.dropna(subset=["returnpercent"], inplace=True)

# --- Plot ---
plt.figure(figsize=(10, 6))
for company in returns_melted["company"].unique():
    subset = returns_melted[returns_melted["company"] == company]
    plt.plot(subset["period"], subset["returnpercent"], marker='o', label=company)

plt.title("📈 Multi-Period Stock Returns Comparison")
plt.xlabel("Investment Period")
plt.ylabel("Return (%)")
plt.legend(title="Company", bbox_to_anchor=(1.05, 1), loc="upper left")
plt.grid(True, linestyle="--", alpha=0.5)
plt.tight_layout()

plt.show()
