import os
import sys
from recombee_api_client.api_client import RecombeeClient
from recombee_api_client.api_requests import AddItemProperty
from recombee_api_client.api_requests import SetItemValues
from recombee_api_client.api_requests import Batch
from recombee_api_client.api_client import Region
from recombee_api_client.exceptions import ApiTimeoutException
from recombee_api_client.api_requests import AddUserProperty, AddUser, SetUserValues, DeleteUserProperty
import csv
import time

BATCH_SIZE = 100
MAX_RETRIES = 3


TOKEN = os.getenv("RECOMBEE_TOKEN")
client = RecombeeClient(
  'sr-upb-dev',
  TOKEN,
  region=Region.EU_WEST
)

client.send(AddItemProperty('name', 'string'))
client.send(AddItemProperty('author', 'string'))
client.send(AddItemProperty('rating', 'double'))
client.send(AddItemProperty('year', 'int'))
client.send(AddItemProperty('genre', 'string'))

print("Properties added.")


def progress_bar(current, total, bar_length=40):
    fraction = current / total
    arrow = '#' * int(fraction * bar_length)
    padding = '-' * (bar_length - len(arrow))
    percent = int(fraction * 100)
    sys.stdout.write(f'\rProgress: [{arrow}{padding}] {percent}% ({current}/{total})')
    sys.stdout.flush()

def send_batch(requests):
    for attempt in range(MAX_RETRIES):
        try:
            client.send(Batch(requests))
            return True
        except ApiTimeoutException:
            print(f"\n[WARN] Timeout, retrying {attempt + 1}/{MAX_RETRIES}...")
            time.sleep(1)
    print("\n[ERROR] Batch failed after multiple attempts.")
    return False


with open('clean_books.csv', newline='', encoding='utf-8') as csvfile:
    reader = list(csv.DictReader(csvfile))
    total = len(reader)
    batch = []
    uploaded = 0

    for idx, row in enumerate(reader, start=1):
        book_id = f"book-{idx}"
        request = SetItemValues(book_id, {
            "name": row['name'],
            "author": row['author'],
            "rating": float(row['rating']),
            "year": int(row['year']),
            "genre": row['genre']
        }, cascade_create=True)
        batch.append(request)

        if len(batch) >= BATCH_SIZE:
            send_batch(batch)
            uploaded += len(batch)
            batch = []
            progress_bar(uploaded, total)

    if batch:
        send_batch(batch)
        uploaded += len(batch)
        progress_bar(uploaded, total)

print("\n All books have been uploaded successfully!")

# Upload users
client.send(AddUserProperty('first_name', 'string'))
client.send(AddUserProperty('last_name', 'string'))
client.send(AddUserProperty('email', 'string'))

print("User properties added.")

def read_sales_people_csv(path='people.csv'):
    rows = []
    with open(path, newline='', encoding='utf-8-sig') as f:
        r = csv.DictReader(f)
        for row in r:
            full_name = (row.get('Sales person') or '').strip()
            sp_id = (row.get('SP ID') or '').strip()

            if not full_name or not sp_id:
                continue

            parts = full_name.replace("'", "").split()
            first_name = parts[0]
            last_name = parts[-1] if len(parts) > 1 else ""
            
            email = f"{first_name.lower()}.{last_name.lower()}@gmail.com" if last_name else f"{first_name.lower()}@gmail.com"

            rows.append({
                "user_id": f"user-{sp_id}",
                "first_name": first_name,
                "last_name": last_name,
                "email": email
            })
    return rows


sales_users = read_sales_people_csv('people.csv')
total_users = len(sales_users)
print(f"Found {total_users} users in CSV.")

user_add_requests = [AddUser(u["user_id"]) for u in sales_users]
for i in range(0, len(user_add_requests), BATCH_SIZE):
    send_batch(user_add_requests[i:i+BATCH_SIZE])
    progress_bar(min(i+BATCH_SIZE, len(user_add_requests)), len(user_add_requests))
print("\nUser IDs added successfully.")

user_value_requests = []
uploaded = 0

for idx, u in enumerate(sales_users, start=1):
    req = SetUserValues(
        u["user_id"],
        {
            "sp_id": u["sp_id"],
            "first_name": u["first_name"],
            "last_name": u["last_name"],
            "email": u["email"]
        },
        cascade_create=True
    )
    user_value_requests.append(req)

    if len(user_value_requests) >= BATCH_SIZE:
        send_batch(user_value_requests)
        uploaded += len(user_value_requests)
        user_value_requests = []
        progress_bar(uploaded, total_users)

if user_value_requests:
    send_batch(user_value_requests)
    uploaded += len(user_value_requests)
    progress_bar(uploaded, total_users)

print("\nAll users (with name, ID, and email) uploaded successfully!")
