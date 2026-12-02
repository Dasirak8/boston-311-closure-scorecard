import csv
import tempfile
import unittest
from pathlib import Path

from scorecard import analyze


class ScorecardTests(unittest.TestCase):
    def analyze_rows(self, rows, floor=1):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'input.csv'
            with source.open('w', encoding='utf-8', newline='') as handle:
                writer = csv.writer(handle)
                writer.writerow(('case_enquiry_id', 'open_dt', 'closed_dt', 'case_status', 'type'))
                writer.writerows(rows)
            return analyze(source, floor=floor)

    def test_seven_day_cutoff_is_inclusive_and_keeps_open_cases(self):
        result = self.analyze_rows([
            ('x', '2024-01-01 10:00:00', '2024-01-08 10:00:00', 'Closed', 'Bins'),
            ('y', '2024-01-01 10:00:00', '2024-01-08 10:00:00.001', 'Closed', 'Bins'),
            ('z', '2024-01-01 10:00:00', '', 'Open', 'Street'),
        ])
        self.assertEqual(result['overall'], {
            'requests': 3, 'closed_7d': 1, 'past_7d': 2, 'closed_30d': 2,
        })

    def test_month_is_opening_month_not_closure_month(self):
        result = self.analyze_rows([
            ('x', '2024-12-31 23:59:00', '2025-01-01 00:01:00', 'Closed', 'Bins'),
        ])
        self.assertEqual(result['months'][0]['label'], '2024-12')
        self.assertEqual(result['months'][0]['closed_7d'], 1)

    def test_exclusions_are_disjoint_and_counted(self):
        result = self.analyze_rows([
            ('ok', '2024-01-01', '', 'Open', 'Bins'),
            ('older', '2023-12-31', '', 'Closed', 'Bins'),
            ('invalid', '2024-06-02', '2024-06-01', 'Closed', 'Bins'),
            ('missing', '2024-06-02', '', 'Closed', 'Bins'),
            ('unknown', '2024-06-02', '', 'Other', 'Bins'),
            ('bad_open', '', '', 'Open', 'Bins'),
            ('bad_close', '2024-01-01', 'invalid', 'Closed', 'Bins'),
            ('conflict', '2024-01-01', '2024-01-02', 'Open', 'Bins'),
        ])
        self.assertEqual(result['audit'], {
            'source_rows': 8, 'bad_open': 1, 'outside_year': 1,
            'invalid_outcome': 5, 'scored_rows': 1,
        })

    def test_duplicate_id_fails_instead_of_inflating_counts(self):
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.analyze_rows([
                ('same', '2024-01-01', '', 'Open', 'Bins'),
                ('same', '2024-01-02', '', 'Open', 'Bins'),
            ])

    def test_small_types_stay_in_totals_but_not_type_table(self):
        result = self.analyze_rows([
            ('a', '2024-03-01', '', 'Open', 'Bins'),
            ('b', '2024-03-02', '', 'Open', 'Bins'),
            ('c', '2024-03-03', '', 'Open', 'Street'),
        ], floor=2)
        self.assertEqual([group['label'] for group in result['types']], ['Bins'])
        self.assertEqual(result['overall']['requests'], 3)
