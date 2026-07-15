"""Fixed settings for the AniList pull and the analysis scope.

These are the knobs that define the data universe. Keeping them in one place
means the README and the ingestion code agree on exactly which titles are in
scope, and there is a single spot to change if the scope ever moves.
"""

# AniList public GraphQL endpoint. No key or auth needed.
ANILIST_API_URL = "https://graphql.anilist.co"

# Formats we keep. Music videos and other odd media types are left out on
# purpose so the set stays comparable.
FORMATS = ["TV", "TV_SHORT", "MOVIE", "OVA", "ONA", "SPECIAL"]

# Earliest start year in scope. 2000 onward keeps the universe modern and
# manageable, around ten to twenty thousand titles.
MIN_YEAR = 2000

# Seconds to wait between requests. AniList advertises 90 per minute but has
# been running a degraded 30 per minute in practice, so 2.0 (30 per minute)
# keeps the steady pull under the real limit. The 429 handler in ingest.py is
# the backstop if the limit tightens further.
REQUEST_DELAY_SECONDS = 2.0
