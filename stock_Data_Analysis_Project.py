import pandas as pd

# Load your flat CSV
df = pd.read_csv("data/stocks.csv")

# Melt the wide columns into a long tidy format
tidy_df = pd.wide_to_long(
    df,
    stubnames=["AAPL", "MSFT", "AMZN", "GOOGL", "META", "TSLA", "NVDA", "BRK-B", "JPM", "JNJ"],
    i="Date",
    j="Variable",
    sep="_",
    suffix=".+"
).reset_index()

# Split 'Variable' into company and metric
tidy_df.rename(columns={"Variable": "Metric"}, inplace=True)

# Rename columns for clarity
tidy_df = tidy_df.rename(columns={
    "AAPL": "Value",
})

# Fix company names properly
tidy_df = (
    df.melt(id_vars=["Date"], var_name="Company_Metric", value_name="Value")
    .assign(
        Company=lambda x: x["Company_Metric"].str.split("_").str[0],
        Metric=lambda x: x["Company_Metric"].str.split("_").str[1],
    )
    .drop(columns="Company_Metric")
    .pivot_table(index=["Date", "Company"], columns="Metric", values="Value")
    .reset_index()
)

# Save cleaned tidy data
tidy_df.to_csv("data/stocks_tidy.csv", index=False)

print("✅ Tidy data saved as data/stocks_tidy.csv")
print(tidy_df.head())


print(tidy_df.columns.tolist())