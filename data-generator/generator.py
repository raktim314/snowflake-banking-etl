# ...existing code...
import time
import psycopg2
from decimal import Decimal, ROUND_DOWN
from faker import Faker
import random
import argparse
import sys
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

# -----------------------------
# Project configuration (safe to hardcode here)
# -----------------------------
NUM_CUSTOMERS = 10
ACCOUNTS_PER_CUSTOMER = 2
NUM_TRANSACTIONS = 50
MAX_TXN_AMOUNT = 1000.00
CURRENCY = "USD"

# Non-zero initial balances
INITIAL_BALANCE_MIN = Decimal("10.00")
INITIAL_BALANCE_MAX = Decimal("1000.00")

# Loop config
DEFAULT_LOOP = True
SLEEP_SECONDS = 2

# CLI override (run once mode)
parser = argparse.ArgumentParser(description="Run fake data generator")
parser.add_argument("--once", action="store_true", help="Run a single iteration and exit")
args = parser.parse_args()
LOOP = not args.once and DEFAULT_LOOP

# -----------------------------
# Helpers
# -----------------------------
fake = Faker()

def random_money(min_val: Decimal, max_val: Decimal) -> Decimal:
    val = Decimal(str(random.uniform(float(min_val), float(max_val))))
    return val.quantize(Decimal("0.01"), rounding=ROUND_DOWN)

def make_account_number():
    # 12-digit pseudo account number
    return str(random.randint(10**11, 10**12 - 1))

# -----------------------------
# Connect to Postgres
# -----------------------------
conn = psycopg2.connect(
    host=os.getenv("POSTGRES_HOST", "localhost"),
    port=os.getenv("POSTGRES_PORT", "5432"),
    dbname=os.getenv("POSTGRES_DB", "banking"),
    user=os.getenv("POSTGRES_USER", "postgres"),
    password=os.getenv("POSTGRES_PASSWORD", "postgres"),
)
conn.autocommit = True
cur = conn.cursor()

# -----------------------------
# Core generation logic (one iteration)
# -----------------------------
def run_iteration():
    customers = []
    # 1. Generate customers
    for _ in range(NUM_CUSTOMERS):
        first_name = fake.first_name()
        last_name = fake.last_name()
        email = fake.unique.email()
        now = datetime.utcnow()

        cur.execute(
            """
            INSERT INTO banking.customers (first_name, last_name, email, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING customer_id
            """,
            (first_name, last_name, email, now, now),
        )
        customer_id = cur.fetchone()[0]
        customers.append(customer_id)

    # 2. Generate accounts
    accounts = []  # list of tuples (account_id, Decimal(balance))
    for customer_id in customers:
        for _ in range(ACCOUNTS_PER_CUSTOMER):
            account_type = random.choice(["SAVINGS", "CHECKING"])
            initial_balance = random_money(INITIAL_BALANCE_MIN, INITIAL_BALANCE_MAX)
            account_number = make_account_number()
            opened_at = datetime.utcnow()
            status = "open"

            cur.execute(
                """
                INSERT INTO banking.accounts
                  (customer_id, account_number, account_type, currency, balance, opened_at, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING account_id
                """,
                (customer_id, account_number, account_type, CURRENCY, initial_balance, opened_at, status),
            )
            account_id = cur.fetchone()[0]
            accounts.append((account_id, initial_balance))

    # convert to mutable dict for balances
    balances = {acct_id: balance for acct_id, balance in accounts}

    # 3. Generate transactions
    txn_types = ["credit", "debit", "transfer"]
    created_count = 0
    for _ in range(NUM_TRANSACTIONS):
        if not balances:
            break
        account_id = random.choice(list(balances.keys()))
        txn_type = random.choice(txn_types)
        amount = Decimal(str(round(random.uniform(1, MAX_TXN_AMOUNT), 2))).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
        description = fake.sentence(nb_words=6)
        now = datetime.utcnow()

        if txn_type == "transfer" and len(balances) > 1:
            # pick a different account
            to_account = random.choice([a for a in balances.keys() if a != account_id])
            # debit from account_id
            if balances[account_id] - amount < Decimal("-1000000"):  # safety, shouldn't happen
                continue
            balances[account_id] = (balances[account_id] - amount).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
            cur.execute(
                """
                INSERT INTO banking.transactions
                  (account_id, amount, currency, transaction_type, description, created_at, balance_after)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (account_id, -amount, CURRENCY, "debit", f"TRANSFER OUT: {description}", now, balances[account_id]),
            )
            # credit to to_account
            balances[to_account] = (balances[to_account] + amount).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
            cur.execute(
                """
                INSERT INTO banking.transactions
                  (account_id, amount, currency, transaction_type, description, created_at, balance_after)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (to_account, amount, CURRENCY, "credit", f"TRANSFER IN: {description}", now, balances[to_account]),
            )
            # persist balances to accounts table
            cur.execute("UPDATE banking.accounts SET balance = %s WHERE account_id = %s", (balances[account_id], account_id))
            cur.execute("UPDATE banking.accounts SET balance = %s WHERE account_id = %s", (balances[to_account], to_account))
            created_count += 2

        else:
            if txn_type == "credit":
                balances[account_id] = (balances[account_id] + amount).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
                tx_type_db = "credit"
                amt_signed = amount
            else:
                # debit
                balances[account_id] = (balances[account_id] - amount).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
                tx_type_db = "debit"
                amt_signed = -amount

            cur.execute(
                """
                INSERT INTO banking.transactions
                  (account_id, amount, currency, transaction_type, description, created_at, balance_after)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (account_id, amt_signed, CURRENCY, tx_type_db, description, now, balances[account_id]),
            )
            cur.execute("UPDATE banking.accounts SET balance = %s WHERE account_id = %s", (balances[account_id], account_id))
            created_count += 1

    print(f"✅ Generated {len(customers)} customers, {len(accounts)} accounts, ~{created_count} transactions.")

# -----------------------------
# Main loop
# -----------------------------
try:
    iteration = 0
    while True:
        iteration += 1
        print(f"\n--- Iteration {iteration} started ---")
        run_iteration()
        print(f"--- Iteration {iteration} finished ---")
        if not LOOP:
            break
        time.sleep(SLEEP_SECONDS)

except KeyboardInterrupt:
    print("\nInterrupted by user. Exiting gracefully...")

finally:
    cur.close()
    conn.close()
    sys.exit(0)
# ...existing code...