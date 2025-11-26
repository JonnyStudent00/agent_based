import pyomo.environ as pyo

def main():
    model = pyo.ConcreteModel()
    
    P1_max = 3.0    # power plant power
    P2_max = 4.0
    T = 4
    demand_data = {
        1: 3.0,
        2: 6.0,
        3: 1.0,
        4: 7.0
    }
    dt = 1.0  # time step duration
    cost_g1 = 20
    cost_g2 = 22
    
    # time steps
    model.T = pyo.RangeSet(T)


    # model.T creates multiple values for all time steps
    # variables and parameters
    model.D = pyo.Param(model.T, initialize=demand_data, within=pyo.NonNegativeReals)
    model.g1 = pyo.Var(model.T, domain=pyo.NonNegativeReals)
    model.g2 = pyo.Var(model.T, domain=pyo.NonNegativeReals)

    # first generator
    def gen1_cap_rule(m, t):
        return m.g1[t] <= P1_max
    model.Gen1Cap = pyo.Constraint(model.T, rule=gen1_cap_rule)

    # def gen1_ramp_rule(m, t):
    #     if t == 1:
    #         return m.g1[t] <= 0 + 2 # assume initial generation is 0
    #     return m.g1[t] <= m.g1[t-1] + 2
    # model.Gen1Ramp = Constraint(model.T, rule=gen1_ramp_rule)

    # second generator
    def gen2_cap_rule(m, t):
        return m.g2[t] <= P2_max
    model.Gen2Cap = pyo.Constraint(model.T, rule=gen2_cap_rule)

    # demand matching
    def balance_rule(m, t):
        return m.g1[t] + m.g2[t] == m.D[t]
    
    model.Balance = pyo.Constraint(model.T, rule=balance_rule)
    
    # objective function
    def total_cost_rule(m):
        return sum(
            dt * (
                cost_g1 * m.g1[t] +
                cost_g2 * m.g2[t]
            )
            for t in m.T
        )

    model.TotalCost = pyo.Objective(rule=total_cost_rule)  # minimization by default

    # -----------------------
    # 5) Solve
    # -----------------------

    # Choose a solver installed on your system, e.g. "glpk" or "cbc"
    solver = pyo.SolverFactory("glpk")   # change if you use another solver
    
    solver.solve(model, tee=True)
    
    for t in model.T:
        print(
            f"t={t}: "
            f"g1={pyo.value(model.g1[t]):5.2f} MW, "
            f"g2={pyo.value(model.g2[t]):5.2f} MW, "
            f"demand={pyo.value(model.D[t]):5.2f} MW"
        )

if __name__ == "__main__":
    main()