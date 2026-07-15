"""Build the analysis-ready tables behind each dashboard chart.

Reads the star schema from data/processed/ and writes one small, chart-shaped
CSV per analysis to data/processed/analysis/. Everything is deterministic. The
functions are pure and importable so the notebook can call them, show the
numbers, and write the findings in prose.

Run it as a script to build and write everything:

    python src/analysis.py

Scores are AniList's average_score on a 0-100 scale, kept as-is. Only titles
with a score (has_score) feed the score aggregations, so nothing is imputed.
"""

import json
import sys
from pathlib import Path

# Find the project root so "from src import ..." works from any directory.
_root = Path(__file__).resolve().parent
while not (_root / ".project-root").exists():
    if _root == _root.parent:
        raise FileNotFoundError("could not find .project-root above this file")
    _root = _root.parent
sys.path.insert(0, str(_root))

import numpy as np
import pandas as pd
from scipy import stats

from src import paths

# Set even though nothing here samples, so any later bootstrap stays reproducible.
SEED = 7

# A studio or a heatmap cell needs at least this many scored titles before it
# earns a place on a chart, so one lucky title cannot top a ranking.
MIN_STUDIO_TITLES = 10
MIN_CELL_COUNT = 10

# Episode bins follow the cour structure of TV anime. One cour is about 12-13
# episodes, two cours about 24-26.
EPISODE_BINS = [
    (1, 1, "1"),
    (2, 6, "2-6"),
    (7, 13, "7-13"),
    (14, 26, "14-26"),
    (27, 52, "27-52"),
    (53, None, "53+"),
]


def load_processed():
    """Read every processed CSV into a dict of DataFrames keyed by table name."""
    tables = {}
    for path in sorted(paths.PROCESSED.glob("*.csv")):
        tables[path.stem] = pd.read_csv(path)
    return tables


def episode_bin(n):
    """Return (label, order) for an episode count, or (None, None) if unknown."""
    if n is None or pd.isna(n):
        return None, None
    for order, (low, high, label) in enumerate(EPISODE_BINS):
        if n >= low and (high is None or n <= high):
            return label, order
    return None, None


def kruskal_epsilon_squared(h, n):
    """Epsilon-squared effect size for a Kruskal-Wallis H over n observations."""
    return h / (n - 1)


def _scored(fct):
    """Titles that actually have a score, the base for every score aggregation."""
    return fct[fct["has_score"]].copy()


def build_by_year(t):
    fct = t["fct_anime"]
    scored = _scored(fct)
    volume = fct.groupby("start_year").size().rename("title_count")
    scored_by_year = scored.groupby("start_year")["average_score"]
    out = pd.DataFrame(
        {
            "title_count": volume,
            "scored_count": scored_by_year.size(),
            "median_score": scored_by_year.median(),
            "mean_score": scored_by_year.mean().round(2),
        }
    ).reset_index().rename(columns={"start_year": "year"})
    out["scored_count"] = out["scored_count"].fillna(0).astype(int)
    return out.sort_values("year").reset_index(drop=True)


def build_volume_by_month(t):
    fct = t["fct_anime"]
    dim_date = t["dim_date"][["date_id", "month", "month_name"]]
    dated = fct.dropna(subset=["start_date_id"]).merge(
        dim_date, left_on="start_date_id", right_on="date_id"
    )
    out = (
        dated.groupby(["month", "month_name"]).size().rename("title_count").reset_index()
    )
    return out.sort_values("month").reset_index(drop=True)


def build_genre_quadrant(t):
    scored = _scored(t["fct_anime"])
    bridge = t["bridge_anime_genre"].merge(t["dim_genre"], on="genre_id")
    # title_count and median popularity over every title in the genre, average
    # score over the scored ones only.
    everything = bridge.merge(t["fct_anime"][["anime_id", "popularity"]], on="anime_id")
    counts = everything.groupby("genre_name").agg(
        title_count=("anime_id", "size"), median_popularity=("popularity", "median")
    )
    scored_join = bridge.merge(scored[["anime_id", "average_score"]], on="anime_id")
    avg = scored_join.groupby("genre_name")["average_score"].mean().round(2).rename("avg_score")
    out = counts.join(avg).reset_index()
    return out.sort_values("avg_score", ascending=False).reset_index(drop=True)


def build_source_comparison(t):
    scored = _scored(t["fct_anime"]).merge(t["dim_source"], on="source_id")
    g = scored.groupby("source_name")["average_score"]
    out = pd.DataFrame(
        {
            "count": g.size(),
            "mean_score": g.mean().round(2),
            "median_score": g.median(),
            "sem": g.sem().round(3),
        }
    ).reset_index()
    out["ci_low"] = (out["mean_score"] - 1.96 * out["sem"]).round(2)
    out["ci_high"] = (out["mean_score"] + 1.96 * out["sem"]).round(2)
    return out.sort_values("mean_score", ascending=False).reset_index(drop=True)


def source_test(t):
    """Kruskal-Wallis across the source categories, with epsilon-squared."""
    scored = _scored(t["fct_anime"]).merge(t["dim_source"], on="source_id")
    groups = [g["average_score"].values for _, g in scored.groupby("source_name")]
    h, p = stats.kruskal(*groups)
    n = len(scored)
    return {
        "statistic": round(h, 3),
        "p_value": p,
        "epsilon_squared": round(kruskal_epsilon_squared(h, n), 5),
        "n": n,
        "k": len(groups),
    }


def build_source_test(t):
    return pd.DataFrame([source_test(t)])


def build_hidden_gems(t):
    scored = _scored(t["fct_anime"])
    score_median = scored["average_score"].median()
    pop_median = scored["popularity"].median()
    scored["is_gem"] = (scored["average_score"] > score_median) & (
        scored["popularity"] < pop_median
    )
    cols = [
        "anime_id", "title_romaji", "title_english", "format", "average_score",
        "popularity", "favourites", "cover_image_url", "site_url", "is_gem",
    ]
    out = scored[cols].rename(columns={"title_romaji": "title"})
    return out.sort_values("average_score", ascending=False).reset_index(drop=True)


def build_studio_performance(t):
    scored = _scored(t["fct_anime"])
    global_mean = scored["average_score"].mean()
    main = t["bridge_anime_studio"]
    main = main[main["is_main"]].merge(scored[["anime_id", "average_score"]], on="anime_id")
    g = main.groupby("studio_id")["average_score"]
    perf = pd.DataFrame({"count": g.size(), "avg_score": g.mean().round(2)}).reset_index()
    perf = perf[perf["count"] >= MIN_STUDIO_TITLES]
    perf["delta_vs_global"] = (perf["avg_score"] - global_mean).round(2)
    perf = perf.merge(
        t["dim_studio"][["studio_id", "studio_name", "is_animation_studio"]], on="studio_id"
    )
    cols = ["studio_id", "studio_name", "is_animation_studio", "count", "avg_score", "delta_vs_global"]
    return perf[cols].sort_values("delta_vs_global", ascending=False).reset_index(drop=True)


def build_genre_season(t):
    scored = _scored(t["fct_anime"]).dropna(subset=["season"])
    bridge = t["bridge_anime_genre"].merge(t["dim_genre"], on="genre_id")
    joined = bridge.merge(scored[["anime_id", "season", "average_score"]], on="anime_id")
    g = joined.groupby(["genre_name", "season"])["average_score"]
    out = pd.DataFrame({"count": g.size(), "avg_score": g.mean().round(2)}).reset_index()
    out = out[out["count"] >= MIN_CELL_COUNT]
    return out.sort_values(["genre_name", "season"]).reset_index(drop=True)


def build_episode_bins(t):
    scored = _scored(t["fct_anime"]).dropna(subset=["episodes"])
    binned = scored["episodes"].apply(episode_bin)
    scored["episode_bin"] = [b[0] for b in binned]
    scored["bin_order"] = [b[1] for b in binned]
    g = scored.groupby(["bin_order", "episode_bin"])["average_score"]
    out = pd.DataFrame({"count": g.size(), "median_score": g.median()}).reset_index()
    return out.sort_values("bin_order").reset_index(drop=True)


def build_score_histogram(t):
    scored = _scored(t["fct_anime"])
    edges = list(range(0, 105, 5))
    counts, _ = np.histogram(scored["average_score"], bins=edges)
    return pd.DataFrame(
        {"bin_start": edges[:-1], "bin_end": edges[1:], "count": counts}
    )


def build_kpi_summary(t):
    fct = t["fct_anime"]
    scored = _scored(fct)
    quadrant = build_genre_quadrant(t)
    studios = build_studio_performance(t)
    top_studio = studios.sort_values("avg_score", ascending=False).iloc[0]
    top_genre = quadrant.sort_values("title_count", ascending=False).iloc[0]
    rows = [
        ("titles_analyzed", len(fct)),
        ("scored_titles", len(scored)),
        ("median_score", scored["average_score"].median()),
        ("most_common_genre", top_genre["genre_name"]),
        ("top_studio", top_studio["studio_name"]),
        ("top_studio_score", top_studio["avg_score"]),
    ]
    return pd.DataFrame(rows, columns=["metric", "value"])


_BUILDERS = {
    "by_year": build_by_year,
    "volume_by_month": build_volume_by_month,
    "genre_quadrant": build_genre_quadrant,
    "source_comparison": build_source_comparison,
    "source_test": build_source_test,
    "hidden_gems": build_hidden_gems,
    "studio_performance": build_studio_performance,
    "genre_season": build_genre_season,
    "episode_bins": build_episode_bins,
    "score_histogram": build_score_histogram,
    "kpi_summary": build_kpi_summary,
}


def build_all(t=None):
    t = t or load_processed()
    return {name: builder(t) for name, builder in _BUILDERS.items()}


def write_all(tables):
    paths.ANALYSIS.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_csv(paths.ANALYSIS / f"{name}.csv", index=False)


def _selfcheck():
    assert episode_bin(1) == ("1", 0)
    assert episode_bin(12) == ("7-13", 2)
    assert episode_bin(26) == ("14-26", 3)
    assert episode_bin(500) == ("53+", 5)
    assert episode_bin(None) == (None, None)
    # epsilon-squared is H spread over n-1 observations.
    assert abs(kruskal_epsilon_squared(10, 101) - 0.1) < 1e-9
    print("selfcheck passed")


def main():
    tables = build_all()
    write_all(tables)
    for name, df in tables.items():
        print(f"  {name}: {len(df)} rows")
    print(f"wrote {len(tables)} csvs to {paths.ANALYSIS}")


if __name__ == "__main__":
    _selfcheck()
    main()
