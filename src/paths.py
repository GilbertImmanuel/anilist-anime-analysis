"""Project paths, resolved at runtime so the repo runs from anywhere.

The root is found by walking up from this file until the .project-root marker
turns up. Everything else hangs off that, so there are no absolute paths baked
in and a fresh clone runs top to bottom without editing anything.
"""

from pathlib import Path


def _find_root(start: Path) -> Path:
    """Walk up from start until a directory holds the .project-root marker."""
    current = start.resolve()
    while not (current / ".project-root").exists():
        if current == current.parent:
            raise FileNotFoundError(
                "could not find .project-root above " + str(start)
            )
        current = current.parent
    return current


# Resolve from this file's location, not the current working directory, so that
# importing paths works the same whether the caller is a script or a notebook
# launched from some other folder.
ROOT = _find_root(Path(__file__).parent)

SRC = ROOT / "src"
NOTEBOOKS = ROOT / "notebooks"
TABLEAU = ROOT / "tableau"
ASSETS = ROOT / "assets"

DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
ANALYSIS = PROCESSED / "analysis"

# Create the data directories on import so downstream code can write to them
# without checking first. RAW is gitignored, PROCESSED is committed.
for _directory in (RAW, PROCESSED, ANALYSIS):
    _directory.mkdir(parents=True, exist_ok=True)
