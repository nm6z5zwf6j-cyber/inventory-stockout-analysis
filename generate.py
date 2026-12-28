"""Generate fictitious daily stock records with a fixed seed."""
import csv
import random
from datetime import date, timedelta
from pathlib import Path
from analyze import FIELDS

def generate():
    rng = random.Random(42)
    stock = {sku: 30 for sku in ('A', 'B', 'C', 'D')}
    rows = []
    for i in range(90):
        day = (date(2025, 1, 1) + timedelta(days=i)).isoformat()
        for sku in sorted(stock):
            opening = stock[sku]
            received = 35 if i % 7 == 0 else 0
            demand = rng.randint(2, 14)
            sold = min(opening + received, demand)
            closing = opening + received - sold
            rows.append((day, sku, opening, received, sold, closing, demand - sold))
            stock[sku] = closing
    return rows

def main():
    with (Path(__file__).parent / 'generated.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        writer.writerows(generate())

if __name__ == '__main__':
    main()
