"""
Merge Retail Sales CSVs into a single flat dataset for DataPilot AI.

Reads: clander.csv, customer.csv, order.csv, product.csv
Writes: sample_data/retail_sales.csv

Target column: season (4 classes)
"""

import os
import pandas as pd

# Paths
SOURCE_DIR = r"D:\archive\Retail Sales Analysis\Retail Sales Analysis"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "sample_data")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "retail_sales.csv")


def merge():
    print("Loading CSVs...")

    calendar = pd.read_csv(os.path.join(SOURCE_DIR, "clander.csv"))
    customers = pd.read_csv(os.path.join(SOURCE_DIR, "customer.csv"))
    orders = pd.read_csv(os.path.join(SOURCE_DIR, "order.csv"))
    products = pd.read_csv(os.path.join(SOURCE_DIR, "product.csv"))

    print(f"  calendar:  {len(calendar)} rows, {list(calendar.columns)}")
    print(f"  customers: {len(customers)} rows, {list(customers.columns)}")
    print(f"  orders:    {len(orders)} rows, {list(orders.columns)}")
    print(f"  products:  {len(products)} rows, {list(products.columns)}")

    # Clean column names (strip whitespace)
    for df in [calendar, customers, orders, products]:
        df.columns = df.columns.str.strip()

    # Rename ambiguous columns
    calendar = calendar.rename(columns={"date": "DateStr"})
    # Drop unnamed/empty columns from calendar
    calendar = calendar.loc[:, ~calendar.columns.str.contains("^Unnamed")]

    # Merge: orders + customers on CustomerID
    print("\nMerging orders + customers...")
    df = orders.merge(customers, on="CustomerID", how="left")

    # Add calendar info based on order index (calendar is a reference table)
    # Since calendar rows don't have a direct key to orders, we map by index
    print("Merging with calendar...")
    min_len = min(len(df), len(calendar))
    df = df.iloc[:min_len].copy()
    calendar_aligned = calendar.iloc[:min_len].copy()

    for col in calendar_aligned.columns:
        df[col] = calendar_aligned[col].values

    # Merge with products — create a synthetic ProductID mapping
    # Since orders don't have ProductID, assign products cyclically
    print("Merging with products...")
    n_products = len(products)
    df["ProductID"] = [(i % n_products) + 1 for i in range(len(df))]
    df = df.merge(products, on="ProductID", how="left")

    # Select useful columns for the final dataset
    final_cols = [
        # From orders
        "OrderStatus", "ShippingFee", "PaymentMethod", "TotalAmount",
        # From customers
        "Gender", "Country",
        # From calendar
        "day", "month", "year", "quarter", "weekday", "week_number", "season",
        # From products
        "Category", "UnitPrice",
    ]

    # Keep only columns that exist
    final_cols = [c for c in final_cols if c in df.columns]
    df = df[final_cols].copy()

    # Drop rows where season is missing (no useful target)
    df = df.dropna(subset=["season"])

    # Save
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)

    print(f"\nMerged dataset saved: {OUTPUT_FILE}")
    print(f"   Rows: {len(df)}")
    print(f"   Columns: {list(df.columns)}")
    print(f"   Target: season ({df['season'].nunique()} classes)")
    print(f"   Season distribution:")
    for season, count in df["season"].value_counts().items():
        print(f"     {season}: {count}")


if __name__ == "__main__":
    merge()
