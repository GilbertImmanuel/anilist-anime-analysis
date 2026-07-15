"""Pull anime from the AniList GraphQL API and cache it to disk.

Run it as a script:

    python src/ingest.py            # first run pulls, later runs read the cache
    python src/ingest.py --refresh  # force a fresh pull

The first run pages through the API one year at a time, caches each year to
data/raw/pages/, and writes a combined data/raw/anime_raw.json. After that, a
plain run reads the combined file and makes no network calls, so the rest of
the project works offline. The scope is set in src/config.py: the formats in
config.FORMATS, start year config.MIN_YEAR onward, and anything that has
actually aired.
"""

import argparse
import json
import sys
import time
from datetime import date
from pathlib import Path

# Find the project root and put it on the path so "from src import ..." works
# no matter which directory this script is launched from.
_root = Path(__file__).resolve().parent
while not (_root / ".project-root").exists():
    if _root == _root.parent:
        raise FileNotFoundError("could not find .project-root above this file")
    _root = _root.parent
sys.path.insert(0, str(_root))

import requests

from src import config, paths

# The scope filters live in the query itself so we only pull titles in the
# documented universe instead of every anime on AniList. startDate_greater
# takes a FuzzyDateInt (YYYYMMDD), so year >= MIN_YEAR means strictly after
# December 31 of the year before.
#
# AniList caps offset pagination at 5000 results (page 100 at perPage 50), so
# paging a single sorted query past that returns a 400, and there is no id
# range filter to page by instead. So we pull one year at a time. A single
# year holds far fewer than 5000 in-scope titles,
# so offset pagination stays under the cap within each year. Years are bounded
# by startDate, and the combined result is de-duplicated by id at the end to
# absorb any overlap from year-only fuzzy dates on the boundaries.
QUERY = """
query ($page: Int, $perPage: Int, $formats: [MediaFormat], $startInt: FuzzyDateInt, $endInt: FuzzyDateInt) {
  Page(page: $page, perPage: $perPage) {
    pageInfo { hasNextPage }
    media(
      type: ANIME
      sort: ID
      format_in: $formats
      startDate_greater: $startInt
      startDate_lesser: $endInt
      status_not_in: [NOT_YET_RELEASED]
    ) {
      id
      title { romaji english }
      format status episodes duration
      season seasonYear
      startDate { year month day }
      averageScore meanScore popularity favourites
      source genres
      studios { edges { isMain node { id name isAnimationStudio } } }
      coverImage { medium }
      siteUrl
    }
  }
}
"""

PAGES_DIR = paths.RAW / "pages"
COMBINED_FILE = paths.RAW / "anime_raw.json"

# Give up rather than loop forever if the API keeps handing back 429s.
MAX_RETRIES = 8

# Floor for the 429 backoff. AniList sometimes returns Retry-After: 0 while it
# is still limiting, so never retry faster than this or we just burn attempts.
MIN_RETRY_WAIT = 10


def fetch_page(page, per_page, start_int, end_int, session):
    """Fetch one page within a year window. Returns (media_list, has_next_page).

    Handles 429 by honoring Retry-After, then retrying. Raises on any non-429
    HTTP error or on a GraphQL-level error so a bad pull fails loudly instead of
    caching garbage.
    """
    variables = {
        "page": page,
        "perPage": per_page,
        "formats": config.FORMATS,
        "startInt": start_int,
        "endInt": end_int,
    }
    for attempt in range(MAX_RETRIES):
        response = session.post(
            config.ANILIST_API_URL,
            json={"query": QUERY, "variables": variables},
            timeout=30,
        )
        if response.status_code == 429:
            # Retry-After is in seconds but can come back as 0, so hold it to a
            # sensible floor before retrying.
            wait = max(int(response.headers.get("Retry-After", 0)), MIN_RETRY_WAIT)
            print(f"  hit the rate limit, waiting {wait}s before retry")
            time.sleep(wait)
            continue
        response.raise_for_status()
        body = response.json()
        if "errors" in body:
            raise RuntimeError(f"AniList returned errors: {body['errors']}")
        page_data = body["data"]["Page"]
        return page_data["media"], page_data["pageInfo"]["hasNextPage"]
    raise RuntimeError(f"gave up after {MAX_RETRIES} rate-limit retries")


def _year_range(media):
    """Min and max start year across the pulled titles, ignoring missing years."""
    years = [m["startDate"]["year"] for m in media if m["startDate"]["year"]]
    return (min(years), max(years)) if years else (None, None)


def _pull_year(year, per_page, session):
    """Page through one year and return its titles.

    The year is bounded by startDate with a day of slack on each side, so a
    year-only fuzzy date can land in two adjacent windows. The id de-dup in
    pull() cleans that up.
    """
    start_int = (year - 1) * 10000 + 1231
    end_int = (year + 1) * 10000 + 101
    titles = []
    page = 1
    while True:
        batch, has_next = fetch_page(page, per_page, start_int, end_int, session)
        titles.extend(batch)
        if not has_next or not batch:
            break
        page += 1
        time.sleep(config.REQUEST_DELAY_SECONDS)
    return titles


def pull(refresh=False, per_page=50):
    """Return the full list of in-scope anime, pulling from the API if needed.

    Without refresh, an existing combined cache is read from disk and no network
    calls are made. Otherwise the pull runs one year at a time and caches each
    year to data/raw/pages/year_YYYY.json. Those per-year files double as a
    resume point: if a pull is interrupted, running again without --refresh
    skips the years already on disk and only fetches what is missing.
    """
    if not refresh and COMBINED_FILE.exists():
        media = json.loads(COMBINED_FILE.read_text(encoding="utf-8"))
        print(f"loaded {len(media)} titles from cache, no API calls made")
        return media

    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    if refresh:
        for stale in PAGES_DIR.glob("year_*.json"):
            stale.unlink()

    session = requests.Session()
    current_year = date.today().year
    for year in range(config.MIN_YEAR, current_year + 1):
        year_file = PAGES_DIR / f"year_{year}.json"
        if year_file.exists():
            print(f"  {year}: already cached, skipping")
            continue
        titles = _pull_year(year, per_page, session)
        year_file.write_text(json.dumps(titles, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  {year}: {len(titles)} titles")
        time.sleep(config.REQUEST_DELAY_SECONDS)

    # Assemble from the per-year files and de-duplicate by id, keeping first
    # seen, in case a title fell into two year windows on a fuzzy-date boundary.
    raw = []
    for year_file in sorted(PAGES_DIR.glob("year_*.json")):
        raw.extend(json.loads(year_file.read_text(encoding="utf-8")))

    seen = set()
    media = []
    for record in raw:
        if record["id"] not in seen:
            seen.add(record["id"])
            media.append(record)

    COMBINED_FILE.write_text(json.dumps(media, ensure_ascii=False, indent=2), encoding="utf-8")
    low, high = _year_range(media)
    dropped = len(raw) - len(media)
    print(f"done: {len(media)} titles ({dropped} boundary dupes dropped), start years {low} to {high}")
    print(f"wrote {COMBINED_FILE}")
    return media


def main():
    parser = argparse.ArgumentParser(description="Pull AniList anime and cache to disk.")
    parser.add_argument("--refresh", action="store_true", help="force a fresh pull, ignoring the cache")
    parser.add_argument("--per-page", type=int, default=50, help="titles per API page (max 50)")
    args = parser.parse_args()
    pull(refresh=args.refresh, per_page=args.per_page)


if __name__ == "__main__":
    main()
