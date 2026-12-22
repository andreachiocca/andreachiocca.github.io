"""Precompute FIG. R03.1 (ECP for sharp notches) from the published calibration and sharCP.

The website only draws the result. The control radii, k values, master curves and scatter are
those of the article's Zenodo supplement (PUBLISHED below) and are never refitted. sharCP's own
programs then evaluate Findley (FI), Fatemi-Socie (FS) and Smith-Watson-Topper (SWT) for every
test at those radii. No criterion is reimplemented here.

    git clone https://github.com/andreachiocca/sharCP && git -C sharCP checkout <commit>
    python -m pip install -r sharCP/requirements.txt
    python scripts/generate_sharcp_figure.py --sharcp sharCP --commit <commit>

Refitting the public sharCP inputs does not return the published coefficients exactly: with
global plane strain the Findley and SWT radii coincide, but A and b differ slightly, and no
plane-stress/plane-strain assignment by calibration series closes the gap. Hence the published
curves are used as they are. Calibration tests are evaluated with global plane strain in Mode I
(the only option of the calibration scripts); validation tests follow the plane-stress or
plane-strain folder that sharCP assigns to each geometry.
"""
import argparse
import csv
from datetime import date
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/data/figures/sharcp-ecp-validation.json'
NSIGMA = 2.0
CRITERIA = {
    'FI': {'name': 'Findley', 'k': '--kF', 'prefix': 'FI', 'cal': 'calibrate_findley.py', 'pred': 'predict_findley.py',
           'cal_args': ['--planeI', 'strain', '--rcsteps', '1'], 'rc_args': ('--rcmin', '--rcmax'), 'column': 'FI', 'tag': 'FINDLEY'},
    'FS': {'name': 'Fatemi–Socie', 'k': '--kFS', 'prefix': 'FS', 'cal': 'calibrate_fatemi_socie.py', 'pred': 'predict_fatemi_socie.py',
           'cal_args': ['--planeI', 'strain', '--rcsteps', '1'], 'rc_args': ('--rcmin', '--rcmax'), 'column': 'FS', 'tag': 'FS'},
    'SWT': {'name': 'Smith–Watson–Topper', 'k': None, 'prefix': 'FS',  # the SWT scripts reuse the FS macro prefix
            'cal': 'calibrate_swt.py', 'pred': 'predict_swt.py',
            'cal_args': ['--plane', 'strain', '--rc_steps', '1'], 'rc_args': ('--rc_min', '--rc_max'), 'column': 'SWT', 'tag': 'SWT'},
}
# calibrated_parameters.csv of the article's supplement (CC BY 4.0): optimum of each published scan.
SUPPLEMENT = '10.5281/zenodo.23501052'
ARTICLE = '10.1016/j.ijfatigue.2026.110109'
PUBLISHED = {
    'FI': {'rc_mm': 0.0730721442885771, 'k': 0.1, 'A': 5901.93017983877, 'b': -0.246223042937604, 'std_ln': 0.257207046696525, 'T_10_90': 1.93328699536658},
    'FS': {'rc_mm': 0.0435430861723446, 'k': 0.5, 'A': 0.135059844992172, 'b': -0.273279700717685, 'std_ln': 0.317755152076072, 'T_10_90': 2.25783514727833},
    'SWT': {'rc_mm': 0.0590581, 'k': None, 'A': 491.99918618, 'b': -0.42490746025, 'std_ln': 0.534126, 'T_10_90': 3.93128},
}


def run(script, args, cwd):
    env = dict(os.environ, MPLBACKEND='Agg')
    subprocess.run([sys.executable, str(cwd / 'scripts' / script), *args], cwd=cwd, env=env, check=True,
                   stdout=subprocess.DEVNULL)


def write_published_fit(path, prefix, fit):
    """Write the published curve in the macro format that sharCP's prediction scripts read."""
    macros = {'Rcmm': fit['rc_mm'], 'A': fit['A'], 'b': fit['b'], 'StdLn': fit['std_ln'], 'Nsigma': NSIGMA}
    lines = [f"% Best rc = {fit['rc_mm']!r} mm"] + [f'\\def\\{prefix}Fit{k}{{{v!r}}}' for k, v in macros.items()]
    path.write_text('\n'.join(lines) + '\n')


def calibration_points(caldir, tag):
    points = []
    for txt in sorted((caldir / 'Data').rglob(f'*_{tag}_*.txt')):
        mode, author = txt.relative_to(caldir / 'Data').parts[:2]
        with txt.open() as handle:
            next(handle)
            for line in handle:
                nf, value = line.split()[:2]
                points.append({'mode': mode, 'source': author, 'N': float(nf), 'P': float(value)})
    return points


def validation_points(preddir, column):
    rows = list(csv.DictReader(next(preddir.glob('prevision_points_*.csv')).open()))
    return [{'mode': r['Mode'], 'source': r['Author'], 'N': float(r['Nf']), 'P': float(r[column]),
             'location': r['Location'], 'alpha_deg': float(r['alpha_deg'])} for r in rows]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--sharcp', required=True, type=Path)
    ap.add_argument('--commit', required=True)
    args = ap.parse_args()
    repo = args.sharcp.resolve()
    figure = {'figure': 'FIG. R03.1', 'nsigma': NSIGMA,
              'source': {'repository': 'https://github.com/andreachiocca/sharCP', 'commit': args.commit,
                         'calibration_doi': SUPPLEMENT, 'article_doi': ARTICLE,
                         'settings': 'published r_c, k and master curves; calibration tests with global plane strain in Mode I'},
              'generated_on': date.today().isoformat(), 'criteria': {}}
    with tempfile.TemporaryDirectory() as tmp:
        for key, c in CRITERIA.items():
            caldir, preddir = Path(tmp) / 'cal' / key, Path(tmp) / 'pred' / key
            pub = PUBLISHED[key]
            k = [c['k'], repr(pub['k'])] if c['k'] else []
            radius = [arg for flag in c['rc_args'] for arg in (flag, repr(pub['rc_mm']))]  # one-point scan at the published r_c
            run(c['cal'], ['--root', 'data/calibration', '--outdir', str(caldir), *c['cal_args'], *radius, *k], repo)
            # The predictor must use the published curve, not the fit just written by the scan above.
            write_published_fit(next(caldir.glob('powerlaw_fit_*_all.tex')), c['prefix'], pub)
            run(c['pred'], ['--root', 'data/validation', '--calibdir', str(caldir), '--outdir', str(preddir), *k], repo)
            A, b, s = pub['A'], pub['b'], pub['std_ln']
            A_plus, A_minus = A * math.exp(NSIGMA * s), A * math.exp(-NSIGMA * s)
            cal, val = calibration_points(caldir, c['tag']), validation_points(preddir, c['column'])

            def inside(points):
                return sum(A_minus * p['N'] ** b <= p['P'] <= A_plus * p['N'] ** b for p in points)
            figure['criteria'][key] = {
                'name': c['name'], 'parameter_k': pub['k'], 'rc_mm': pub['rc_mm'],
                'A': A, 'b': b, 'std_ln': s, 'A_plus': A_plus, 'A_minus': A_minus, 'T_10_90': pub['T_10_90'],
                'calibration': cal, 'calibration_inside_band': inside(cal),
                'validation': val, 'validation_inside_band': inside(val),
            }
            print(f"{key}: rc={pub['rc_mm']:.4f} mm  T={pub['T_10_90']:.2f}  inside band: calibration {inside(cal)}/{len(cal)}, validation {inside(val)}/{len(val)}")
    OUT.write_text(json.dumps(figure, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf8')
    print('Wrote', OUT.relative_to(ROOT), f'{OUT.stat().st_size / 1024:.0f} kB')


if __name__ == '__main__':
    main()
