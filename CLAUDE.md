# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Academic website of Andrea Chiocca (University of Pisa): Jekyll 4 + a heavily customised al-folio theme, bilingual EN/IT, deployed by GitHub Pages from `master`. `README.md` has the content map and the editorial rules for publications, teaching, the research-output catalogue and laboratory data; read the relevant section before editing content. Planning documents: `docs/site-audit.md`, `docs/site-roadmap.md`, `docs/seo.md`.

## Commands

The Ruby, bibtex and Liquid toolchain needs a UTF-8 locale; without it the build fails with `invalid byte sequence in US-ASCII`.

```sh
export LANG=C.UTF-8 LC_ALL=C.UTF-8
bundle install
bundle exec jekyll serve                                  # local preview
JEKYLL_ENV=production bundle exec jekyll build --trace    # what CI builds
```

Checks run by `.github/workflows/build.yml`, in this order:

```sh
bundle exec ruby scripts/check_cache_bust.rb
bundle exec ruby scripts/check_localization.rb
bundle exec ruby scripts/check_recent_publications.rb
python -m unittest discover -s tests -v                   # source-level tests
python scripts/verify_site.py _site                       # links, metadata, SEO, sitemap + browser checks
python scripts/verify_languages.py _site
python scripts/verify_research_atlas.py _site
python scripts/verify_outputs_atlas.py _site
python scripts/verify_teaching_thesis_editorial.py _site
```

To run a single test: `python -m unittest tests.test_damage_sphere -v`, or `python -m unittest tests.test_research_catalogue.DiscoveryTests.<name>`.

`scripts/verify_site.py` drives a headless Chromium through `scripts/check_browser.py` (DevTools protocol, needs `pip install websocket-client`; without it the checks are skipped locally, while `REQUIRE_BROWSER_CHECKS=1` makes CI fail), at 375, 390, 768 and 1280 px and in landscape. Where CDNs are blocked (jQuery and Bootstrap are loaded from jsdelivr), it reports a few environment-only errors on `master` too, for example "mobile CV contents must not overlay the introduction". Compare against a `master` build before treating a browser error as yours; CI is authoritative.

`bundle-audit` and `npm audit` also run in CI. New Ruby advisories can turn every open PR red at once; fix them with `bundle lock --update <gem> --conservative`.

## Previews and PRs

Every same-repository PR against `master` deploys to `https://pr-<N>.academic-website-preview.pages.dev/` (`.github/workflows/preview.yml`, Cloudflare Pages, `noindex`). The owner reviews changes there. A PR must target `master` to get a preview; stacked branches still open their PR against `master`.

## Architecture

**Localisation (`_plugins/localization.rb`).** Italian pages are not separate files. For every page or document whose `translation_key` is listed in `academic_languages` (`_config.yml`), the generator clones it to `/it/...`, merging the front matter from `_data/i18n/it/pages.json`. That file must contain a `description` for each key, and any extra key there, such as `seo_title`, is copied too.
- Short UI strings use `{{ "English text" | t }}`. The English text is the key in `_data/i18n/{en,it}/ui.json`, and both files must have the same key set. A missing Italian key is a fatal build error.
- Long passages use `{% locale key %}English…{% endlocale %}`, with the Italian text in `_data/i18n/it/texts.json`.
- Data records are localised through `localized_record: '<group>'`, using `_data/i18n/it/<group>.json` keyed by record id.
- Institution names use `institution_display` (`_data/i18n/it/institutions.json`). Do not add institution names as `_data/i18n/*/ui.json` keys: `scripts/verify_languages.py` flags any `ui.json` key that appears untranslated on an Italian page, even inside bibliography data.
- `local_url` maps EN paths to their IT routes.

**Data-driven pages.** Most content is rendered from `_data/*.json` and `assets/json/resume.json` (JSON Resume: positions and projects). Record `id` values double as public URL anchors (for example `#github-achiocca1-ECP`): keep them stable even when the underlying repository moves.

**Research-output catalogue.** `_data/research_outputs.json` is a reviewed snapshot refreshed by `scripts/sync_research_outputs.py`. That script needs GitHub and Zenodo API access; without it, edit the snapshot by hand together with `_data/catalogue_status.json`. Repository identity ignores which owned account (`achiocca1`, `andreachiocca`) holds a repo, so transfers keep cards and exclusions. `_data/catalogue_exclusions.json` must keep FatPy, Moloch, Awesome-CV and the website excluded.

**Publications.** Publications come from `_bibliography/PersonalPub.bib` via jekyll-scholar and `_layouts/bib.html`. `_plugins/recent-publications.rb` picks the five homepage papers. `_plugins/publication-pages.rb` builds one English page per entry at `/publications/<key>/` (`_layouts/publication.html`, `_includes/citation_metadata.html` with the `citation_*` tags for Google Scholar), linked from the title in every list; `tests/test_publication_pages.py` and `scripts/verify_site.py` check them. Keys are public URLs: keep them stable.

**Styles.** `assets/css/main.scss` imports the theme, then per-section editorial partials, and `_sass/_design_system.scss` **last**; a test enforces this. The design system owns the tokens: neutral off-white background (`#fafaf9`), editorial blue accent `#2869a7` (`#8bbce9` in dark mode), and `--font-sans` / `--font-serif` / `--font-mono` for the self-hosted Inter, Source Serif 4 and JetBrains Mono in `assets/fonts/` (OFL). The theme sets `--global-*` variables on `html[data-theme='dark']`, so dark-mode overrides must be repeated in that selector. The base theme colours every `span`, `div` and `p` with `--global-text-color`, so text on dark panels needs an explicit `color: inherit` (use `:where()` to keep specificity low). Content does not fade in on scroll (owner decision); the data figures keep their own entry motion, opacity and transforms inside the figure only, because transforms on page blocks break the browser tests' 44 px touch-target measurements.

**Figures generated from research code.** FIG. T01, the Findley damage sphere on the Thesis page (`_includes/damage_sphere.html`, `assets/js/damage-sphere.js`), only draws `assets/data/figures/damage-sphere-findley.json`. That data is produced offline by `scripts/generate_damage_sphere.py`, which calls the owner's `multifat` library (multiaxial-fatigue, pinned commit) once per plane. Never reimplement fatigue criteria in the browser. Regenerating needs `pip install git+https://github.com/andreachiocca/multiaxial-fatigue@<commit>`. `tests/test_damage_sphere.py` checks the data against closed-form Findley solutions. FIG. R03.1, the ECP master curves for sharp notches in Research chapter 02 (`_includes/sharcp_figure.html`, `assets/js/sharcp-figure.js`), draws `assets/data/figures/sharcp-ecp-validation.json`. That file is produced by `scripts/generate_sharcp_figure.py`, which takes the radii, k and master curves published with the article (Zenodo 10.5281/zenodo.23501052, never refitted: the public inputs do not return them exactly) and runs the owner's sharCP scripts at a pinned commit to evaluate every test at those radii; `tests/test_sharcp_figure.py` checks the published constants, the band and the counts quoted in the headline. Part of its experimental data comes from third-party literature, so publication needs the owner's agreement. FIG. R02.1, SeAn-CP search paths on the FS_ext sphere in Research chapter 01 (`_includes/seancp_sphere.html`, `assets/js/seancp-sphere.js`), draws `assets/data/figures/seancp-paths-fs-ext.json`, produced by `scripts/generate_seancp_sphere.py` with the owner's `seancp` package (pinned commit): `evaluate_fs_ext` field, `seancp_fs_ext` paths and `full_plane_scan` reference on Phase 3 load cases; `tests/test_seancp_sphere.py` checks it against the SeAn-CP Phase 3 reference table. FIG. R02.2, multifat criteria × materials in Research chapter 01 (`_includes/multifat_comparison.html`, `assets/js/multifat-comparison.js`), draws `assets/data/figures/multifat-comparison.json`, produced by `scripts/generate_multifat_comparison.py`: it runs `multifat-pipeline --all` on the repository's workbooks and keeps the load-equivalent error e_L of assessment observations only, with each criterion's declared complexity facets (inputs, life law, material constants) shown beside it, not folded into a score; materials assessed by fewer than 10 criteria are left out and listed in `excluded_materials` (repeat their names in the EN/IT `provenance`, a test checks it); `tests/test_multifat_comparison.py` checks structure and band consistency. FIG. R04.1, the Rosenthal map of welding and metal AM in Research chapter 03 (`_includes/rosenthal_map.html`, `assets/js/rosenthal-map.js`), draws `assets/data/figures/rosenthal-process-map.json`, produced by `scripts/generate_rosenthal_map.py` from the owner's two literature workbooks of Moda et al. 2022 (`--workbook` for AM, `--welding` for welding, sheet `Parametri`): it recomputes Ũ and P̃ from the raw columns, checks them against the workbooks, keeps welding rows marked `Da tenere = SI`, leaves out EBM and friction stir welding, and stores the exact isotherm of each point; `tests/test_rosenthal_map.py` checks the paper's Eqs. (2), (6), (9)–(12) and (22). FIG. R05.1, hybrid SPR joints in fatigue in Research chapter 04 (`_includes/spr_fatigue.html`, `assets/js/spr-fatigue.js`), draws `assets/data/figures/spr-fatigue.json`, collected by `scripts/generate_spr_fatigue.py` from the `fatigue_assessment_output` folder of the owner's SPR manuscript (in preparation), with one author-confirmed raw-data correction (`FA_CONFIRMED`); `tests/test_spr_fatigue.py` checks the S–N fits. These two figures come from files the owner supplied, not from a repository, so they have no `figure_sources.yml` pin and are regenerated by hand when the owner sends new files. The "Results at a glance" strip at the top of Research (`_includes/research_glance.html`, text in `_data/i18n/{en,it}/research_glance.json`) has one card per data figure with a one-line result; `tests/test_research_glance.py` keeps it in step with the figures, so update its result lines when a figure's data change. Research data figures are bound to their chapter through the `figures` list in `_data/research_areas.json` (rendered by `_includes/research_area_panel.html`) and are numbered after the chapter illustration they follow. Pinned source commits live in `_data/figure_sources.yml`; includes read them from there and each figure's test checks they match its JSON. `scripts/refresh_figures.py` compares every pin with the source repository's default branch, reruns the generator of each figure whose source moved (recipes in `RECIPES`) and updates the pin; figures are independent, so an unreachable source or a failing generator keeps that figure's data and pin while the others still reach the PR, and the workflow run then ends red; `.github/workflows/refresh-figures.yml` runs it weekly, on `workflow_dispatch` or on a `research-code-updated` `repository_dispatch`, and opens the `automation/refresh-figures` PR. PRs opened with `GITHUB_TOKEN` trigger no workflows, so it dispatches `build.yml` and `preview.yml` itself. A new figure generated from a repository needs an entry in both `figure_sources.yml` and `RECIPES`. FIG. 01 on the homepage (`_includes/home_visual.html`, `assets/js/stress-visual.js`) is an illustrative stress element, not data. `tools/generate_og_image.js` renders the Open Graph card from the built FIG. 01.

**SEO.** The site has no visitor analytics (owner decision; `tests/test_seo_metadata.py` enforces it). `_includes/metadata.html` computes one title for `<title>`, `og:title` and `twitter:title`: `seo_title` on the home page, a course-materials suffix on `_projects` pages, otherwise `Page | Andrea Chiocca`. `scripts/verify_site.py` requires every sitemap page to have a unique title and a description of 50–160 characters (front matter `description`, `seo_description` for course pages, `_data/i18n/it/pages.json` for Italian). `sitemap.xml` is generated in Liquid; set `sitemap: false` on non-indexable pages.

## Content constraints enforced by checks

These are deliberate owner decisions, encoded in `scripts/verify_site.py`, `scripts/check_browser.py` and `tests/`. Change them only with the owner's agreement.
- **Research summaries.** `_data/research_areas.json` summaries must be 20–45 words.
- **Thesis page.** It must keep the placement qualifications "project availability", "host-institution acceptance", "funding and mobility" and "suitable datasets".
- **Laboratory page.** It must keep "departmental", "laboratory staff", "technical feasibility" and "institutional procedures".
- **Home page.** The group appears as "Gruppo di Costruzione di Macchine" with "DICI" in `#research-environment`.
- **Navigation.** The Teaching submenu lists only the Teaching overview and Thesis opportunities. Courses are reached from `/teaching/`. The Research submenu lists only separate pages (Research overview, Publications, Software and research data, Laboratory); sections of the Research page are reached from its quick links.

Owner preferences: concise text (one sentence per idea), visuals generated from the original research code, minimal design, the blue accent, and scientific accuracy over embellishment. Avoid generic "AI template" patterns: no decorative arrows on links, no "·" separators in running text, no eyebrow labels or numbered section prefixes ("01 /"), no visible figure numbers (internal ids live in `data-fig`), no scroll fade-ins, no coloured left borders, no decorative heading icons, no card boxes where an open list with hairlines will do. Italian is the working language with the owner. Code comments are in English.

## Keeping this file current

Update `CLAUDE.md` in the same PR whenever a change moves or renames a referenced file, adds or removes a CI check or workflow step, changes how pages, translations or generated figures are built, or changes an owner-agreed constraint above. `tests/test_claude_md.py` fails when a file path, script or test module cited here no longer exists; it cannot detect a description that has become inaccurate, so review the affected section too.
