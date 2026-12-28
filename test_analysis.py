import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path
from analyze import read_data, summarize

SOURCE = Path(__file__).parent / 'inventory.csv'

class InventoryTests(unittest.TestCase):
    def test_known_totals_and_sql_reconciliation(self):
        rows = read_data(SOURCE)
        self.assertEqual(summarize(rows), {'A': [3,15,1,1], 'B': [3,9,3,2]})
        with sqlite3.connect(':memory:') as db:
            db.execute('create table inventory(sku text, sold integer, unfulfilled integer, closing integer)')
            db.executemany('insert into inventory values (:sku,:sold,:unfulfilled,:closing)', rows)
            result = db.execute('select sku,count(*),sum(sold),sum(unfulfilled),sum(closing=0) from inventory group by sku order by sku').fetchall()
        self.assertEqual({sku:list(values) for sku,*values in result}, summarize(rows))

    def modified(self, edit):
        with SOURCE.open(encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f)
            fields = reader.fieldnames
            rows = list(reader)
        edit(rows)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / 'data.csv'
        with path.open('w', encoding='utf-8', newline='') as f:
            writer=csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        return path

    def test_duplicate_and_missing_sku_day(self):
        for edit in (lambda rows: rows.append(rows[0].copy()), lambda rows: rows.pop(0)):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                read_data(self.modified(edit))

    def test_balance_negative_and_carryover(self):
        for field,value in [('closing','9'), ('sold','-1'), ('opening','99')]:
            def edit(rows): rows[2][field]=value
            with self.subTest(field=field), self.assertRaises(ValueError):
                read_data(self.modified(edit))

    def test_missing_entire_day(self):
        def edit(rows): rows[:] = [r for r in rows if r['date'] != '2026-01-02']
        with self.assertRaises(ValueError):
            read_data(self.modified(edit))

if __name__ == '__main__':
    unittest.main()

class GeneratedTests(unittest.TestCase):
    def test_generated_reproducibility_and_independent_sql(self):
        from generate import generate
        import tempfile
        from analyze import FIELDS
        rows = generate()
        self.assertEqual(rows, generate())
        self.assertEqual(len(rows), 360)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'data.csv'
            with path.open('w', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(FIELDS)
                writer.writerows(rows)
            parsed = read_data(path)
        self.assertEqual(read_data(Path(__file__).parent / 'generated.csv'), parsed)
        with sqlite3.connect(':memory:') as db:
            db.execute('create table inventory(sku text,sold integer,unfulfilled integer,closing integer)')
            db.executemany('insert into inventory values (:sku,:sold,:unfulfilled,:closing)', parsed)
            result=db.execute('select sku,count(*),sum(sold),sum(unfulfilled),sum(closing=0) from inventory group by sku order by sku').fetchall()
        self.assertEqual({sku:list(values) for sku,*values in result},summarize(parsed))
