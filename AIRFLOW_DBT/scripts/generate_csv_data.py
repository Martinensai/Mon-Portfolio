import csv
import os
import random
from datetime import datetime, timedelta

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
os.makedirs(DATA_DIR, exist_ok=True)

# 1. GENERATION DE CUSTOMERS INITIAL (SCD2 testable)
customers_initial = [
    {"customer_id": "CUST_001", "name": "Alice Dupont", "email": "alice@example.com", "tier": "Bronze", "city": "Paris", "updated_at": "2024-01-10 08:00:00"},
    {"customer_id": "CUST_002", "name": "Bob Martin", "email": "bob@example.com", "tier": "Silver", "city": "Lyon", "updated_at": "2024-01-10 08:00:00"},
    {"customer_id": "CUST_003", "name": "Charlie Durand", "email": "charlie@example.com", "tier": "Gold", "city": "Marseille", "updated_at": "2024-01-10 08:00:00"},
    {"customer_id": "CUST_004", "name": "David Moreau", "email": "david@example.com", "tier": "Bronze", "city": "Bordeaux", "updated_at": "2024-01-10 08:00:00"},
    {"customer_id": "CUST_005", "name": "Emma Bernard", "email": "emma@example.com", "tier": "Silver", "city": "Lille", "updated_at": "2024-01-10 08:00:00"},
    {"customer_id": "CUST_006", "name": "Fabien Petit", "email": "fabien@example.com", "tier": "Bronze", "city": "Nantes", "updated_at": "2024-01-10 08:00:00"},
    {"customer_id": "CUST_007", "name": "Grace Roux", "email": "grace@example.com", "tier": "Platinum", "city": "Toulouse", "updated_at": "2024-01-10 08:00:00"},
    {"customer_id": "CUST_008", "name": "Hugo Leroy", "email": "hugo@example.com", "tier": "Bronze", "city": "Strasbourg", "updated_at": "2024-01-10 08:00:00"},
    {"customer_id": "CUST_009", "name": "Ines Colin", "email": "ines@example.com", "tier": "Gold", "city": "Nice", "updated_at": "2024-01-10 08:00:00"},
    {"customer_id": "CUST_010", "name": "Jules Faure", "email": "jules@example.com", "tier": "Bronze", "city": "Rennes", "updated_at": "2024-01-10 08:00:00"},
]

# 2. GENERATION DES UPDATES DE CUSTOMERS (Batch 2 : Alice change de ville et passe Gold, David passe Silver)
customers_updates = [
    {"customer_id": "CUST_001", "name": "Alice Dupont", "email": "alice@example.com", "tier": "Gold", "city": "Bruxelles", "updated_at": "2024-02-15 14:30:00"},
    {"customer_id": "CUST_004", "name": "David Moreau", "email": "david@example.com", "tier": "Silver", "city": "Toulouse", "updated_at": "2024-02-16 09:15:00"},
    {"customer_id": "CUST_011", "name": "Karim Benzema", "email": "karim@example.com", "tier": "Platinum", "city": "Lyon", "updated_at": "2024-02-17 11:00:00"},
]

# 3. GENERATION DES COMMANDES - BATCH 1 (Jour 1 : Commandes initiales)
orders_batch_1 = [
    {"order_id": "ORD_1001", "customer_id": "CUST_001", "order_date": "2024-01-15 10:12:00", "amount": "149.99", "status": "PENDING", "op": "I", "updated_at": "2024-01-15 10:12:00"},
    {"order_id": "ORD_1002", "customer_id": "CUST_002", "order_date": "2024-01-15 11:05:00", "amount": "89.50", "status": "COMPLETED", "op": "I", "updated_at": "2024-01-15 11:05:00"},
    {"order_id": "ORD_1003", "customer_id": "CUST_003", "order_date": "2024-01-15 11:45:00", "amount": "450.00", "status": "PENDING", "op": "I", "updated_at": "2024-01-15 11:45:00"},
    {"order_id": "ORD_1004", "customer_id": "CUST_001", "order_date": "2024-01-16 09:20:00", "amount": "25.00", "status": "COMPLETED", "op": "I", "updated_at": "2024-01-16 09:20:00"},
    {"order_id": "ORD_1005", "customer_id": "CUST_005", "order_date": "2024-01-16 14:10:00", "amount": "199.90", "status": "PENDING", "op": "I", "updated_at": "2024-01-16 14:10:00"},
    {"order_id": "ORD_1006", "customer_id": "CUST_007", "order_date": "2024-01-16 16:30:00", "amount": "750.00", "status": "COMPLETED", "op": "I", "updated_at": "2024-01-16 16:30:00"},
    {"order_id": "ORD_1007", "customer_id": "CUST_009", "order_date": "2024-01-17 08:45:00", "amount": "120.00", "status": "PENDING", "op": "I", "updated_at": "2024-01-17 08:45:00"},
    {"order_id": "ORD_1008", "customer_id": "CUST_004", "order_date": "2024-01-17 12:15:00", "amount": "60.00", "status": "PENDING", "op": "I", "updated_at": "2024-01-17 12:15:00"},
]

# 4. GENERATION DES COMMANDES - BATCH 2 (Jour 2 : Mises à jour CDC et nouvelles commandes)
orders_batch_2 = [
    # Mises à jour CDC (statut passé de PENDING à COMPLETED ou CANCELLED)
    {"order_id": "ORD_1001", "customer_id": "CUST_001", "order_date": "2024-01-15 10:12:00", "amount": "149.99", "status": "COMPLETED", "op": "U", "updated_at": "2024-01-18 09:00:00"},
    {"order_id": "ORD_1003", "customer_id": "CUST_003", "order_date": "2024-01-15 11:45:00", "amount": "450.00", "status": "CANCELLED", "op": "U", "updated_at": "2024-01-18 09:30:00"},
    {"order_id": "ORD_1005", "customer_id": "CUST_005", "order_date": "2024-01-16 14:10:00", "amount": "199.90", "status": "COMPLETED", "op": "U", "updated_at": "2024-01-18 10:15:00"},
    # Nouvelles commandes
    {"order_id": "ORD_1009", "customer_id": "CUST_002", "order_date": "2024-01-18 14:00:00", "amount": "310.50", "status": "PENDING", "op": "I", "updated_at": "2024-01-18 14:00:00"},
    {"order_id": "ORD_1010", "customer_id": "CUST_008", "order_date": "2024-01-18 15:20:00", "amount": "45.00", "status": "COMPLETED", "op": "I", "updated_at": "2024-01-18 15:20:00"},
    {"order_id": "ORD_1011", "customer_id": "CUST_011", "order_date": "2024-01-18 16:45:00", "amount": "520.00", "status": "PENDING", "op": "I", "updated_at": "2024-01-18 16:45:00"},
]

# 5. PAIEMENTS
payments = [
    {"payment_id": "PAY_01", "order_id": "ORD_1001", "payment_method": "CREDIT_CARD", "amount": "149.99", "payment_status": "SUCCESS", "created_at": "2024-01-18 09:00:00"},
    {"payment_id": "PAY_02", "order_id": "ORD_1002", "payment_method": "PAYPAL", "amount": "89.50", "payment_status": "SUCCESS", "created_at": "2024-01-15 11:06:00"},
    {"payment_id": "PAY_03", "order_id": "ORD_1004", "payment_method": "CREDIT_CARD", "amount": "25.00", "payment_status": "SUCCESS", "created_at": "2024-01-16 09:21:00"},
    {"payment_id": "PAY_04", "order_id": "ORD_1005", "payment_method": "BANK_TRANSFER", "amount": "199.90", "payment_status": "SUCCESS", "created_at": "2024-01-18 10:15:00"},
    {"payment_id": "PAY_05", "order_id": "ORD_1006", "payment_method": "CREDIT_CARD", "amount": "750.00", "payment_status": "SUCCESS", "created_at": "2024-01-16 16:32:00"},
    {"payment_id": "PAY_06", "order_id": "ORD_1010", "payment_method": "APPLE_PAY", "amount": "45.00", "payment_status": "SUCCESS", "created_at": "2024-01-18 15:21:00"},
]

def write_csv(filename, rows):
    path = os.path.join(DATA_DIR, filename)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"[OK] Fichier CSV créé : {filename} ({len(rows)} lignes)")

if __name__ == "__main__":
    write_csv("customers_batch_1.csv", customers_initial)
    write_csv("customers_batch_2.csv", customers_updates)
    write_csv("orders_batch_1.csv", orders_batch_1)
    write_csv("orders_batch_2.csv", orders_batch_2)
    write_csv("payments.csv", payments)
