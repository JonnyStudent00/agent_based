import pyomo.environ as pyo

# -------------------------
# Data (as before)
# -------------------------
T = list(range(8))
dt = 0.25
demand = [16, 10, 18, 19, 10, 4, 16, 21]
gen_caps = {1: 10.0, 2: 6.0}
gen_cost = {1: 60.0, 2: 58.0}
E_max = 10.0
P_max = 5.0
soc0_frac = 0.1       # fraction
soc0_mwh = soc0_frac * E_max
c_batt = 32.0

# -------------------------
# Model
# -------------------------
m = pyo.ConcreteModel()
m.T = pyo.RangeSet(0, len(T)-1)

m.p_gen = pyo.Var(m.T, [1,2], within=pyo.NonNegativeReals)
m.p_ch  = pyo.Var(m.T, within=pyo.NonNegativeReals)
m.p_dis = pyo.Var(m.T, within=pyo.NonNegativeReals)

# We keep SoC as FRACTION (0..1) in the model for readability,
# but we will convert to MWh for checks: e_t_mwh = soc_frac * E_max
m.soc = pyo.Var(m.T, bounds=(0.0, 1.0), within=pyo.Reals)

# --- constraints
def gen_cap_rule(m, t, g):
    return m.p_gen[t,g] <= gen_caps[g]
m.GenCap = pyo.Constraint(m.T, [1,2], rule=gen_cap_rule)

def ch_lim(m, t):
    return m.p_ch[t] <= P_max
m.ChLim = pyo.Constraint(m.T, rule=ch_lim)
def dis_lim(m, t):
    return m.p_dis[t] <= P_max
m.DisLim = pyo.Constraint(m.T, rule=dis_lim)

def soc_rule(m, t):
    # soc stored as fraction; dt/E_max converts MW->fraction change
    if t == 0:
        return m.soc[t] == soc0_frac + (dt / E_max) * (m.p_ch[t] - m.p_dis[t])
    else:
        return m.soc[t] == m.soc[t-1] + (dt / E_max) * (m.p_ch[t] - m.p_dis[t])
m.SoC = pyo.Constraint(m.T, rule=soc_rule)

# availability constraints MUST use previous energy (so use soc0_frac for t==0)
def disavail_rule(m, t):
    if t == 0:
        return m.p_dis[t] <= (soc0_frac * E_max) / dt
    else:
        return m.p_dis[t] <= (m.soc[t-1] * E_max) / dt
m.DisAvail = pyo.Constraint(m.T, rule=disavail_rule)

def chavail_rule(m, t):
    if t == 0:
        return m.p_ch[t] <= ((1.0 - soc0_frac) * E_max) / dt
    else:
        return m.p_ch[t] <= ((1.0 - m.soc[t-1]) * E_max) / dt
m.ChAvail = pyo.Constraint(m.T, rule=chavail_rule)

def demand_rule(m, t):
    return sum(m.p_gen[t,g] for g in [1,2]) + m.p_dis[t] - m.p_ch[t] == demand[t]
m.Demand = pyo.Constraint(m.T, rule=demand_rule)

# objective
def obj_rule(m):
    gen_cost_term = sum(gen_cost[g] * m.p_gen[t,g] * dt for t in m.T for g in [1,2])
    batt_cost_term = sum(c_batt * (m.p_ch[t] + m.p_dis[t]) * dt for t in m.T)
    return gen_cost_term + batt_cost_term
m.Obj = pyo.Objective(rule=obj_rule, sense=pyo.minimize)

# solve
solver = pyo.SolverFactory('glpk')
res = solver.solve(m)

# -------------------------
# Detailed consistency check & printout
# -------------------------
tolerance = 1e-8
print("t |  G1    G2    ch    dis   prev_MWh  ch_MWh  dis_MWh  expected_MWh  reported_MWh  diff_MWh")
prev_mwh = soc0_mwh
for t in m.T:
    g1 = pyo.value(m.p_gen[t,1])
    g2 = pyo.value(m.p_gen[t,2])
    ch = pyo.value(m.p_ch[t])
    dis = pyo.value(m.p_dis[t])
    reported_frac = pyo.value(m.soc[t])
    reported_mwh = reported_frac * E_max

    ch_mwh = ch * dt
    dis_mwh = dis * dt
    expected_mwh = prev_mwh + ch_mwh - dis_mwh
    diff = reported_mwh - expected_mwh

    flag = "OK" if abs(diff) <= tolerance else "MISMATCH"
    print(f"{t:1d} | {g1:5.2f} {g2:5.2f} {ch:5.2f} {dis:5.2f} {prev_mwh:9.4f} {ch_mwh:7.4f} {dis_mwh:8.4f} {expected_mwh:13.6f} {reported_mwh:13.6f} {diff:9.6e} {flag}")
    prev_mwh = reported_mwh  # advance using reported_mwh to follow model convention

# Final check: ensure all reported_mwh between 0 and E_max
for t in m.T:
    rm = pyo.value(m.soc[t]) * E_max
    if rm < -1e-9 or rm > E_max + 1e-9:
        print("SoC out of bounds at t=", t, ":", rm)
