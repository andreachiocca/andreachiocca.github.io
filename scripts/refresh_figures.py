"""Regenerate the figures computed from the owner's research code when a source repository changes.

For every entry of _data/figure_sources.yml this script reads the latest commit of the source
repository's default branch. When it differs from the pinned commit (or with --force), it clones
the repository at that commit, installs it, reruns the figure's own generator and updates the pin.
The generators call the original libraries; nothing is recomputed here.

Figures are independent: when a source is unreachable or a generator fails, that figure keeps its
data and pin, the others are still refreshed, and the script exits with PARTIAL_FAILURE.

    python scripts/refresh_figures.py --summary summary.md            # only figures with new commits
    python scripts/refresh_figures.py --force --only multifat_comparison

Run from a virtual environment: the source packages are installed into the current interpreter.
"""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / '_data/figure_sources.yml'
PARTIAL_FAILURE = 3  # exit code: at least one figure could not be checked or regenerated

# How each figure is rebuilt: what to install from the clone and how to call its generator.
RECIPES = {
    'damage_sphere': {'install': 'package', 'generator': ['scripts/generate_damage_sphere.py']},
    'seancp_sphere': {'install': 'package', 'generator': ['scripts/generate_seancp_sphere.py']},
    'sharcp_figure': {'install': 'requirements', 'generator': ['scripts/generate_sharcp_figure.py', '--sharcp', '{clone}']},
    'multifat_comparison': {'install': 'package', 'generator': ['scripts/generate_multifat_comparison.py', '--multifat', '{clone}']},
}


def run(cmd, **kw):
    print('+', ' '.join(map(str, cmd)), flush=True)
    return subprocess.run(cmd, check=True, text=True, **kw)


def read_sources():
    """Minimal reader for the flat two-level YAML written by this script (no PyYAML needed)."""
    entries, key = {}, None
    for line in SOURCES.read_text(encoding='utf8').splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if not line.startswith(' '):
            key = line.rstrip(':'); entries[key] = {}
        else:
            k, v = line.strip().split(': ', 1); entries[key][k] = v
    return entries


def write_pin(key, commit):
    text = SOURCES.read_text(encoding='utf8')
    pattern = re.compile(rf'(^{re.escape(key)}:\n  repository: [^\n]+\n  commit: )[0-9a-f]{{40}}', re.M)
    new, count = pattern.subn(lambda m: m.group(1) + commit, text)
    if count != 1:
        raise SystemExit(f'Could not update the pin of {key}')
    SOURCES.write_text(new, encoding='utf8')


def latest_commit(repository):
    out = run(['git', 'ls-remote', f'https://github.com/{repository}', 'HEAD'], capture_output=True).stdout.split()
    if not out or not re.fullmatch(r'[0-9a-f]{40}', out[0]):
        raise SystemExit(f'Cannot read the default-branch commit of {repository}')
    return out[0]


FAILURES = (subprocess.CalledProcessError, OSError, SystemExit)


def fail(rows, failed, key, repository, pinned, reason, exc):
    failed.append(key)
    rows.append(f'| {key} | `{repository}` | `{pinned[:7]}` kept | **{reason}** |')
    print(f'::warning::{key}: {reason} ({repository}): {exc}', flush=True)


def install(repository, commit, kind, folder):
    """Clone a source repository at a commit and install what its generators need."""
    clone = folder / repository.replace('/', '_')
    if clone.exists():  # left by a failed attempt of another figure of the same repository
        shutil.rmtree(clone)
    run(['git', 'clone', '--quiet', f'https://github.com/{repository}', str(clone)])
    run(['git', '-C', str(clone), 'checkout', '--quiet', commit])
    what = [str(clone)] if kind == 'package' else ['-r', str(clone / 'requirements.txt')]
    run([sys.executable, '-m', 'pip', 'install', '--quiet', *what])
    return clone


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--force', action='store_true', help='regenerate even if the pinned commit is current')
    ap.add_argument('--only', nargs='*', help='restrict to these figure keys')
    ap.add_argument('--summary', type=Path, help='write a Markdown summary of the refresh')
    args = ap.parse_args()
    sources = read_sources()
    unknown = set(sources) - set(RECIPES)
    if unknown:
        raise SystemExit(f'No recipe for {sorted(unknown)}')
    rows, changed, failed = [], [], []
    with tempfile.TemporaryDirectory() as tmp:
        clones, heads = {}, {}
        for key, entry in sources.items():
            if args.only and key not in args.only:
                continue
            repository, pinned = entry['repository'], entry['commit']
            try:
                if repository not in heads:
                    heads[repository] = latest_commit(repository)
            except FAILURES as exc:
                fail(rows, failed, key, repository, pinned, 'source unreachable', exc)
                continue
            latest = heads[repository]
            if latest == pinned and not args.force:
                rows.append(f'| {key} | `{repository}` | `{pinned[:7]}` | unchanged |')
                continue
            data = ROOT / entry['data'].lstrip('/')
            previous = data.read_bytes()
            try:
                if repository not in clones:
                    clones[repository] = install(repository, latest, RECIPES[key]['install'], Path(tmp))
                command = [sys.executable] + [part.format(clone=clones[repository]) for part in RECIPES[key]['generator']] + ['--commit', latest]
                run(command, cwd=ROOT)
                write_pin(key, latest)
            except FAILURES as exc:
                data.write_bytes(previous)  # never leave new data beside an old pin
                fail(rows, failed, key, repository, pinned, 'generation failed', exc)
                continue
            changed.append(key)
            rows.append(f'| {key} | `{repository}` | `{pinned[:7]}` → `{latest[:7]}` | regenerated |')
    report = ['| Figure | Source | Commit | Status |', '|---|---|---|---|', *rows]
    print('\n'.join(report))
    if args.summary:
        args.summary.write_text('\n'.join(report) + '\n', encoding='utf8')
    if changed:
        print('Regenerated:', ', '.join(changed))
    return PARTIAL_FAILURE if failed else 0


if __name__ == '__main__':
    sys.exit(main())
