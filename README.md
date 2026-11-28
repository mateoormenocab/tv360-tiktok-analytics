# TV360 TikTok Analytics

Marketing & Growth Analytics case study for **TV360**, Bitel's streaming platform in Peru.

## The story

I joined TV360's marketing team in January 2025. I reviewed what competitors were posting and how TV360's past posts performed, changed the TikTok strategy around Peruvian series, and measured the results from January to March 2025.

- Peruvian series were 36% of organic posts but earned **72% of organic views** (52% even without their two most-viewed posts).
- The typical organic post went from **1,036 to 1,430 views**, and engagement from **3.0% to 4.1%**.
- The account grew from **9,727 to 17,600 followers (+80.9%)**, a total that includes paid activity.
- **2 of 3 competitors** show the same pattern: entertainment clips beat promotional posts (Netflix is inconclusive).

**Companion dashboard:** [Google Sheets](https://docs.google.com/spreadsheets/d/1i_yfnWEfMTMbnEe857XRcEaQJKxEeHBrZFB_VUPHrlU/edit?usp=sharing) with native pivot tables on the 89 TV360 posts. All key figures match the notebooks.

## Data

- **TV360 posts:** 89 posts from the @tv360pe analytics export (15 Oct 2024 – 16 Mar 2025), shared with the company's permission.
- **TV360 account report:** monthly account totals for Dec 2024 – Mar 2025.
- **Competitor benchmark:** 431 public 2024 posts by Netflix Latinoamérica, América Televisión and Latina, collected with Apify in October 2026 for this portfolio. In January 2025 the competitor review was qualitative.

## Project structure

```
TV360_TikTok_Analytics.ipynb      The story: competitors, starting point, decisions, results
01_data_preparation.ipynb         Cleaning, quality checks, labels, label audit and Google Sheet cross-check
src/extract_benchmark.py          Benchmark collection with Apify (optional, disabled by default)
figures/                          The four charts of the main notebook (PNG)
data/
  tv360_posts_clean.csv           TV360 posts with content type, title and paid flag (from 01_data_preparation)
  benchmark_labeled.csv           Competitor posts with their category (from 01_data_preparation)
  tv360_account_growth.csv        Monthly account totals
  tv360_tiktok_original.csv       TV360 analytics export, unchanged (checked by SHA-256)
  tv360_paid_posts.csv            IDs of the posts flagged as paid
  tv360_content_labels.csv        Content type per TV360 post
  content_labels.csv              Category per benchmark post
  label_audit_sample.csv          40 benchmark posts for a blind manual check of the AI labels
  raw/                            Raw Apify responses
  runs_log.csv                    Cost log of every Apify run (~$2 in total)
requirements.txt
.env.example                      Template for the Apify token (only needed to re-collect)
```

## How to run

Tested with Python 3.12 on Windows.

```bash
python -m venv .venv
.venv/Scripts/activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
jupyter notebook
```

Open `TV360_TikTok_Analytics.ipynb` and run all cells: it only loads the clean files in `data/`. To rebuild those files, run `01_data_preparation.ipynb` first. Neither notebook calls an API.

Re-collecting the benchmark is optional: `src/extract_benchmark.py` has `RUN_EXTRACTION = False` by default and needs `APIFY_TOKEN` in `.env`.

**Case study:** [Data-Driven Organic Growth on TikTok](https://mateoormenocab.github.io/portfolio/work/tv360-organic-growth/) in my portfolio.

## Tools

Python (pandas, matplotlib) in Jupyter · Apify (`clockworks/tiktok-profile-scraper`) · Google Sheets.

## Limitations

- The competitor benchmark was rebuilt in October 2026 and labeled from captions with AI assistance; it gives direction, not targets. A blind manual audit of 40 labels is pending.
- Results are associations: new catalog titles and TikTok's algorithm may explain part of them.
- The samples are small: 89 TV360 posts over five months.
- Follower totals include paid activity, and March 2025 account values appear rounded.
