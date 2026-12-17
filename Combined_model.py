import pyomo.environ as pyo
from pyomo.opt import SolverFactory

from adjusted_data import adjusted_data

from Results_CombinedModel import store_results_LinDistFlow, store_results_batteries

#Les inn rikitg mappesti i adjusted data
def run_model(folder):
    Data = adjusted_data(folder)   # lagrer dictionary som funksjonen adjusted data returnerer

    """""""""""""""""
    OPTIMERINGSMODELL
    """""""""""""""""


    model=pyo.ConcreteModel()

    """
    Sets:
    """
    model.N = pyo.Set(initialize=Data["Nodes"]) #Set of nodes, data er dictionaryet som returneres fra adjusted_dsata funkjsonen
    model.L = pyo.Set(dimen=2,initialize=Data["Lines"]) #Set of lines (i,j)
    model.H = pyo.Set(initialize=Data["Hour"]) #Set of hours
    model.B = pyo.Set(initialize=Data["Batteries"]) #Set av batterier, hentet fra adjusted_data

    """
    Subset:
    """
    model.battery_node = pyo.Param(model.B, initialize=Data["battery_node"]) #Må lage denne parameteren for å kunne lage subsettet Bn. 
    def batteries_at_node(model,n):
        return [b for b in model.B if pyo.value(model.battery_node[b]) == n] #en funksjon som returnerer en liste med navnet på batteriene som står på node n.

    model.Bn = pyo.Set(model.N,initialize=batteries_at_node) #Subset av batterier som står på node n. Bruker funksjonen batteries_at_node til å lage subsetet.


    """
    Parameters:
    """
    #LinDistFlow paramaters: 
    model.P_load = pyo.Param(model.N, model.H,initialize=Data["P_load"]) #Active load demand at node i in hour h
    model.Q_load = pyo.Param(model.N, model.H,initialize=Data["Q_load"]) #Reactive load demand at node i in hour h
    model.r = pyo.Param(model.L,initialize=Data["r"]) #resistance on line i to j
    model.x = pyo.Param(model.L,initialize=Data["x"]) #reactance on line i to j

    model.slack_bus = pyo.Param(initialize=Data["Slack_bus"])
    model.slack_voltage = pyo.Param(initialize=Data["Slack_voltage"]) #Slack voltage
    model.base_V = pyo.Param(initialize=Data["base_voltage_kV"]) #Voltage base (22 kV)  
    model.base_S = pyo.Param(initialize=Data["S_base"]) #Power base (10 MVA) 

    #Battery parameters:
    model.P_max = pyo.Param(model.B, initialize=Data["P_max"])
    model.Q_max = pyo.Param(model.B, initialize=Data["Q_max"])
    model.S_max = pyo.Param(model.B, initialize=Data["S_max"])
    model.η_ch = pyo.Param(model.B, initialize=Data["η_ch"])
    model.η_dis = pyo.Param(model.B, initialize=Data["η_dis"])
    model.SOC_min = pyo.Param(model.B, initialize=Data["SOC_min"])
    model.SOC_max = pyo.Param(model.B, initialize=Data["SOC_max"])
    model.SOC_initial = pyo.Param(model.B, initialize=Data["SOC_initial"])

    #Penalty cost for using reactive power:
    model.Penalty_cost = pyo.Param(initialize=Data["Penalty_cost"]) 


    #Moms:
    model.VAT = pyo.Param(initialize=Data["VAT"]) #MVA-sats, hentet fra adjusted_data

    #Market Prices:
    model.Market_price = pyo.Param(model.H, initialize=Data["Market_price"]) #Henter ut market price fra adjusted_data

    #Voltage limits: 
    model.V_min = pyo.Param(initialize=Data["V_min"]) #Henter ut V_min fra adjusted_data
    model.V_max = pyo.Param(initialize=Data["V_max"]) #Henter ut V_max fra adjusted_data


    #FCR-N parameters:
    model.C_FCR_N = pyo.Param(model.H, initialize=Data["FCR_N_price"])  #EUR/MW
    model.R_max = pyo.Param(model.B, initialize=Data["R_max"]) #MW
    model.LER_cap = pyo.Param(initialize=Data["LER_cap"]) #MW, total kapasitet for LER

    #Grid tariff parameters:
    model.C_demand = pyo.Param(initialize=Data["C_demand"]) #EUR/MW
    model.C_energy_ch = pyo.Param(initialize=Data["C_energy_ch"]) #EUR/MWh
    model.C_consumption = pyo.Param(initialize=Data["C_consumption"]) #EUR/MWh
    model.Marginal_loss_rate = pyo.Param(initialize=Data["m_winter"]) #Marginal loss rate for hver time, tar hensyn til dag, natt og helg. Dette er et dictionary. 
    model.C_feed_in = pyo.Param(initialize=Data["C_feed_in"])


    """
    Variables:
    """
    #LinDistFlow Variables:
    model.p = pyo.Var(model.L, model.H, within=pyo.Reals) #Active power flow on line (i,j) in hour h
    model.q = pyo.Var(model.L, model.H, within=pyo.Reals) #Reactive power flow on line (i,j) in hour h
    model.v = pyo.Var(model.N, model.H, within=pyo.NonNegativeReals) #Squared voltage magnitude at node i in hour h

    #Battery variables:
    model.p_ch = pyo.Var(model.B, model.H, within=pyo.NonNegativeReals) #charging active power of the battery in hour h in H [MW]
    model.p_dis = pyo.Var(model.B, model.H, within=pyo.NonNegativeReals) #discharging active power of the battery in hour h in H [MW]
    model.q_ch = pyo.Var(model.B, model.H, within=pyo.NonNegativeReals) #charging reactive power of the battery in hour h in H [MWh]
    model.q_dis = pyo.Var(model.B, model.H, within=pyo.NonNegativeReals) #discharging reactive power of the battery in hour h in H [MWh]
    model.SOC = pyo.Var(model.B, model.H, within=pyo.NonNegativeReals) #state of charge of the battery at the end of hour h in H [MWh]

    #FCR-N variables:
    model.r_FCR_N = pyo.Var(model.B, model.H, within=pyo.NonNegativeReals) #FCR-N capacity reserved by the battery in hour h in H [MW]

    #Grid tariff variables:
    model.c_demand = pyo.Var(model.B, within=pyo.NonNegativeReals) #Demand charge for battery b [EUR]
    model.c_energy = pyo.Var(model.B, within=pyo.NonNegativeReals) #Energy charge for battery b [EUR]
    model.p_ch_max = pyo.Var(model.B, within=pyo.NonNegativeReals) #Maximum charging power of the battery b during the month [MW]

    """
    Objective function:
    """

    #Objective function with battery:

    def objective_rule(model):
        rev_dayahead = sum(sum(model.Market_price[h] * (model.p_dis[b,h] - model.p_ch[b,h]*model.VAT) for h in model.H) for b in model.B) #Revenue from discharging power minus cost of charging power, summed over all hours and batteries. Charging power is multiplied by VAT to account for the tax on charging.
        rev_fcr_n = sum(sum(model.C_FCR_N[h] * model.r_FCR_N[b,h] for h in model.H) for b in model.B) #Revenue from providing FCR-N service, summed over all hours and batteries.
        pen = sum(model.q_ch[b,h] + model.q_dis[b,h] for b in model.B for h in model.H) * model.Penalty_cost #Peanlity cost for using reactive power
        grid_tariff = model.VAT * sum(model.c_demand[b] + model.c_energy[b] for b in model.B) #Grid tariff cost, summed over all batteries.
        return rev_dayahead- pen +rev_fcr_n - grid_tariff

    model.objective = pyo.Objective(rule=objective_rule, sense=pyo.maximize) #maximize profit


    """
    Constraints:
    """

    #LinDistFlow constraints:

    #Active power balance:
    def active_power_balance(model,n,h):
        if n == model.slack_bus:
            return pyo.Constraint.Skip

        #Aktiv effekt inn til node n 
        P_in=sum(model.p[i,j,h] for (i,j) in model.L if j==n) + sum(model.p_dis[b,h]/model.base_S for b in model.Bn[n])    # Summerer alle linjene som ender i node n, n defineres nå som sluttnoden j 

        #Aktiv effekt ut fra node n 
        P_out=sum(model.p[i,j,h] for (i,j) in model.L if i==n) + sum(model.p_ch[b,h]/model.base_S for b in model.Bn[n])    # Summerer alle linjene som starter i node n, n defineres nå som startnoden i 

        #Aktiv last i node 
        P_load=model.P_load[n,h] # Går også ut fra node n

        return (P_in==P_out+P_load)

    model.active_power_balance = pyo.Constraint(model.N, model.H, rule=active_power_balance)

    #Reactive power balance:
    def reactive_power_balance(model,n,h):
        if n == model.slack_bus:
            return pyo.Constraint.Skip

        #Aktiv effekt inn til node n 
        Q_in=sum(model.q[i,j,h] for (i,j) in model.L if j==n) + sum(model.q_dis[b,h]/model.base_S for b in model.Bn[n])    # Summerer alle linjene som ender i node n, n defineres nå som sluttnoden j

        #Aktiv effekt ut fra node n 
        Q_out=sum(model.q[i,j,h] for (i,j) in model.L if i==n) + sum(model.q_ch[b,h]/model.base_S for b in model.Bn[n])    # Summerer alle linjene som starter i node n, n defineres nå som startnoden i

        #Aktiv last i node 
        Q_load=model.Q_load[n,h] #Går også ut fra node n

        return (Q_in==Q_out+Q_load)

    model.reactive_power_balance = pyo.Constraint(model.N, model.H, rule=reactive_power_balance)



    #Voltage drop:
    def voltage_drop(model,i,j,h):
        return (model.v[j,h] == model.v[i,h] - 2*(model.p[i,j,h]*model.r[i,j]+model.q[i,j,h]*model.x[i,j]))  # Forenklet spenningsrelasjon (neglisjert linjetapsledd) basert på KVL, spenningsfall som følge av effekt og reaktiv effekt på linjen 

    model.voltage_drop = pyo.Constraint(model.L, model.H, rule=voltage_drop)

    #Voltage slack bus: 
    def slack_voltage_constraint(model,h):
        return model.v[model.slack_bus,h] == model.slack_voltage**2

    model.slack_voltage_constraint = pyo.Constraint(model.H, rule=slack_voltage_constraint)


    #Battery constraints:


    #Active power charge/discharge limits:
    def active_power_charge_limit(model, h, b):
        return model.p_ch[b,h] <= model.P_max[b]    

    model.active_power_charge_limit = pyo.Constraint(model.H, model.B, rule=active_power_charge_limit) #Charge limit

    def active_power_discharge_limit(model, h, b):
        return model.p_dis[b,h] <= model.P_max[b]

    model.active_power_discharge_limit = pyo.Constraint(model.H, model.B, rule=active_power_discharge_limit) #Discharge limit
    
    #Reactive power charge/discharge limits:
    def reactive_power_charge_limit(model, h, b):
        return model.q_ch[b,h] <= model.Q_max[b]

    model.reactive_power_charge_limit = pyo.Constraint(model.H, model.B, rule=reactive_power_charge_limit) #Charge limit

    def reactive_power_discharge_limit(model, h, b):
        return model.q_dis[b,h] <= model.Q_max[b]

    model.reactive_power_discharge_limit = pyo.Constraint(model.H, model.B, rule=reactive_power_discharge_limit) #Discharge limit


    #Apparent power limit of the battery:
    def apparent_power_limit_upregulation(model, h, b):
        return (model.p_ch[b,h]-model.p_dis[b,h]+model.LER_cap*model.r_FCR_N[b,h])**2 + (model.q_ch[b,h]-model.q_dis[b,h])**2 <= model.S_max[b]**2

    model.apparent_power_limit_upregulation = pyo.Constraint(model.H, model.B, rule=apparent_power_limit_upregulation) #Apparent power limit

    def apparent_power_limit_downregulation(model, h, b):
            return (model.p_ch[b,h]-model.p_dis[b,h]-model.LER_cap*model.r_FCR_N[b,h])**2 + (model.q_ch[b,h]-model.q_dis[b,h])**2 <= model.S_max[b]**2
    
    model.apparent_power_limit_downregulation = pyo.Constraint(model.H, model.B, rule=apparent_power_limit_downregulation) 


    #SOC limits:
    def soc_limit_min(model, h, b):
        return model.SOC_min[b] <= model.SOC[b,h]-model.r_FCR_N[b,h]/model.η_dis[b] #SOC limits, must also account for reserved FCR-N capacity

    model.soc_limit_min = pyo.Constraint(model.H, model.B, rule=soc_limit_min) #SOC limits


    def soc_limit_max(model, h, b):
        return model.SOC[b,h] + model.r_FCR_N[b,h]*model.η_ch[b]  <= model.SOC_max[b] #SOC limits, must also account for reserved FCR-N capacity

    model.soc_limit_max = pyo.Constraint(model.H, model.B, rule=soc_limit_max) #SOC limits



    #SOC-balance:
    def soc_balance(model, h, b):
        if h == 1:
            return model.SOC[b,h] == model.SOC_initial[b] + (model.η_ch[b] * model.p_ch[b,h] - (1/model.η_dis[b]) * model.p_dis[b,h])   #Oppdaterer SOC for den første timen basert på initial SOC og charging/discharging power.
        
        else:
            return model.SOC[b,h] == model.SOC[b,h-1] + (model.η_ch[b] * model.p_ch[b,h] - (1/model.η_dis[b]) * model.p_dis[b,h]) #Oppdaterer SOC for de neste timene basert på SOC fra forrige time og charging/discharging power. Virkniningsgraden gjør at vi tar hensyn til tap i batteriet.

    model.soc_balance = pyo.Constraint(model.H, model.B, rule=soc_balance) #SOC balance


    #End-State-of-Charge (SOC) constraint:
    def end_soc_constraint(model, b):
        return model.SOC[b, len(model.H)] == model.SOC_initial[b]

    model.end_soc_constraint = pyo.Constraint(model.B, rule=end_soc_constraint) #End SOC constraint

    #Voltage limits:
    def voltage_limit_min(model, n, h):
        return model.V_min**2 <= model.v[n,h]

    def voltage_limit_max(model, n, h):
        return model.v[n,h] <= model.V_max**2

    model.voltage_limit_min = pyo.Constraint(model.N, model.H, rule=voltage_limit_min)
    model.voltage_limit_max = pyo.Constraint(model.N, model.H, rule=voltage_limit_max)



    #FCR constraints:

    #FCR-N reserved upregulation limit:
    def reserved_r_FCR_N_upregulation(model, h, b): 
        return model.r_FCR_N[b,h]*model.LER_cap <= model.P_max[b]-model.p_dis[b,h] + model.p_ch[b,h] #Reserved FCR-N capacity cannot exceed the remaining discharge capacity of the battery

    model.reserved_r_FCR_N_upregulation = pyo.Constraint(model.H, model.B, rule=reserved_r_FCR_N_upregulation) #Reserved FCR-N capacity

    #FCR-N downregulation limit:
    def reserved_r_FCR_N_downregulation(model, h, b):
        return model.r_FCR_N[b,h]*model.LER_cap <= model.P_max[b]+model.p_dis[b,h] - model.p_ch[b,h] #Reserved FCR-N capacity cannot exceed the remaining discharge capacity of the battery

    model.reserved_r_FCR_N_downregulation = pyo.Constraint(model.H, model.B, rule=reserved_r_FCR_N_downregulation) #Reserved FCR-N capacity


    #FCR-N limit:
    def fcr_n_limit(model, b, h):
        return model.r_FCR_N[b,h] <= model.R_max[b]  #Må sørge for at det ikke blir problem i S^2 uttrykket, så må begrense r_FCR_Nm som vi måtte med p pg q

    model.fcr_n_limit = pyo.Constraint(model.B, model.H, rule=fcr_n_limit)



    #Grid tariff constraints: 

    #Finding the max charging power the battery had during the month:
    def max_charging_month(model,b,h):
        return model.p_ch_max[b] >= model.p_ch[b,h]

    model.max_charging_month = pyo.Constraint(model.B, model.H, rule=max_charging_month)

    #Calculating the demand tariff:
    def demand_tariff(model,b):
        return model.c_demand[b] ==  model.p_ch_max[b] * model.C_demand

    model.demand_tariff = pyo.Constraint(model.B, rule=demand_tariff)

    #Calculating the energy tariff:
    def energy_tariff(model,b):
        return model.c_energy[b] == sum(
            model.p_ch[b,h]*(model.C_energy_ch + model.C_consumption) +
            model.p_dis[b,h]*(model.C_feed_in + model.Market_price[h]*model.Marginal_loss_rate)
            for h in model.H)
    
    model.energy_tariff = pyo.Constraint(model.B, rule=energy_tariff)
    


    return model

