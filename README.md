# OPC Radar

<p align="center">
  <img src=".github/readme/banner.webp" alt="OPC Radar homepage hero" width="100%">
</p>

<p align="center">
  [![Live](https://img.shields.io/badge/live-radar.incidental.site-2f4f3e?style=flat-square)](https://radar.incidental.site/)
  ![Updates](https://img.shields.io/badge/updates-hourly-5a4a32?style=flat-square)
  ![License](https://img.shields.io/badge/license-see_sources-555555?style=flat-square)
</p>

An opportunity radar for one-person companies: public launches, tools, discussions and curated deals, each on its own page, with titles and summaries in ten locales.

**Live site:** [https://radar.incidental.site/](https://radar.incidental.site/)

This snapshot contains **921 items** (refreshed 30 November 2026, 00:18 America/New_York). Individual item pages live under `/item/<id>/`.


## Screenshots

<p align="center">
  <img src=".github/readme/desktop-light.webp" alt="OPC Radar on a desktop, light theme" width="78%">
  &nbsp;
  <img src=".github/readme/mobile-light.webp" alt="OPC Radar on a phone, light theme" width="20%">
</p>

<p align="center">
  <img src=".github/readme/desktop-dark.webp" alt="OPC Radar on a desktop, dark theme" width="78%">
</p>


## Highlights

- A homepage with featured and grouped items rather than a single flat list
- A dedicated page for every item, with hreflang across ten locales
- Each row keeps a pointer to the original source
- `/llms.txt` and per-locale sitemaps

## Data sources and licences

The refresh script pulls, best-effort, from:

- GitHub Search (topic queries and “new this week”)
- Hacker News (AI/LLM/agent, Show HN, Launch HN, and the front page)
- Hugging Face trending
- Lobsters
- DEV

…and merges curated deals and ideas from `scripts/curated.json`. The site summarises and links; it does not relicense the original posts. Rights remain with their authors and publishers.

## Tech stack

- Static site in `site/` (GitHub Pages) with the custom domain `radar.incidental.site`
- Python refresh pipeline (`scripts/refresh.py`) and offline translation via Argos Translate and OpenCC (cache: `scripts/i18n_cache.json`)
- Optional `GITHUB_TOKEN` only to raise GitHub API rate limits

## Auto-update

- `refresh.yml` runs **at minute 17 every hour** (`17 * * * *`)
- `digest.yml` runs a morning/evening tech digest at **23:30 and 01:30 UTC**
- `keepalive.yml` runs monthly (`19 8 1 * *`) so scheduled Actions are not disabled
- Translation is offline. On failure the previous `site/data/items.json` is kept

## Languages

Simplified Chinese, Traditional Chinese, English, Japanese, Korean, Malay, Vietnamese, French, Spanish and German.
