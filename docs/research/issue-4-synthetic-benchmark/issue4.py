"""Issue 4 synthetic experiment. Run with Python 3.12 and ortools==9.15.6755."""

import itertools
import json
from ortools.sat.python import cp_model

# . candidate road, # unavailable, T Town Hall, uppercase SINGLE, lowercase NONE.
CASES = {
    "empty": ["TTa"],
    "direct": ["TA"],
    "corridor": ["T...A"],
    "branch": ["##A##", "T...B", "##a##"],
    "rect": ["TT..AA", "TT..AA"],
    "island": ["T.#.A"],
    "tiny": ["T..A", "....", "B..C"],
    "invalid": ["TT.", "T.A"],
}


def read(rows):
    if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("board dimensions")
    cells = {(x, y): c for y, row in enumerate(rows) for x, c in enumerate(row)}
    labels = set(cells.values()) - {".", "#"}
    if "T" not in labels or any(not (c.isascii() and c.isalpha()) for c in labels):
        raise ValueError("missing hall or invalid symbol")
    for label in labels:
        footprint = [p for p in cells if cells[p] == label]
        xs, ys = zip(*footprint)
        if (max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1) != len(footprint):
            raise ValueError("nonrectangular footprint")
    return cells


def check(rows, roads):
    # Scan the raw board and flood outward from every hall cell. No solver graph.
    cells = read(rows)
    selected = set(roads)
    if len(selected) != len(roads) or any(cells.get(p) != "." for p in roads):
        return "occupancy"
    reached = {p for p, c in cells.items() if c == "T"}
    todo = list(reached)
    served = set()
    while todo:
        x, y = todo.pop()
        for p in [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]:
            if p in selected and p not in reached:
                reached.add(p)
                todo.append(p)
            if (x, y) in selected:
                served.add(cells.get(p))
    if selected - reached:
        return "disconnected"
    if {c for c in cells.values() if c.isupper() and c != "T"} - served:
        return "demand"
    return "ok"


def oracle(rows):
    candidates = [p for p, c in read(rows).items() if c == "."]
    assert len(candidates) <= 16
    for k in range(len(candidates) + 1):
        for roads in itertools.combinations(candidates, k):
            if check(rows, roads) == "ok":
                return k
    return None


def solve(rows, encoding, seconds):
    cells = read(rows)
    nodes = sorted(p for p in cells if cells[p] == ".")
    n = len(nodes)

    def touches(p, q):
        return sum(abs(a - b) for a, b in zip(p, q)) == 1

    model = cp_model.CpModel()
    use = [model.new_bool_var(f"use{i}") for i in range(n)]
    arcs = [
        (i, j)
        for i, p in enumerate(nodes)
        for j, q in enumerate(nodes)
        if touches(p, q)
    ]
    for label in sorted(set(cells.values())):
        near = [
            i
            for i, p in enumerate(nodes)
            if any(touches(p, q) for q, c in cells.items() if c == label)
        ]
        if label == "T":
            arcs.extend((-1, i) for i in near)
        elif label.isupper():
            model.add(sum(use[i] for i in near) >= 1)
    incoming = [[] for _ in nodes]
    outgoing = [[] for _ in nodes]
    if encoding == "rank":
        rank = [model.new_int_var(1, n, "depth") for _ in nodes]
    for i, j in arcs:
        cap = n if encoding == "flow" else 1
        var = (
            model.new_int_var(0, cap, "flow")
            if encoding == "flow"
            else model.new_bool_var("parent")
        )
        model.add(var <= cap * use[j])
        incoming[j].append(var)
        if i >= 0:
            model.add(var <= cap * use[i])
            outgoing[i].append(var)
            if encoding == "rank":
                model.add(rank[j] > rank[i]).only_enforce_if(var)
    for i in range(n):
        sent = sum(outgoing[i]) if encoding == "flow" else 0
        model.add(sum(incoming[i]) - sent == use[i])
    model.minimize(sum(use))
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 1
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.max_memory_in_mb = 512

    class Witness(cp_model.CpSolverSolutionCallback):
        first = None

        def on_solution_callback(self):
            if self.first is None:
                self.first = self.wall_time
            assert check(rows, [p for p, v in zip(nodes, use) if self.value(v)]) == "ok"

    cb = Witness()
    status = solver.solve(model, cb)
    ok = status in (cp_model.FEASIBLE, cp_model.OPTIMAL)
    roads = [p for p, v in zip(nodes, use) if solver.value(v)] if ok else None
    if ok:
        assert check(rows, roads) == "ok"
    return dict(
        status=solver.status_name(status),
        roads=roads,
        k=len(roads) if ok else None,
        lb=solver.best_objective_bound if ok else None,
        first=cb.first,
        wall=solver.wall_time,
    )


def scale(n):
    board = [["."] * n for _ in range(n)]
    for x, y, c in [(0, 0, "T"), (n - 1, 0, "A"), (0, n - 1, "B"), (n - 1, n - 1, "C")]:
        board[y][x] = c
    return ["".join(row) for row in board]


if __name__ == "__main__":
    assert check(["T..A"], [(0, 0)]) == "occupancy"
    assert check(["T..A"], [(2, 0)]) == "disconnected"
    assert check(["TA"], []) == "demand"
    for name, rows in (
        CASES | {"scale6": scale(6), "scale10": scale(10), "timeout": scale(6)}
    ).items():
        try:
            cells = read(rows)
        except ValueError as err:
            assert name == "invalid"
            print(json.dumps(dict(case=name, status="INPUT_INVALID", error=str(err))))
            continue
        tiny = name in CASES
        optimum = oracle(rows) if tiny else None
        for encoding in ["rank", "flow"]:
            seconds = 0 if name == "timeout" else 2
            result = solve(rows, encoding, seconds)
            if tiny:
                assert result["status"] == (
                    "INFEASIBLE" if optimum is None else "OPTIMAL"
                )
                assert result["k"] == optimum
            if name == "timeout":
                assert result["status"] == "UNKNOWN"
            print(
                json.dumps(
                    dict(
                        case=name,
                        rows=rows,
                        encoding=encoding,
                        seconds=seconds,
                        oracle=optimum if tiny else "skipped",
                        **result,
                    )
                )
            )
