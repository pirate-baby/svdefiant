"""Pure helpers behind the "What's Next" page data.

`defiant planner publish` uses these to add the boat's current position, the
ordered destination list (for the route map), and the next milestone (for the
progress tile) to data/planner.json. Standard library only so they can be
tested without the CLI's third-party dependencies.
"""
from __future__ import annotations

import tomllib
from pathlib import Path

DESTINATIONS_FILE = Path(__file__).resolve().parent.parent / "data" / "destinations.toml"


def resolve_here(state: dict, prior: dict | None) -> dict | None:
    """Current position from boat state, else the one already published."""
    loc = (state or {}).get("location") or {}
    if loc.get("lat") is not None and loc.get("lon") is not None:
        return {"name": loc.get("name"), "lat": float(loc["lat"]),
                "lon": float(loc["lon"])}
    return (prior or {}).get("here") or None


def _open_by_due(milestones: list[dict]) -> list[dict]:
    open_ms = [m for m in milestones if m.get("state", "open") == "open"]
    return sorted(open_ms, key=lambda m: (m.get("due_on") is None,
                                          m.get("due_on") or "",
                                          m.get("number") or 0))


def next_milestone(milestones: list[dict]) -> dict | None:
    """The open milestone with the earliest due date, summarised for the tile."""
    for m in _open_by_due(milestones):
        if not m.get("due_on"):
            return None
        return {
            "title": m["title"],
            "url": m.get("html_url"),
            "due_on": m["due_on"],
            "open_issues": m.get("open_issues") or 0,
            "closed_issues": m.get("closed_issues") or 0,
        }
    return None


def destinations_for(milestones: list[dict], coords: dict[str, dict]) -> list[dict]:
    """Open milestones in due order that have coordinates, as map points."""
    out = []
    for m in _open_by_due(milestones):
        c = coords.get(m["title"])
        if not c:
            continue
        out.append({"name": c.get("label") or m["title"], "milestone": m["title"],
                    "lat": float(c["lat"]), "lon": float(c["lon"])})
    return out


def load_destination_coords(path: Path = DESTINATIONS_FILE) -> dict[str, dict]:
    """Milestone title → {lat, lon, label?} from the hand-maintained TOML file."""
    if not Path(path).exists():
        return {}
    with open(path, "rb") as f:
        return tomllib.load(f).get("destinations", {})


def map_needs_render(prior: dict | None, payload: dict, map_exists: bool) -> bool:
    """Re-render the committed map only when its inputs change or it's missing."""
    prior = prior or {}
    changed = (prior.get("here"), prior.get("destinations") or []) != \
        (payload.get("here"), payload.get("destinations") or [])
    return changed or (bool(payload.get("here")) != map_exists)
