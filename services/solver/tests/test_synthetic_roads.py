"""Fixed synthetic issue #4 fixtures: T hall, R selected road, A single demand, . empty."""

import pytest


def layout_error(rows: tuple[str, ...]) -> str | None:
    cells = {(x, y): tile for y, row in enumerate(rows) for x, tile in enumerate(row)}
    roads = {point for point, tile in cells.items() if tile == "R"}
    frontier = [point for point, tile in cells.items() if tile == "T"]
    reached = set()
    served = set()
    while frontier:
        point = frontier.pop()
        x, y = point
        for neighbor in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if neighbor in roads and neighbor not in reached:
                reached.add(neighbor)
                frontier.append(neighbor)
            if point in roads and cells.get(neighbor) == "A":
                served.add(neighbor)

    if roads != reached:
        return "disconnected road"
    if any(tile == "A" and point not in served for point, tile in cells.items()):
        return "unmet demand"
    return None


@pytest.mark.parametrize(
    ("rows", "expected"),
    [
        pytest.param(("TR.", ".RA"), None, id="connected-bend"),
        pytest.param(("TRA", "..R"), "disconnected road", id="diagonal-island"),
        pytest.param(("TR.", "A.."), "unmet demand", id="hall-contact-alone"),
    ],
)
def test_synthetic_road_layout(rows: tuple[str, ...], expected: str | None) -> None:
    assert layout_error(rows) == expected
