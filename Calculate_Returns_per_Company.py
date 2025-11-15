import pandas as pd
import matplotlib.pyplot as plt

# --- Load cleaned data ---
df = pd.read_csv("data/stocks_cleaned.csv")

# --- Ensure data is sorted ---
df = df.sort_values(["company", "date"])

# --- Calculate returns ---
returns = {}

for company, group in df.groupby("company"):
    group = group.dropna(subset=["close"])
    if len(group) > 1:
        start_price = group.iloc[0]["close"]
        end_price = group.iloc[-1]["close"]

        if start_price > 0:
            total_return = (end_price / start_price) - 1
            returns[company] = total_return
        else:
            returns[company] = None

# --- Convert to DataFrame ---
returns_df = pd.DataFrame(list(returns.items()), columns=["Company", "Total Return"])
returns_df["Total Return (%)"] = returns_df["Total Return"] * 100

# --- Sort by return ---
returns_df = returns_df.sort_values("Total Return", ascending=False)

print("\n📊 Investment Return Summary (2015–2025):")
print(returns_df)

# --- Plot histogram ---
plt.figure(figsize=(10,6))
plt.bar(returns_df["Company"], returns_df["Total Return (%)"], color="skyblue", edgecolor="black")
plt.title("📈 $1 Investment Growth (2015–2025)")
plt.ylabel("Total Return (%)")
plt.xlabel("Company")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()
