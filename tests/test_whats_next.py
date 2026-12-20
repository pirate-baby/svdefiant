import whats_next


def _ms(number, title, due_on=None, state="open", open_issues=3, closed_issues=1):
    return {"number": number, "title": title, "due_on": due_on, "state": state,
            "open_issues": open_issues, "closed_issues": closed_issues,
            "html_url": f"https://github.com/norton120/svdefiant/milestone/{number}"}


def test_here_from_state():
    state = {"location": {"name": "Annapolis", "lat": 38.9784, "lon": -76.4922}}
    prior = {"here": {"name": "Old", "lat": 1.0, "lon": 2.0}}
    assert whats_next.resolve_here(state, prior) == {
        "name": "Annapolis", "lat": 38.9784, "lon": -76.4922}


def test_here_falls_back_to_prior_planner():
    prior = {"here": {"name": "Solomons", "lat": 38.32, "lon": -76.45}}
    assert whats_next.resolve_here({}, prior) == prior["here"]
    assert whats_next.resolve_here({"location": {"name": "x"}}, prior) == prior["here"]


def test_here_none_when_unknown():
    assert whats_next.resolve_here({}, None) is None
    assert whats_next.resolve_here({"location": {}}, {"days": []}) is None


def test_next_milestone_picks_earliest_due_open():
    milestones = [
        _ms(1, "Blue Water"),
        _ms(2, "Annapolis", "2027-05-01T08:00:00Z"),
        _ms(3, "Solomans", "2027-03-01T08:00:00Z", open_issues=4, closed_issues=6),
        _ms(4, "Day Sails", "2026-01-01T08:00:00Z", state="closed"),
    ]
    assert whats_next.next_milestone(milestones) == {
        "title": "Solomans",
        "url": "https://github.com/norton120/svdefiant/milestone/3",
        "due_on": "2027-03-01T08:00:00Z",
        "open_issues": 4,
        "closed_issues": 6,
    }


def test_next_milestone_none_without_due_dates():
    assert whats_next.next_milestone([_ms(1, "Blue Water"), _ms(2, "NY")]) is None
    assert whats_next.next_milestone([]) is None


def test_destinations_follow_due_order_and_skip_uncoordinated():
    milestones = [
        _ms(1, "Blue Water", "2028-01-01T08:00:00Z"),
        _ms(2, "Annapolis", "2027-05-01T08:00:00Z"),
        _ms(3, "Solomans", "2027-03-01T08:00:00Z"),
        _ms(4, "NY"),
        _ms(5, "St. Michaels", "2027-04-01T08:00:00Z", state="closed"),
    ]
    coords = {
        "Solomans": {"label": "Solomons", "lat": 38.3218, "lon": -76.4547},
        "Annapolis": {"lat": 38.9784, "lon": -76.4922},
        "NY": {"label": "New York", "lat": 40.7003, "lon": -74.0170},
        "St. Michaels": {"lat": 38.7854, "lon": -76.2244},
    }
    assert whats_next.destinations_for(milestones, coords) == [
        {"name": "Solomons", "milestone": "Solomans", "lat": 38.3218, "lon": -76.4547},
        {"name": "Annapolis", "milestone": "Annapolis", "lat": 38.9784, "lon": -76.4922},
        {"name": "New York", "milestone": "NY", "lat": 40.7003, "lon": -74.0170},
    ]


def test_map_needs_render_only_when_inputs_change():
    here = {"name": "Annapolis", "lat": 38.97, "lon": -76.49}
    dests = [{"name": "Solomons", "milestone": "Solomans", "lat": 38.32, "lon": -76.45}]
    prior = {"here": here, "destinations": dests, "days": [{"date": "2026-12-19"}]}
    same = {"here": dict(here), "destinations": list(dests), "days": []}
    assert whats_next.map_needs_render(prior, same, map_exists=True) is False
    assert whats_next.map_needs_render(prior, same, map_exists=False) is True
    moved = {"here": {**here, "lat": 38.5}, "destinations": dests}
    assert whats_next.map_needs_render(prior, moved, map_exists=True) is True
    rerouted = {"here": here, "destinations": []}
    assert whats_next.map_needs_render(prior, rerouted, map_exists=True) is True
    # No position anywhere: nothing to draw, but a leftover image must be removed.
    assert whats_next.map_needs_render({}, {"destinations": []}, map_exists=False) is False
    assert whats_next.map_needs_render({}, {"destinations": []}, map_exists=True) is True
    assert whats_next.map_needs_render(None, same, map_exists=False) is True


def test_load_destination_coords(tmp_path):
    f = tmp_path / "destinations.toml"
    f.write_text('[destinations."Solomans"]\nlabel = "Solomons"\nlat = 38.32\nlon = -76.45\n'
                 '[destinations."NY"]\nlat = 40.7\nlon = -74.0\n')
    assert whats_next.load_destination_coords(f) == {
        "Solomans": {"label": "Solomons", "lat": 38.32, "lon": -76.45},
        "NY": {"lat": 40.7, "lon": -74.0},
    }
    assert whats_next.load_destination_coords(tmp_path / "missing.toml") == {}
    # The repo's own file parses and covers the place-named milestones.
    repo = whats_next.load_destination_coords()
    assert {"Solomans", "St. Michaels", "NY", "Annapolis", "ICW Norfolk"} <= set(repo)
