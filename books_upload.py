import os
import sys
from recombee_api_client.api_client import RecombeeClient
from recombee_api_client.api_requests import AddItemProperty
from recombee_api_client.api_requests import SetItemValues
from recombee_api_client.api_requests import Batch
from recombee_api_client.api_client import Region
from recombee_api_client.exceptions import ApiTimeoutException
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