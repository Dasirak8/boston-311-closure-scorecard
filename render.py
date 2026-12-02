"""Render an accessible, self-contained SVG from aggregate counts only."""
from xml.sax.saxutils import escape


def svg(report):
    overall, months, types = (report[name] for name in ('overall', 'months', 'types'))
    teal, ink, muted, warm = '#00796d', '#162e3f', '#4e6373', '#a84b25'
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 566" '
             'role="img" aria-labelledby="title description">',
             '<title id="title">Boston 311 closure scorecard</title>',
             '<desc id="description">2024 request totals, seven- and thirty-day closure rates, '
             'seven-day rates by opening month and five request types with the highest number '
             'not closed within seven days. The README and summary JSON contain the values.</desc>',
             '<g font-family="system-ui, Segoe UI, sans-serif">']

    def rect(x, y, width, height, fill, radius=0):
        parts.append(f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height:g}" '
                     f'rx="{radius}" fill="{fill}"/>')

    def text(x, y, label, *, size=16, fill=ink, weight=400, anchor='start'):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                     f'text-anchor="{anchor}" fill="{fill}">{escape(str(label))}</text>')

    def percent(key):
        return f"{overall[key] / overall['requests']:.1%}"

    rect(0, 0, 1120, 566, '#f0f5f6', 16)
    rect(0, 0, 1120, 100, '#122c3c', 16)
    rect(0, 80, 1120, 20, '#122c3c')
    text(28, 32, 'CIVIC OPERATIONS  /  2024 OPENING COHORT', size=13, fill='#a2ddd4', weight=700)
    text(28, 74, 'Boston 311 closure scorecard', size=34, fill='white', weight=700)
    for index, (label, value) in enumerate((('Recorded requests', f"{overall['requests']:,}"),
                                            ('Closed by day 7', percent('closed_7d')),
                                            ('Closed by day 30', percent('closed_30d')))):
        x = 22 + index * 364
        rect(x, 117, 348, 85, 'white', 12)
        text(x + 17, 144, label, size=14, fill=muted, weight=650)
        text(x + 17, 183, value, size=31, weight=700)

    rect(22, 218, 526, 292, 'white', 12)
    text(39, 251, 'Share closed in 7 days', size=21, weight=700)
    text(39, 275, 'By month the request opened', size=14, fill=muted)
    for value in (0, 25, 50, 75, 100):
        y = 458 - value * 1.56
        rect(82, y, 440, 1, '#dce6e9')
        text(74, y + 4, f'{value}%', size=11, fill=muted, anchor='end')
    labels = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
    for row in months:
        number = int(row['label'][-2:]) - 1
        x = 90 + number * 36
        rate = row['closed_7d'] / row['requests']
        height = 156 * rate
        rect(x, 458 - height, 22, height, teal, 2)
        text(x + 11, 481, labels[number], size=11, fill=muted, anchor='middle')

    rect(564, 218, 534, 292, 'white', 12)
    text(581, 251, 'Most requests not closed in 7 days', size=21, weight=700)
    text(581, 275, 'Top five types by count, not by rate', size=14, fill=muted)
    top = types[:5]
    maximum = max((row['past_7d'] for row in top), default=0) or 1
    for index, row in enumerate(top):
        y = 309 + index * 40
        text(581, y, row['label'], size=14, weight=650)
        text(1075, y, f"{row['past_7d']:,}", size=14, fill=warm, weight=700, anchor='end')
        rect(581, y + 8, 494, 7, '#f3e6df', 3)
        rect(581, y + 8, 494 * row['past_7d'] / maximum, 7, warm, 3)
    text(24, 544, 'Source: Analyze Boston, 2024 legacy 311 file. Thresholds are analytical, not city service targets.',
         size=13, fill=muted)
    parts.append('</g></svg>\n')
    return '\n'.join(parts)
