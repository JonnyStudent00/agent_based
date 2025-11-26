import pyomo.environ as pyo

def build_model():
    model = pyo.ConcreteModel()

    # ----- data -----
    power_1_max = 10.0      # MW
    power_2_max = 6.0       # MW
    T = 8                   # number of time steps
    demand = {              # MW (target power each 15-min step)
        1: 16.0,
        2: 10.0,
        3: 18.0,
        4: 19.0,
        5: 10.0,
        6: 4.0,
        7: 16.0,
        8: 21.0
    }
    dt = 0.25       # hours per time step (15 min)
    cost_1 = 60.0   # €/MWh
    cost_2 = 58.0   # €/MWh

    # battery
    soc0_frac = 0.1           # initial SoC fraction
    capacity = 10.0           # MWh
    soc0 = soc0_frac * capacity  # initial SoC in MWh
    power_bat_max = 5.0       # MW (charge/discharge limit)
    cost_bat = 32.0           # €/MWh for charge or discharge

    # ----- sets -----
    model.T = pyo.RangeSet(1, T)

    # ----- variables -----
    # generator outputs (MW)
    model.p1 = pyo.Var(model.T, bounds=(0, power_1_max))
    model.p2 = pyo.Var(model.T, bounds=(0, power_2_max))

    # battery charge and discharge powers (MW)
    # we use separate variables for charge and discharge to keep LP linear
    model.charge = pyo.Var(model.T, bounds=(0, power_bat_max))
    model.discharge = pyo.Var(model.T, bounds=(0, power_bat_max))

    # state of charge at end of each time step (MWh)
    model.soc = pyo.Var(model.T, bounds=(0, capacity))

    # ----- constraints -----
    # power balance (MW): p1 + p2 + discharge - charge = demand
    def power_balance_rule(m, t):
        return m.p1[t] + m.p2[t] + m.discharge[t] - m.charge[t] == demand[t]
    model.power_balance = pyo.Constraint(model.T, rule=power_balance_rule)

    # SoC dynamics: soc[t] = soc[t-1] + dt*(charge[t] - discharge[t])
    def soc_update_rule(m, t):
        if t == 1:
            return m.soc[1] == soc0 + dt * (m.charge[1] - m.discharge[1])
        else:
            return m.soc[t] == m.soc[t-1] + dt * (m.charge[t] - m.discharge[t])
    model.soc_update = pyo.Constraint(model.T, rule=soc_update_rule)

    # (soc bounds are already handled by variable bounds)

    # ----- objective -----
    # minimize total operating cost (€/h * h -> €)
    def objective_rule(m):
        return sum(
            dt * (
                cost_1 * m.p1[t] +
                cost_2 * m.p2[t] +
                cost_bat * (m.charge[t] + m.discharge[t])
            )
            for t in m.T
        )
    model.obj = pyo.Objective(rule=objective_rule, sense=pyo.minimize)

    # attach some data for reporting
    model._data = {
        "dt": dt,
        "soc0": soc0,
        "capacity": capacity,
        "power_1_max": power_1_max,
        "power_2_max": power_2_max,
        "power_bat_max": power_bat_max
    }

    return model

def solve_and_report(model):
    # try glpk then cbc
    solver = None
    for s in ("glpk", "cbc", "gurobi", "cplex"):
        try:
            solver = pyo.SolverFactory(s)
            if solver.available():
                solver_name = s
                break
        except Exception:
            solver = None
    if solver is None:
        raise RuntimeError("No suitable solver found (tried glpk, cbc, gurobi, cplex). "
                           "Install GLPK or CBC or other LP solver and try again.")

    print(f"Using solver: {solver_name}")
    res = solver.solve(model, tee=False)
    res.write()

    dt = model._data["dt"]
    print("\nSolution (per time step):")
    print("t | p1 (MW) | p2 (MW) | charge (MW) | discharge (MW) | soc (MWh)")
    for t in model.T:
        p1 = pyo.value(model.p1[t])
        p2 = pyo.value(model.p2[t])
        ch = pyo.value(model.charge[t])
        dis = pyo.value(model.discharge[t])
        soc = pyo.value(model.soc[t])
        print(f"{t:1d} | {p1:7.3f} | {p2:7.3f} | {ch:11.3f} | {dis:13.3f} | {soc:8.3f}")

    total_cost = pyo.value(model.obj)
    print(f"\nTotal cost = €{total_cost:,.2f}")
    print(f"Initial SoC = {model._data['soc0']} MWh, Capacity = {model._data['capacity']} MWh")

if __name__ == "__main__":
    model = build_model()
    solve_and_report(model)
