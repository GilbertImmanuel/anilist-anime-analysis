"""Turn the raw AniList JSON into a tidy star schema.

The grain of the fact table is one row per anime title. Genres and studios are
many-to-many, so they live in bridge tables instead of being flattened into
comma-separated cells. Everything here is deterministic: the same raw file
always produces the same tables, ids and all.

Run it as a script to build, validate, and write the CSVs:

    python src/transform.py

or import the pieces from a notebook:

    from src import transform
    tables = transform.build_all()
    transform.validate(tables)
    transform.write_all(tables)
"""

import calendar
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

import pandas as pd

from src import paths

RAW_FILE = paths.RAW / "anime_raw.json"

# Collapse the raw AniList source enum into the six categories the spec asks
# for. Anything not listed here, including null, falls through to Other.
SOURCE_NAMES = ["Manga", "Light Novel", "Original", "Visual Novel", "Game", "Other"]
SOURCE_ID = {name: i + 1 for i, name in enumerate(SOURCE_NAMES)}
SOURCE_MAP = {
    "MANGA": "Manga",
    "LIGHT_NOVEL": "Light Novel",
    "ORIGINAL": "Original",
    "VISUAL_NOVEL": "Visual Novel",
    "VIDEO_GAME": "Game",
}


def load_raw():
    return json.loads(RAW_FILE.read_text(encoding="utf-8"))


def source_id_for(raw_source):
    """Map a raw source value to one of the six source_id codes."""
    return SOURCE_ID[SOURCE_MAP.get(raw_source, "Other")]


def date_id_for(start_date):
    """Surrogate date key YYYYMMDD, or None when the month is missing.

    Day defaults to 1 when absent so a title with a month but no day still
    lands in the right month. A title with no month cannot be placed on the
    calendar, so it gets no date key and drops out of month-based charts only.
    """
    year, month = start_date["year"], start_date["month"]
    if not year or not month:
        return None
    day = start_date["day"] or 1
    return year * 10000 + month * 100 + day


def build_dim_source():
    return pd.DataFrame(
        {"source_id": [SOURCE_ID[n] for n in SOURCE_NAMES], "source_name": SOURCE_NAMES}
    )


def build_dim_date(media):
    """One row per distinct date_id that appears in the data."""
    rows = {}
    for m in media:
        date_id = date_id_for(m["startDate"])
        if date_id is None or date_id in rows:
            continue
        year = date_id // 10000
        month = (date_id // 100) % 100
        day = date_id % 100
        rows[date_id] = {
            "date_id": date_id,
            "full_date": f"{year:04d}-{month:02d}-{day:02d}",
            "year": year,
            "month": month,
            "month_name": calendar.month_name[month],
            "quarter": (month - 1) // 3 + 1,
        }
    return pd.DataFrame(sorted(rows.values(), key=lambda r: r["date_id"]))


def build_dim_genre(media):
    """dim_genre with a surrogate id over the sorted distinct genre names."""
    names = sorted({g for m in media for g in m["genres"]})
    name_to_id = {name: i + 1 for i, name in enumerate(names)}
    df = pd.DataFrame({"genre_id": list(name_to_id.values()), "genre_name": names})
    return df, name_to_id


def build_dim_studio(media):
    """dim_studio keyed by AniList's own studio id, distinct across all edges."""
    rows = {}
    for m in media:
        for edge in m["studios"]["edges"]:
            node = edge["node"]
            if node["id"] not in rows:
                rows[node["id"]] = {
                    "studio_id": node["id"],
                    "studio_name": node["name"],
                    # isAnimationStudio may be absent on older pulls; treat as unknown.
                    "is_animation_studio": node.get("isAnimationStudio"),
                }
    return pd.DataFrame(sorted(rows.values(), key=lambda r: r["studio_id"]))


def build_bridges(media, genre_name_to_id):
    """The two many-to-many bridges, de-duplicated per title."""
    genre_rows = []
    studio_rows = []
    seen_studio = set()
    for m in media:
        anime_id = m["id"]
        for g in m["genres"]:
            genre_rows.append({"anime_id": anime_id, "genre_id": genre_name_to_id[g]})
        for edge in m["studios"]["edges"]:
            key = (anime_id, edge["node"]["id"])
            if key in seen_studio:
                continue
            seen_studio.add(key)
            studio_rows.append(
                {"anime_id": anime_id, "studio_id": edge["node"]["id"], "is_main": edge["isMain"]}
            )
    bridge_genre = pd.DataFrame(genre_rows).sort_values(["anime_id", "genre_id"]).reset_index(drop=True)
    bridge_studio = pd.DataFrame(studio_rows).sort_values(["anime_id", "studio_id"]).reset_index(drop=True)
    return bridge_genre, bridge_studio


# Columns that are integers but nullable, so pandas keeps them as Int64 (no ".0").
_INT_COLS = [
    "episodes", "duration_min", "season_year", "start_date_id", "start_year",
    "average_score", "mean_score", "popularity", "favourites",
]


def build_fct(media):
    rows = []
    for m in media:
        rows.append(
            {
                "anime_id": m["id"],
                "title_romaji": m["title"]["romaji"],
                "title_english": m["title"]["english"],
                "format": m["format"],
                "status": m["status"],
                "episodes": m["episodes"],
                "duration_min": m["duration"],
                "season": m["season"],
                "season_year": m["seasonYear"],
                "start_date_id": date_id_for(m["startDate"]),
                "start_year": m["startDate"]["year"],
                "source_id": source_id_for(m["source"]),
                "average_score": m["averageScore"],
                "mean_score": m["meanScore"],
                "popularity": m["popularity"],
                "favourites": m["favourites"],
                "has_score": m["averageScore"] is not None,
                "cover_image_url": m["coverImage"]["medium"],
                "site_url": m["siteUrl"],
            }
        )
    df = pd.DataFrame(rows).sort_values("anime_id").reset_index(drop=True)
    for col in _INT_COLS:
        df[col] = df[col].astype("Int64")
    return df


def build_all():
    media = load_raw()
    dim_genre, genre_name_to_id = build_dim_genre(media)
    bridge_genre, bridge_studio = build_bridges(media, genre_name_to_id)
    return {
        "fct_anime": build_fct(media),
        "dim_source": build_dim_source(),
        "dim_date": build_dim_date(media),
        "dim_genre": dim_genre,
        "dim_studio": build_dim_studio(media),
        "bridge_anime_genre": bridge_genre,
        "bridge_anime_studio": bridge_studio,
    }


def validate(tables):
    """Assert the primary keys are unique and no bridge or FK points at nothing.

    Raises AssertionError on the first problem so a bad build fails loudly
    instead of writing a broken model to disk.
    """
    fct = tables["fct_anime"]
    assert fct["anime_id"].is_unique, "duplicate anime_id in fct_anime"
    for name, key in [
        ("dim_source", "source_id"),
        ("dim_date", "date_id"),
        ("dim_genre", "genre_id"),
        ("dim_studio", "studio_id"),
    ]:
        assert tables[name][key].is_unique, f"duplicate {key} in {name}"

    anime_ids = set(fct["anime_id"])
    assert set(tables["bridge_anime_genre"]["anime_id"]) <= anime_ids, "orphan anime_id in genre bridge"
    assert set(tables["bridge_anime_studio"]["anime_id"]) <= anime_ids, "orphan anime_id in studio bridge"
    assert set(tables["bridge_anime_genre"]["genre_id"]) <= set(tables["dim_genre"]["genre_id"]), "orphan genre_id"
    assert set(tables["bridge_anime_studio"]["studio_id"]) <= set(tables["dim_studio"]["studio_id"]), "orphan studio_id"
    assert set(fct["source_id"]) <= set(tables["dim_source"]["source_id"]), "orphan source_id in fct"
    linked_dates = set(fct["start_date_id"].dropna())
    assert linked_dates <= set(tables["dim_date"]["date_id"]), "orphan start_date_id in fct"


def write_all(tables):
    paths.PROCESSED.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_csv(paths.PROCESSED / f"{name}.csv", index=False)


def _selfcheck():
    """Small check on the pure mappers so the logic has a runnable test."""
    assert source_id_for("LIGHT_NOVEL") == SOURCE_ID["Light Novel"]
    assert source_id_for("WEB_NOVEL") == SOURCE_ID["Other"]  # unmapped falls to Other
    assert source_id_for(None) == SOURCE_ID["Other"]
    assert date_id_for({"year": 2020, "month": 3, "day": 15}) == 20200315
    assert date_id_for({"year": 2020, "month": 3, "day": None}) == 20200301  # day defaults to 1
    assert date_id_for({"year": 2020, "month": None, "day": None}) is None  # no month, no key
    print("selfcheck passed")


def main():
    tables = build_all()
    validate(tables)
    write_all(tables)
    for name, df in tables.items():
        print(f"  {name}: {len(df)} rows")
    print(f"wrote {len(tables)} csvs to {paths.PROCESSED}")


if __name__ == "__main__":
    _selfcheck()
    main()
