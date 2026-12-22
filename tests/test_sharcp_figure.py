"""FIG. R03.1 data checks: provenance, band consistency and validation counts with the published calibration."""
import json
import re
import math
from pathlib import Path
import unittest

ROOT = Path(__file__).parents[1]
DATA = json.loads((ROOT / 'assets/data/figures/sharcp-ecp-validation.json').read_text(encoding='utf8'))


class SharcpFigureDataTests(unittest.TestCase):
    def test_provenance_is_pinned_and_shown(self):
        commit = DATA['source']['commit']
        self.assertRegex(commit, r'^[0-9a-f]{40}$')
        # Includes read the commit from _data/figure_sources.yml; it must match the data file.
        sources = (ROOT / '_data/figure_sources.yml').read_text(encoding='utf8')
        pinned = re.search(r'^sharcp_figure:\n  repository: [^\n]+\n  commit: ([0-9a-f]{40})$', sources, re.M)
        self.assertIsNotNone(pinned)
        self.assertEqual(pinned.group(1), commit)
        self.assertIn('site.data.figure_sources.sharcp_figure', (ROOT / '_includes/sharcp_figure.html').read_text(encoding='utf8'))

    def test_three_criteria_share_the_same_tests(self):
        self.assertEqual(set(DATA['criteria']), {'FI', 'FS', 'SWT'})
        counts = {(len(c['calibration']), len(c['validation'])) for c in DATA['criteria'].values()}
        self.assertEqual(counts, {(165, 55)})

    def test_band_is_the_scripts_two_sigma_band(self):
        for key, c in DATA['criteria'].items():
            self.assertLess(c['b'], 0, key)
            self.assertAlmostEqual(c['A_plus'] / c['A'], math.exp(DATA['nsigma'] * c['std_ln']), delta=1e-6 * c['A_plus'] / c['A'])
            self.assertAlmostEqual(c['A_minus'] / c['A'], math.exp(-DATA['nsigma'] * c['std_ln']), delta=1e-6)

    def test_curves_are_the_published_calibration(self):
        # master_curve_bounds.csv of 10.5281/zenodo.23501052: k, r_c [mm], lower, median and upper parameter at 2e6 cycles.
        published = {
            'FI': (0.1, 0.0730721442885771, 99.1124213251429, 165.781203572869, 277.295288427153),
            'FS': (0.5, 0.0435430861723446, 0.00135701309083302, 0.00256202082498454, 0.00483705776458285),
            'SWT': (None, 0.0590581, 0.355364289188546, 1.03421237954368, 3.00985574111503),
        }
        self.assertEqual(DATA['source']['calibration_doi'], '10.5281/zenodo.23501052')
        for key, (k, rc, *values) in published.items():
            c = DATA['criteria'][key]
            self.assertEqual((c['parameter_k'], c['rc_mm']), (k, rc), key)
            for name, value in zip(('A_minus', 'A', 'A_plus'), values):
                self.assertAlmostEqual(c[name] * 2e6 ** c['b'] / value, 1, places=6, msg=f'{key} {name}')
            # T(10-90 %) follows from the scatter: exp(2 * 1.2816 * s).
            self.assertAlmostEqual(c['T_10_90'], math.exp(2 * 1.2815515655 * c['std_ln']), delta=2e-3)

    def test_headline_counts_match_the_data(self):
        inside = {key: c['validation_inside_band'] for key, c in DATA['criteria'].items()}
        for lang in ('en', 'it'):
            items = json.loads((ROOT / f'_data/i18n/{lang}/research_glance.json').read_text(encoding='utf8'))['items']
            text = next(i['text'] for i in items if i['anchor'] == 'sharcp-ecp')
            self.assertEqual([int(n) for n in re.findall(r'\b\d{2}\b', text)], [inside['FS'], inside['FI']], text)

    def test_inside_band_count_matches_points(self):
        for key, c in DATA['criteria'].items():
            inside = sum(c['A_minus'] * p['N'] ** c['b'] <= p['P'] <= c['A_plus'] * p['N'] ** c['b'] for p in c['validation'])
            self.assertEqual(inside, c['validation_inside_band'], key)

    def test_values_are_physical(self):
        for key, c in DATA['criteria'].items():
            self.assertTrue(0 < c['rc_mm'] < 1, key)
            for p in c['calibration'] + c['validation']:
                self.assertGreater(p['N'], 0)
                self.assertGreater(p['P'], 0)
                self.assertIn(p['mode'], ('MI', 'MIII'))


if __name__ == '__main__':
    unittest.main()
