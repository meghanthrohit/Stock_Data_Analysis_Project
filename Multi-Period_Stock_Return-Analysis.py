import pandas as pd
import matplotlib.pyplot as plt

# --- Load the cleaned dataset ---
df = pd.read_csv("data/stocks_cleaned.csv")
df["date"] = pd.to_datetime(df["date"])
df.sort_values(["company", "date"], inplace=True)

# --- Define periods (in days) ---
periods = {
    "3 Months": 90,
    "1 Year": 365,
    "5 Years": 365 * 5,
    "10 Years": 365 * 10
}

results = []

# --- Calculate returns for each company ---
for company, group in df.groupby("company"):
    group = group.dropna(subset=["close"]).sort_values("date")

    if len(group) < 2:
        continue

    start_date = group["date"].min()
    end_date = group["date"].max()
    start_price = group.iloc[0]["close"]
    end_price = group.iloc[-1]["close"]

    # Skip invalid data
    if start_price <= 0:
        continue

    # --- Total Return ---
    total_return = (end_price / start_price) - 1

    # --- Calculate returns for each defined period ---
    company_data = {"Company": company, "Total Return": total_return * 100}

    for label, days in periods.items():
        period_end_date = start_date + pd.Timedelta(days=days)
        subset = group[group["date"] <= period_end_date]

        if len(subset) > 1:
            end_price_period = subset.iloc[-1]["close"]
            company_data[label] = ((end_price_period / start_price) - 1) * 100
        else:
            company_data[label] = None  # Not enough data

    results.append(company_data)

# --- Convert results to DataFrame ---
returns_df = pd.DataFrame(results)

# --- Sort by Total Return ---
returns_df.sort_values("Total Return", ascending=False, inplace=True)

print("\n📊 Multi-Period Investment Return Summary (2015–2025):")
print(returns_df.round(2))

# --- Plot a histogram of total returns ---
plt.figure(figsize=(10,6))
plt.bar(returns_df["Company"], returns_df["Total Return"], color="lightgreen", edgecolor="black")
plt.title("📈 $1 Investment Growth (2015–2025) — Total Return")
plt.ylabel("Total Return (%)")
plt.xlabel("Company")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

