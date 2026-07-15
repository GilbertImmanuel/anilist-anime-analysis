# Anime Analytics Dashboard

Pulls anime data from the AniList GraphQL API, models it into a clean star schema, runs real analysis on it, and presents the results in a dark, interactive Tableau dashboard.

**Live dashboard:** [Anime Analytics Dashboard on Tableau Public](https://public.tableau.com/app/profile/gilbert.immanuel3630/viz/AnimeAnalyticsDashboard_17841098061660/Overview)

![Overview dashboard](assets/screenshots/overview.png)

![Deep dive dashboard](assets/screenshots/deep_dive.png)

## The question

What actually predicts whether an anime is well liked, and which corners of the medium are good but overlooked? Concretely: does the source material a show is adapted from move its score, how have scores shifted over 25 years, which studios and formats punch above their weight, and where do the hidden gems sit.

## Findings

All scores are AniList's `average_score` on a 0 to 100 scale. Only the 12,115 titles that carry a score feed the score numbers below; nothing is imputed.

- **Source material predicts score, and it is not noise.** Light novel adaptations lead at a mean of 67.2, with manga close behind at 65.9. Visual novels and originals trail near 57 to 58. A Kruskal-Wallis test across the six source categories rejects the idea that they share one distribution (H = 1560, p < 0.001), and the effect is moderate rather than trivial (epsilon-squared = 0.13). So where a show comes from carries real information about how it scores.
- **The loved-but-overlooked genre is Slice of Life.** The genres that score highest, Thriller, Drama, and Mystery, are also among the most popular, so they are well known rather than hidden. Crossing the genre-level median score against median reach, the one genre that lands in the high-score, low-reach corner is Slice of Life (avg 65.2, median popularity 4,381 against a cross near 5,700).
- **Scores have drifted up, but read the line with care.** Median score climbs from about 57 in the early 2000s to about 66 across 2023 to 2025. Newer titles are younger and fewer people have rated them, and 2026 is a partial year, so this is drift plus recency bias, not proof that anime is objectively getting better.
- **A few studios clearly beat the pack.** Against a global mean near 61.5 and limited to studios with at least 10 scored titles as the main studio, a small group runs 12 to 15 points ahead (CygamesPictures +14.8, Shuka +14.6, Studio Bind +13.2) and a small group trails by 10 or more (Kachidoki Studio -16.7, Imageworks Studio -11.3, DLE -11.1).
- **The one to two cour formats carry the best typical scores.** Median score is lowest for single-episode entries (60) and very short runs (59), climbs through the one-cour range (65 for 7 to 13 episodes), and peaks in the two-cour band at 66 for 14 to 26 episodes.
- **1,175 titles are hidden gems**, scoring above the median while sitting below the median in popularity. Overall, scores cluster in a tidy hump between 55 and 70 around a median of 62.

## Data scope

The pull is bounded so the universe stays transparent and defensible. In scope: 15,039 titles with a format in TV, TV_SHORT, MOVIE, OVA, ONA, SPECIAL, a start year of 2000 onward, excluding anything not yet released. The exact filter lives in [src/config.py](src/config.py) and is applied in the AniList GraphQL query in [src/ingest.py](src/ingest.py). Source is the AniList public API at https://graphql.anilist.co (no key needed).

## Method

The build runs in stages, each re-runnable from a clean clone.

- **Ingest** ([src/ingest.py](src/ingest.py)). Pages the AniList API one year at a time (AniList caps offset pagination at 5,000 results, so a single sorted query cannot reach the whole set), caches each year to `data/raw/`, and de-duplicates by id. A re-run without `--refresh` reads the cache and makes no network calls.
- **Model** ([src/transform.py](src/transform.py)). Flattens the raw JSON into a star schema: one `fct_anime` row per title, dimensions for source, date, genre, and studio, and two bridge tables for the many-to-many genre and studio links. Genres and studios live in bridges, not comma-joined cells, so aggregations never double count. Quality checks assert unique primary keys and no orphan foreign keys.
- **Analyze** ([src/analysis.py](src/analysis.py)). Builds one pre-aggregated table per chart in `data/processed/analysis/`. The source-versus-score claim is backed by a Kruskal-Wallis test with an epsilon-squared effect size rather than eyeballing.
- **Present** ([tableau/build_checklist.md](tableau/build_checklist.md)). Eight charts across two dark tabs in Tableau Public, an Overview that answers the headline questions and a Deep dive for the title-level detail. The checklist records the build step by step, since that part is manual GUI work.

A few honest caveats carried through the analysis: about one title in five has no score yet, so `has_score` gates the score charts instead of imputing zeros; popularity is a reach proxy from AniList list counts, not viewership; and the score-over-years trend is annotated for recency and survivorship bias rather than presented as settled.

## How to run

```
pip install -r requirements.txt
python src/ingest.py        # pulls from AniList and caches to data/raw/
```

Then run the notebooks in order: `notebooks/01_ingest_check.ipynb`, `02_transform.ipynb`, `03_analysis.ipynb`. The first pull pages through the API and writes `data/raw/anime_raw.json`; every run after that reads the cache and makes no network calls, so the rest of the project works offline. Pass `--refresh` to force a fresh pull. The processed and analysis CSVs are committed, so the notebooks and the Tableau workbook open without a re-pull.

## Links

- Live dashboard: https://public.tableau.com/app/profile/gilbert.immanuel3630/viz/AnimeAnalyticsDashboard_17841098061660/Overview
- Data source: AniList public GraphQL API, https://graphql.anilist.co (docs at https://docs.anilist.co)
