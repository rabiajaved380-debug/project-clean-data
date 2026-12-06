"""make_sample_data.py — generate CLEARLY-LABELED SYNTHETIC messy sample CSVs.

The real assignment data (bookings_messy.csv, customers_messy.csv,
payments_messy.csv) is not bundled. These synthetic files mimic the same
messiness (duplicates, casing/spelling variants, mixed dates, text PKR,
invalid numbers, missing critical IDs, whitespace) so the pipeline can be
run and tested. Replace data/raw/*_messy.csv with real files of the same
schema — no code changes needed.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

RAW_DIR = Path(__file__).resolve().parent / "data" / "raw"

# ---------------------------------------------------------------- bookings
BOOKINGS_COLUMNS = [
    "booking_id", "customer_id", "provider_id", "service_type",
    "area", "booking_date", "quoted_price", "booking_status",
]
BOOKINGS_ROWS = [
    # clean-ish baseline (note padded whitespace on id)
    [" B001 ", "C001", "P001", "AC Repair", "DHA", "2024-01-05", "1500", "Confirmed"],
    # area variant 'dha' + mixed date DD/MM/YYYY + text PKR with comma
    ["B002", "C002", "P002", "Plumbing", "dha", "05/01/2024", "Rs. 1,500", "pending"],
    # area variant 'D.H.A' + DD-Mon-YYYY + currency PKR
    ["B003", "C003", "P003", "Cleaning", "D.H.A", "05-Jan-2024", "PKR 2000", "Confirmed"],
    # area variant 'DHA Karachi' + YYYY/MM/DD + '1.5k'
    ["B004", "C004", "P004", "Electrical", "DHA Karachi", "2024/01/07", "1.5k", "Completed"],
    # area variant 'gulshan' + word amount 'five hundred'
    ["B005", "C005", "P001", "AC Repair", "gulshan", "2024-01-08", "five hundred", "Confirmed"],
    # 'Gulshan e Iqbal' + DD-MM-YYYY
    ["B006", "C006", "P002", "Plumbing", "Gulshan e Iqbal", "08-01-2024", "4500", "Pending"],
    # 'Gulshan-e-Iqbal' + trailing PKR + comma
    ["B007", "C007", "P003", "Cleaning", "Gulshan-e-Iqbal", "2024-01-09", "3,000 PKR", "Completed"],
    # uppercase variant + invalid price 'abc'
    ["B008", "C008", "P004", "Electrical", "GULSHAN E IQBAL", "09/01/2024", "abc", "Confirmed"],
    # negative price
    ["B009", "C009", "P001", "AC Repair", "Clifton", "2024-01-10", "-200", "Confirmed"],
    # zero price + lowercase area with padding
    ["B010", "C010", "P002", "Plumbing", "clifton ", "10-Jan-2024", "0", "Cancelled"],
    # missing price + 'Clifton Block 5'
    ["B011", "C011", "P003", "Cleaning", "Clifton Block 5", "2024-01-11", "", "Confirmed"],
    # unparseable date + 'saddar' lowercase
    ["B012", "C012", "P004", "Electrical", "saddar", "not a date", "1200", "Confirmed"],
    # 'Rs.500' no space + 'saddar'
    ["B013", "C013", "P001", "AC Repair", "saddar", "2024-01-13", "Rs.500", "Completed"],
    # 'PKR1,200' + DD/MM/YYYY + 'Saddar'
    ["B014", "C014", "P002", "Plumbing", "Saddar", "13/01/2024", "PKR1,200", "Pending"],
    # missing critical customer_id -> dropped
    ["B015", "", "P003", "Cleaning", "F-7", "2024-01-14", "800", "Confirmed"],
    # missing critical booking_id -> dropped
    ["", "C015", "P004", "Electrical", "F-7", "2024-01-15", "1000", "Confirmed"],
    ["B016", "C016", "P001", "AC Repair", "F-7", "2024-01-16", "1000", "Confirmed"],
    # EXACT duplicate of B016 row -> removed
    ["B016", "C016", "P001", "AC Repair", "F-7", "2024-01-16", "1000", "Confirmed"],
    ["B017", "C017", "P002", "Plumbing", "F-7", "2024-01-17", "1500", "Pending"],
    # duplicate booking_id B017, different content -> keep first
    ["B017", "C017", "P002", "Plumbing", "F-7", "2024-01-17", "1500", "Confirmed"],
    # missing area (non-critical) -> 'Unknown'
    ["B018", "C018", "P003", "Cleaning", "", "2024-01-18", "2000", "Confirmed"],
    ["B019", "C019", "P004", "Electrical", "Gulberg", "2024-01-19", "2500", "Completed"],
    # 'gulberg' lowercase + '2.5k' + DD-Mon-YYYY
    ["B020", "C020", "P001", "AC Repair", "gulberg", "20-Jan-2024", "2.5k", "Confirmed"],
]

# ---------------------------------------------------------------- customers
CUSTOMERS_COLUMNS = ["customer_id", "name", "phone", "city", "area", "joined_date"]
CUSTOMERS_ROWS = [
    ["C001", "Ali Khan", "0300-1234567", "Karachi", "DHA", "2023-01-01"],
    ["C002", " Sara Ahmed ", "0301-2345678", "Karachi", "gulshan", "01/01/2023"],
    ["C003", "Bilal Hussain", "0302-3456789", "Karachi", "D.H.A", "2023-01-03"],
    ["C004", "Ayesha Siddiqui", "0303-4567890", "karachi", "Gulshan e Iqbal", "03-Jan-2023"],
    ["C005", "Usman Tariq", "0304-5678901", "Karachi", "Clifton", "2023-01-05"],
    ["C006", "Fatima Noor", "0305-6789012", "KARACHI", "clifton", "2023-01-06"],
    ["C007", "Zain Malik", "0306-7890123", "Karachi", "Saddar", "2023-01-07"],
    ["C008", "", "0307-8901234", "Karachi", "F-7", "2023-01-08"],          # missing name -> Unknown
    ["C009", "Hina Raza", "0308-9012345", "Karachi", "", "2023-01-09"],     # missing area -> Unknown
    ["C010", "Omar Farooq", "0309-0123456", "Karachi", "Gulberg", "2023-01-10"],
    ["C011", "Sana Iqbal", "0310-1234567", "Karachi", "F-7", "not a date"],  # bad joined_date
    ["C012", "Kamran Akmal", "0311-2345678", "Karachi", "Saddar", "12/01/2023"],
    ["C013", "Mehwish Fatima", "0312-3456789", "Karachi", "DHA Karachi", "2023-01-13"],
    ["C014", "Danish Ali", "0313-4567890", "Karachi", "Gulshan-e-Iqbal", "2023-01-14"],
    ["C001", "Ali Khan", "0300-9999999", "Karachi", "DHA", "2023-01-01"],   # duplicate customer_id keep first
    ["", "Ghost User", "0314-0000000", "Karachi", "DHA", "2023-01-15"],     # missing customer_id -> dropped
    ["C015", "Nadia Rizwan", "0315-1111111", "Karachi", "Clifton Block 5", "2023-01-16"],
    ["C016", "Tariq Jamil", "0316-2222222", "Karachi", "Saddar", "2023-01-17"],
    # exact duplicate row -> removed
    ["C016", "Tariq Jamil", "0316-2222222", "Karachi", "Saddar", "2023-01-17"],
    ["C017", "Rabia Khan", "0317-3333333", "Karachi", "F-7", "2023-01-18"],
]

# ---------------------------------------------------------------- payments
PAYMENTS_COLUMNS = [
    "payment_id", "booking_id", "customer_id", "amount_pkr",
    "payment_method", "payment_status", "payment_date",
]
PAYMENTS_ROWS = [
    ["PAY001", "B001", "C001", "1500", "Cash", "Paid", "2024-01-05"],
    ["PAY002", "B002", "C002", "Rs. 1,500", "Card", "paid", "05/01/2024"],
    ["PAY003", "B003", "C003", "PKR 2000", "JazzCash", "PAID", "05-Jan-2024"],
    ["PAY004", "B004", "C004", "1.5k", "EasyPaisa", "Paid", "2024/01/07"],
    ["PAY005", "B005", "C005", "five hundred", "Cash", "Pending", "2024-01-08"],
    ["PAY006", "B006", "C006", "4500", "Card", "pending", "08-01-2024"],
    ["PAY007", "B007", "C007", "3,000", "Bank Transfer", "Completed", "2024-01-09"],
    ["PAY008", "B008", "C008", "abc", "Cash", "Paid", "09/01/2024"],        # invalid amount
    ["PAY009", "B009", "C009", "-200", "Card", "Refunded", "2024-01-10"],   # negative
    ["PAY010", "B010", "C010", "", "Cash", "Failed", "10-Jan-2024"],        # missing amount
    ["PAY011", "B011", "C011", "800", "JazzCash", "Paid", "2024-01-11"],
    ["PAY012", "B012", "C012", "1200", "Card", "Paid", "not a date"],       # bad date
    ["PAY013", "B016", "C016", "1000", "Cash", "Paid", "2024-01-16"],
    ["PAY013", "B016", "C016", "1000", "Cash", "Paid", "2024-01-16"],       # exact duplicate
    ["PAY014", "B017", "C017", "1500", "Card", "Paid", "2024-01-17"],
    ["PAY014", "B017", "C017", "1500", "Card", "Pending", "2024-01-17"],    # duplicate payment_id keep first
    ["", "B018", "C018", "2000", "Cash", "Paid", "2024-01-18"],             # missing payment_id -> dropped
    ["PAY015", "B019", "C019", "2500", "EasyPaisa", "Paid", "2024-01-19"],
    ["PAY016", "B020", "C020", "2.5k", "Cash", "Paid", "20-Jan-2024"],
]


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(BOOKINGS_ROWS, columns=BOOKINGS_COLUMNS).to_csv(
        RAW_DIR / "bookings_messy.csv", index=False)
    pd.DataFrame(CUSTOMERS_ROWS, columns=CUSTOMERS_COLUMNS).to_csv(
        RAW_DIR / "customers_messy.csv", index=False)
    pd.DataFrame(PAYMENTS_ROWS, columns=PAYMENTS_COLUMNS).to_csv(
        RAW_DIR / "payments_messy.csv", index=False)
    print(f"Synthetic messy samples written to {RAW_DIR}")


if __name__ == "__main__":
    main()
