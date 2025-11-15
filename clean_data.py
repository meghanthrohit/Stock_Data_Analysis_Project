import pandas as pd

# --- Load dataset ---
df = pd.read_csv("data/stocks_tidy.csv")

# --- Normalize all column names (case-insensitive + strip spaces) ---
df.columns = df.columns.str.strip().str.lower()

print("🧾 Columns found in file:\n", df.columns.tolist())

# --- Define mapping of expected columns (case-insensitive) ---
column_aliases = {
    'date': ['date'],
    'company': ['company', 'ticker', 'symbol', 'name'],
    'open': ['open'],
    'high': ['high'],
    'low': ['low'],
    'close': ['close', 'price', 'adj close'],
    'volume': ['volume']
}

# --- Auto-detect actual column names from your file ---
final_columns = {}
for key, aliases in column_aliases.items():
    for alias in aliases:
        if alias in df.columns:
            final_columns[key] = alias
            break

print("\n✅ Detected columns mapping:")
for k, v in final_columns.items():
    print(f"{k} → {v}")

# --- Ensure all required columns are present ---
missing = [col for col in column_aliases.keys() if col not in final_columns]
if missing:
    print(f"\n⚠️ Missing columns: {missing}")
else:
    print("\n✅ All required columns found, proceeding with cleaning...")

# --- Proceed only if all key columns exist ---
if len(missing) == 0:
    df = df[[final_columns['date'], final_columns['company'],
             final_columns['open'], final_columns['high'],
             final_columns['low'], final_columns['close'],
             final_columns['volume']]]

    # --- Rename to standard format ---
    df.columns = ['date', 'company', 'open', 'high', 'low', 'close', 'volume']

    # --- Convert to proper data types ---
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = pd.to_numeric(df[col], errors='coerce')

    # --- Drop invalid rows ---
    df.dropna(subset=['date', 'company', 'close'], inplace=True)

    # --- Sort and save cleaned data ---
    df.sort_values(['company', 'date'], inplace=True)
    df.reset_index(drop=True, inplace=True)

    df.to_csv("data/stocks_cleaned.csv", index=False)
    print("\n✅ Cleaned data saved as data/stocks_cleaned.csv")
    print("📊 Final shape:", df.shape)
else:
    print("\n❌ Could not proceed — missing essential columns.")
