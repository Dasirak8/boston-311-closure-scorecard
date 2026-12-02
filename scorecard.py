"""Build a historical Boston 311 closure scorecard with Python and SQLite."""
import argparse
import csv
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
YEAR = 2024
TYPE_FLOOR = 100
REQUIRED = {'case_enquiry_id', 'open_dt', 'closed_dt', 'case_status', 'type'}
DAY_US = timedelta(days=1) // timedelta(microseconds=1)


def analyze(source, *, floor=TYPE_FLOOR):
    """Stream the needed source columns into a temporary, in-memory database."""
    counts = dict.fromkeys(('source_rows', 'bad_open', 'outside_year', 'invalid_outcome', 'scored_rows'), 0)
    seen = set()
    open_dates = set()

    def cases(handle):
        reader = csv.DictReader(handle, strict=True)
        fields = reader.fieldnames or []
        if not REQUIRED.issubset(fields) or len(set(fields)) != len(fields):
            raise ValueError('missing required or duplicate source columns')
        for row in reader:
            counts['source_rows'] += 1
            if None in row or any(row[key] is None for key in fields):
                raise ValueError('malformed CSV row')
            ident = row['case_enquiry_id'].strip()
            if not ident or ident in seen:
                raise ValueError('missing or duplicate case ID')
            seen.add(ident)
            try:
                opened = datetime.fromisoformat(row['open_dt'].strip())
                if opened.tzinfo is not None:
                    raise ValueError('unexpected timezone offset')
            except ValueError:
                counts['bad_open'] += 1
                continue
            if opened.year != YEAR:
                counts['outside_year'] += 1
                continue
            delay = None
            status = row['case_status'].strip().casefold()
            raw_closed = row['closed_dt'].strip()
            try:
                if status == 'closed' and raw_closed:
                    closed = datetime.fromisoformat(raw_closed)
                    if closed.tzinfo is not None or closed < opened:
                        raise ValueError('invalid closure time')
                    delay = (closed - opened) // timedelta(microseconds=1)
                elif status != 'open' or raw_closed:
                    raise ValueError('status/timestamp conflict')
            except ValueError:
                counts['invalid_outcome'] += 1
                continue
            counts['scored_rows'] += 1
            open_dates.add(opened.date())
            yield (opened.strftime('%Y-%m'), row['type'].strip() or '(Unspecified)', delay)

    with closing(sqlite3.connect(':memory:')) as db, source.open(encoding='utf-8-sig', newline='') as handle:
        db.row_factory = sqlite3.Row
        db.execute('CREATE TABLE cases (month TEXT NOT NULL, request_type TEXT NOT NULL, delay_us INTEGER)')
        db.executemany('INSERT INTO cases VALUES (?, ?, ?)', cases(handle))
        if not counts['scored_rows']:
            raise ValueError('no scorable requests')
        rows = db.execute((HERE / 'scorecard.sql').read_text(encoding='utf-8'), {
            'd7': DAY_US * 7, 'd30': DAY_US * 30, 'floor': floor,
        })
        result = {'audit': counts, 'opening_days': len(open_dates), 'overall': {}, 'months': [], 'types': []}
        for row in rows:
            record = dict(row)
            bucket = record.pop('bucket')
            if bucket == 'overall':
                del record['label']
                result[bucket] = record
            else:
                result[bucket].append(record)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=Path('.data'))
    parser.add_argument('--output', type=Path, default=Path('results'))
    args = parser.parse_args()
    from acquire import get_source
    from render import svg

    report = analyze(get_source(args.cache))
    expected_days = (datetime(YEAR + 1, 1, 1) - datetime(YEAR, 1, 1)).days
    if report['opening_days'] != expected_days:
        raise ValueError('not every cohort day has eligible requests')
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'summary.json').write_bytes((json.dumps(report, indent=2, ensure_ascii=False) + '\n').encode())
    with (args.output / 'request-types.csv').open('w', encoding='utf-8', newline='') as handle:
        fields = ('label', 'requests', 'closed_7d', 'past_7d', 'closed_30d')
        writer = csv.DictWriter(handle, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(report['types'])
    (args.output / 'scorecard.svg').write_bytes(svg(report).encode())
    print(json.dumps(report['overall']))


if __name__ == '__main__':
    main()
