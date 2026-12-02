"""Separate solver-validation control, outside the grid case parser."""

from ortools.sat.python import cp_model

model = cp_model.CpModel()
model.new_int_var(2, 1, "empty_domain")
solver = cp_model.CpSolver()
status = solver.solve(model)
assert status == cp_model.MODEL_INVALID
print(solver.status_name(status), model.validate())
