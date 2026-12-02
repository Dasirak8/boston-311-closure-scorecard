import unittest
from xml.etree import ElementTree

from render import svg


class RenderTests(unittest.TestCase):
    def test_svg_is_valid_xml_with_escaped_category_label(self):
        data = {'overall': {'requests': 10, 'closed_7d': 5, 'past_7d': 5, 'closed_30d': 8},
                'months': [{'label': '2024-01', 'requests': 10, 'closed_7d': 5}],
                'types': [{'label': 'Streets & Signs', 'past_7d': 5}]}
        root = ElementTree.fromstring(svg(data))
        words = ' '.join(root.itertext())
        self.assertIn('Streets & Signs', words)
        self.assertIn('50.0%', words)
        self.assertIn('80.0%', words)
