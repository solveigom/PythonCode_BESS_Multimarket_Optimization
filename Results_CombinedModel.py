from xml.parsers.expat import model

import pandas as pd
import pyomo.environ as pyo
import matplotlib.pyplot as plt



def store_results_LinDistFlow(model, result_folder):  #Går nå motsatt vei som i adjusted data nå lager vi dictionary først og gjør om til pandas-tabell med DataFrame. adjusted data gjorde vi :  pandas-tabell--> dictionary med to.dict()
       
    bus_results = {
        "voltage_kV": {}
    }

    for n in model.N:
        for h in model.H:
            v_squared_pu = pyo.value(model.v[n,h]) #vi skrev uten pyo.value først! Men uten pyo.value viser bare model.v[n] ett uttrykk, f.eks v[1]. pyo.value regner ut uttrykket og vi får den beregnede tallverdien fra Pyomo-variabelen. 
            voltage_pu = v_squared_pu ** 0.5

            bus_results["voltage_kV"][(n,h)]=voltage_pu*pyo.value(model.base_V)  # dicitonaryet bus_results blir bus_results[voltage_kV][node]= volt i kV for hver node for hver time

    branch_results = {
        "P_MW":{},
        "Q_MVar": {}
    }

    for i, j in model.L:
        for h in model.H:
            branch_results["P_MW"][(i,j,h)]=pyo.value(model.p[i, j, h] * model.base_S)   #nøkkelen blir tuppel av linje i og j og time h
            
            branch_results["Q_MVar"][(i,j,h)]= pyo.value(model.q[i, j, h] * model.base_S)

    # Timer på radene og én kolonne per buss.
    NodeData = pd.DataFrame({"Hour": list(model.H)}) #lager dataframe med timer som kolonne med 8760 rader, overskriften blir "Hour"

    for n in model.N:  # går gjennom hver buss, lager en liste med spenningsveridier for alle timene i buss n
        NodeData[n] = [                         #Legger til kolonne med kolonneoverskrift n (bussnummer) og spenningsverdier for alle timene i den kolonnen
            bus_results["voltage_kV"][(n, h)]
            for h in model.H
        ]

    # Ett ark for aktiv effekt og ett for reaktiv effekt.
    P_LineData = pd.DataFrame({"Hour": list(model.H)})
    Q_LineData = pd.DataFrame({"Hour": list(model.H)})

    for i, j in model.L:
        
        P_LineData[f"{i}-{j}"] = [                  #Kolonnenavnet blir f"{i}-{j}" som er linjen mellom node i og j, verdiene blir aktiv effekt for alle timene på den linjen
            branch_results["P_MW"][(i, j, h)]
            for h in model.H
        ]

        Q_LineData[f"{i}-{j}"] = [
            branch_results["Q_MVar"][(i, j, h)]
            for h in model.H
        ]


    # Lagre hver resultattabell i en egen Excel-fil.
    NodeData.to_excel(
        result_folder / f"Voltages_{result_folder.name}.xlsx", sheet_name="Voltage_kV", index=False #.name henter ut navnet på mappen
    )

    P_LineData.to_excel(
        result_folder / f"P_flow_{result_folder.name}.xlsx", sheet_name="P_flow_MW", index=False
    )

    Q_LineData.to_excel(
        result_folder / f"Q_flow_{result_folder.name}.xlsx", sheet_name="Q_flow_MVAr", index=False
    )


    return()

def store_results_batteries(model, result_folder):  #Går nå motsatt vei som i adjusted data nå lager vi dictionary først og gjør om til pandas-tabell med DataFrame. adjusted data gjorde vi :  pandas-tabell--> dictionary med to.dict()
    all_battery_data={}

    for b in model.B:  #Legger til dictionary i dictionaryet -->  dobbelt dictionary, der første nøkkelen er feks Charging power, med vedrien til nytt dictionary der  nøkkelen er timen h og verdien er pyo.value(model.p_ch[h]) osv.
        battery_results = {
            "Charging active power [MW]": {},
            "Discharging active power [MW]": {},
            "Charging reactive power [MVar]": {},
            "Discharging reactive power [MVar]": {},
            "State of charge at the end of the period [MWh]": {},
            "FCR-N_capacity reserved [MW]": {}
        }

        for h in model.H: #Legger til dictionaty i dictionaryet -->  dobbelt dictionary, der første nøkkelen er feks Charging power, med vedrien til nytt dictionary der  nøkkelen er timen h og verdien er pyo.value(model.p_ch[h]) osv.
            battery_results["Charging active power [MW]"][h] = pyo.value(model.p_ch[b,h])  #pyo.value regner ut uttrykket og vi får den beregnede tallverdien fra Pyomo-variabelen. 
            battery_results["Discharging active power [MW]"][h] = pyo.value(model.p_dis[b,h])
            battery_results["Charging reactive power [MVar]"][h] = pyo.value(model.q_ch[b,h])
            battery_results["Discharging reactive power [MVar]"][h] = pyo.value(model.q_dis[b,h])
            battery_results["State of charge at the end of the period [MWh]"][h] = pyo.value(model.SOC[b,h])
            battery_results["FCR-N_capacity reserved [MW]"][h] = pyo.value(model.r_FCR_N[b,h])
      
     
        BatteryData = pd.DataFrame({                    #Konverterer til panda dataframe for å få excel fil, 
            "Hour": battery_results["Charging active power [MW]"].keys(), # der Hour blir overskriften, og verdiene i kolonnen blir timen
            "p_ch": battery_results["Charging active power [MW]"].values(),
            "p_dis": battery_results["Discharging active power [MW]"].values(),
            "q_ch": battery_results["Charging reactive power [MVar]"].values(),
            "q_dis": battery_results["Discharging reactive power [MVar]"].values(),
            "r_FCR_N": battery_results["FCR-N_capacity reserved [MW]"].values(),
            "soc": battery_results["State of charge at the end of the period [MWh]"].values()      
            
        })

        all_battery_data[b] = BatteryData  #Legger til i dictionaryet med alle batteriene, der nøkkelen er batterinavnet og verdien er panda tabellen med resultatene for det batteriet
# Nøklene i ordbøkene setter kolonneoverskriftene i Excel.


    
    battery_objective_rows = []
    #Lager radene for objektivverdiene for hvert batteri:
    for b in model.B:
        day_ahead = pyo.value(sum(
            model.Market_price[h]
            * (model.p_dis[b, h] - model.p_ch[b, h] * model.VAT)
            for h in model.H
        ))
        fcr_n = pyo.value(sum(
            model.C_FCR_N[h] * model.r_FCR_N[b, h]
            for h in model.H
        ))
        penalty = pyo.value(model.Penalty_cost * sum(
            model.q_ch[b, h] + model.q_dis[b, h]
            for h in model.H
        ))

        grid_tariff = pyo.value(model.VAT * (model.c_demand[b] + model.c_energy[b]))

        
        # Demand charge
        grid_demand = pyo.value(model.VAT * model.c_demand[b])

        # Total energy charge
        grid_energy = pyo.value(model.VAT * model.c_energy[b])

        # Energy charge for withdrawal (charging)
        grid_energy_withdrawal = pyo.value(sum(
            model.p_ch[b,h] * (model.C_energy_ch + model.C_consumption)
            for h in model.H
        ) * model.VAT)

        # Energy charge for injection (discharging)
        grid_energy_injection = pyo.value(sum(
            model.p_dis[b,h] * (
                model.C_feed_in + model.Market_price[h] * model.Marginal_loss_rate
            )
            for h in model.H
        ) * model.VAT)
                
        

        
        battery_objective_rows.append({
            "Battery": f"Battery {b}",  # Radnavn, f.eks. Battery 1 eller Battery 2
            "Total_Objective_Value_[EUR]": day_ahead + fcr_n - penalty-grid_tariff,
            "Revenue_DayAhead_EUR": day_ahead,
            "Revenue_FCR-N_EUR": fcr_n,
            "Penalty_cost_EUR": penalty,
            "Grid_tariff_cost_EUR": grid_tariff,
            "Grid_demand_charge_EUR": grid_demand,
            "Grid_energy_charge_EUR": grid_energy,
            "Grid_energy_withdrawal_EUR": grid_energy_withdrawal,
            "Grid_energy_injection_EUR": grid_energy_injection
        })

    #Lager raden for total objektivverdi for alle batteriene samlet:
    total_row = {
        "Battery": "Total",  # Radnavn for alle batteriene samlet
        "Total_Objective_Value_[EUR]": pyo.value(model.objective),
        "Revenue_DayAhead_EUR": sum(
            row["Revenue_DayAhead_EUR"] for row in battery_objective_rows
        ),
        "Revenue_FCR-N_EUR": sum(
            row["Revenue_FCR-N_EUR"] for row in battery_objective_rows
        ),
        "Penalty_cost_EUR": sum(
            row["Penalty_cost_EUR"] for row in battery_objective_rows
        ),
        "Grid_tariff_cost_EUR": sum(
            row["Grid_tariff_cost_EUR"] for row in battery_objective_rows
        ),
        "Grid_demand_charge_EUR": sum(
            row["Grid_demand_charge_EUR"] for row in battery_objective_rows
        ),
        "Grid_energy_charge_EUR": sum(
            row["Grid_energy_charge_EUR"] for row in battery_objective_rows
        ),
        "Grid_energy_withdrawal_EUR": sum(
            row["Grid_energy_withdrawal_EUR"] for row in battery_objective_rows
        ),
        "Grid_energy_injection_EUR": sum(
            row["Grid_energy_injection_EUR"] for row in battery_objective_rows
)
    }

    ObjectiveData = pd.DataFrame([total_row, *battery_objective_rows]) #samler begge radene lager over og lager tabellen i excel. "*" brukes for å pakke ut listen med batteri-rader. 

    

    with pd.ExcelWriter(result_folder / f"Battery_results_{result_folder.name}.xlsx") as writer:
        
        for b in model.B:
            all_battery_data[b].to_excel(
                writer, sheet_name=f"Battery_{b}_results", index=False      # index=False gjør at vi ikke får med index kolonnen i excel filen, men kun de kolonnene vi har laget.
            )  #skriver til xlsx filen
        
        ObjectiveData.to_excel(writer,sheet_name="Objective_results", index = False)  #skriver til xlsx filen

    


    return()


#PLOTTER SPENNINGSPROFILEN TIL BUSSEN MED LAVEST SPENNING I FEBRUAR:
def plot_voltages(model, result_folder):

    hours = list(model.H)

    # Finn buss med lavest spenning i løpet av hele perioden
    min_bus = None
    min_voltage = float("inf") #starter med uendelg som verdi. 
    min_hour = None

    for n in model.N:
        for h in model.H:

            voltage_pu = pyo.value(model.v[n, h]) ** 0.5

            if voltage_pu < min_voltage:
                min_voltage = voltage_pu
                min_bus = n
                min_hour = h

    # Spenningsprofilen for denne bussen
    voltage_pu = [
        pyo.value(model.v[min_bus, h]) ** 0.5
        for h in model.H
    ]

    # Plot
    plt.figure(figsize=(10.5, 5))

    plt.plot(hours, voltage_pu,
             color="#285A9F",
             label=f"Bus {min_bus}",
             linewidth=1.2)

    # Spenningsgrenser
    plt.axhline(
        y=0.9,
        linestyle="--",
        color = "#C94D79",
        label="V_min"
    )


    plt.xlabel("Hour")
    plt.ylabel("Voltage [p.u.]")
    plt.legend()
    plt.grid()

    plt.tight_layout()

    plt.savefig(
        result_folder / "Minimum_voltage_bus.png",
        dpi=300
    )

    plt.show()

    print(
        f"Lowest voltage: {min_voltage:.4f} p.u. "
        f"at bus {min_bus}, hour {min_hour}"
    )

"""""
#PINTER SPENNINGEN I ALLE BUSSENE FOR EN TILFELDIG VALGT TIME:
import random

def plot_voltage_buses(model, result_folder):

    # Velg en tilfeldig time
    hour = random.choice(list(model.H))

    buses = list(model.N)

    # Spenning i p.u. for hver buss i valgt time
    voltage_pu = [
        pyo.value(model.v[n, hour]) ** 0.5
        for n in model.N
    ]

    # Plot
    plt.figure(figsize=(10.5, 5))

    plt.plot(
        buses,
        voltage_pu,
        color="#285A9F",
        linewidth=1.2
    )

    # Spenningsgrenser
    plt.axhline(
        y=0.9,
        linestyle="--",
        color="#C94D79",
        label="V_min"
    )

    plt.axhline(
        y=1.1,
        linestyle="--",
        color="#C94D79",
        label="V_max"
    )

    plt.xlabel("Bus")
    plt.ylabel("Voltage [p.u.]")
    plt.legend()
    plt.grid()

    plt.tight_layout()

    # Lagre figuren
    plt.savefig(
        result_folder / f"Voltage_buses_hour_{hour}.png",
        dpi=300
    )

    plt.show()

    print(f"Selected random hour: {hour}")

"""

