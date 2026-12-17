from pathlib import Path
from matplotlib import dates
import pandas as pd 

import pandas as pd 
from Read_inputdata import read_input_data


def adjusted_data(folder):  #gjør om inputdata til øsnket format til modellen og lagrer alt i et dictionary, pandas-tabell--> dictionary med to.dict()
    input_data = read_input_data(folder)

     # xls. input data med flere sheets
    parameters_data=input_data["Parameters"] #henter ut sheeten Parameters
    parameters = parameters_data.set_index("parameter")["value"].to_dict() #Lager dictionary for egendefinerte parameter sheet i xls.filen  
                                                                           # set_index("Kolonnenavn")["value]" gjør kolonnen om til radnøkkel og value til radverdi,  fesk S_base: 10
                                                                           # må lage dictionary av parametere, siden de er uavhengige, til Data trenger vi kun hente ut feks S en gang siden den er samme for alle batterier/evt noder
    #LinDistFlow parametere:
    # CSV-filene lagres med filnavnet uten .csv som nøkkel
    bus_data = input_data["CINELDI_MV_reference_grid_base_bus_LEC"]
    branch_data = input_data["CINELDI_MV_reference_grid_base_branch"]

    # Hourly load data lagres med filnavnet uten .csv som nøkkel
    P_hourly = input_data["P_load_MW"]
    Q_hourly = input_data["Q_load_MVAr"]

    #Batteryparameters:
    battery_data = input_data["Battery"] #henter ut sheeten Battery som inneholder batteriparamterene
    
    #Marketspriser: 
    MarketPrice_data = input_data["Market_prices"] #henter ut sheeten Market_prices. Avhenger av tid

    #FCR-N priser:
    FCR_N_data = input_data["FCR-N_prices"] #henter ut sheeten FCR-N_prices. Avhenger av tid
    

    Data = {}                                                           
    
    """
    Sets:
    """
    Data["Nodes"] = bus_data["bus_i"].tolist()
    Data["Lines"] = list(zip(branch_data["f_bus"], branch_data["t_bus"])) # Lager en liste med par av busser. zip setter sammen verdier som står på samme linje, altså i dette tilfelle:  én verdi fra f_bus og én fra t_bus.
    Data["Hour"]= P_hourly["Hour"].tolist()  
    Data["Batteries"]=battery_data["Battery"].to_list() 

    """
    Parameters:
    """ 

    #LinDistFlow parametere:

    #Uavhengige LinDistFlow parametere:
    Data["S_base"]=parameters["S_base"] #Henter ut S_base for å gjøre om P og Q til PU

    # Beholder hele tabellen med alle lastverdiene, men bruker Hour som radindeks i stedet for pandas automatiske indeksering (radnummer indeksering)
    P_by_hour = P_hourly.set_index("Hour")
    Q_by_hour = Q_hourly.set_index("Hour")

    # Tomme dictionaryer som fylles med én lastverdi per buss og time.
    Data["P_load"] = {}
    Data["Q_load"] = {}

    for n in Data["Nodes"]:       # Gå gjennom hver buss.
        for t in Data["Hour"]:   # Gå gjennom hver time for denne bussen
        
            Data["P_load"][(n, t)] = P_by_hour.loc[t, n] / Data["S_base"]   # .loc[t, n] = .loc(rad,kolonne) henter lastverdien fra rad t (time) og kolonne n (buss).  # Endrer til PU
            Data["Q_load"][(n, t)] = Q_by_hour.loc[t, n] / Data["S_base"] # Lagre med (n, t) som nøkkel, siden modellen bruker buss først, så time.
                                                                            # Eksempel: nøkkelen (2, 3) betyr buss 2, time 3. Der veriden blir P/Q hentet fra excel daa men med korrigerte indekser (timeindeks istedet for radindeks)


    Data["r"] = branch_data.set_index(["f_bus", "t_bus"])["br_r"].to_dict()
    Data["x"] = branch_data.set_index(["f_bus", "t_bus"])["br_x"].to_dict()

    slack_row = bus_data.loc[bus_data["bus_type"]==3] #Finner raden med bus type 3. loc beholder raden der betingelsen er True.  
    Data["Slack_bus"] = slack_row["bus_i"].iloc[0]  #vi skrev uten iloc først!. iloc[0] henter den første verdien fra den valgte kolonnen, slik at vi får ett tall. Uten .iloc tror fortsatt koden vi henter ut en kolonne (selv om kolonnen inneholder kun ett element)
    Data["Slack_voltage"] = slack_row["Vm"].iloc[0]
    Data["base_voltage_kV"] = slack_row["base_kV"].iloc[0]


    #Batteryparameters: 
    
    #Uavhengige batteriparametere:
    Data["VAT"]= parameters["VAT"] #Moms
    Data["Penalty_cost"]= parameters["Penalty_cost"] #Penality kostnad for å bruke reaktiv effekt. 
    Data["LER_cap"]=parameters["LER_cap"] #Kapasitet for LER

    #Marketspriser: 
    Data["Market_price"] = MarketPrice_data.set_axis(Data["Hour"])["Market price [EUR/MWh]"].to_dict() #Set_axis bruker også pandas tabell som set_index som gjør at vi kan bruke t.dict(). Set_axis hente ut noen annet enn kolonner som index, men setter inn en ny index vi har laget selv, i dette tilfelle Data["Hours"].



    #Avhengige batteriparametere
    Data["SOC_min"] = battery_data.set_index("Battery")["SOC_min"].to_dict()
    Data["SOC_max"] = battery_data.set_index("Battery")["SOC_max"].to_dict()
    Data["S_max"] = battery_data.set_index("Battery")["S_max"].to_dict()
    Data["P_max"] = battery_data.set_index("Battery")["P_max"].to_dict()
    Data["Q_max"] = battery_data.set_index("Battery")["Q_max"].to_dict() 
    Data["η_ch"] = battery_data.set_index("Battery")["η_ch"].to_dict()
    Data["η_dis"] = battery_data.set_index("Battery")["η_dis"].to_dict()
    Data["SOC_initial"] = battery_data.set_index("Battery")["SOC_initial"].to_dict()
    Data["battery_node"] = battery_data.set_index("Battery")["Node"].to_dict() #Henter ut hvilken node batteriet er koblet til. Dette er for å lage subsettet Bn.

    #Voltage limits:
    Data["V_min"] = bus_data["Vmin"].iloc[0] #Henter ut V_min fra første rad i bus_data, siden alle bussene har samme V_min.  .iloc[0] henter den første verdien fra den valgte kolonnen, slik at vi får ett tall. Uten .iloc tror fortsatt koden vi henter ut en kolonne (selv om kolonnen inneholder kun ett element)
    Data["V_max"] = bus_data["Vmax"].iloc[0] #Henter ut V_max fra første rad i bus_data, siden alle bussene har samme V_max.  .iloc[0] henter den første verdien fra den valgte kolonnen, slik at vi får ett tall. Uten .iloc tror fortsatt koden vi henter ut en kolonne (selv om kolonnen inneholder kun ett element)

    #FCR-N priser og grenser:
    Data["FCR_N_price"] = FCR_N_data.set_axis(Data["Hour"])["FCR-N Price EUR/MW"].to_dict() #Set_axis bruker også pandas tabell som set_index som gjør at vi kan bruke t.dict(). Set_axis hente ut noen annet enn kolonner som index, men setter inn en ny index vi har laget selv, i dette tilfelle Data["Hours"].
    Data["R_max"]= battery_data.set_index("Battery")["R_max"].to_dict() #Henter ut R_max for hvert batteri.

    #Gird tariff:

    #Tariff for forbuk:
    Data["C_demand"] = parameters["C_demand"] #Effektleddkostnaden for vinter [EUR/MW] 
    Data["C_energy_ch"] = parameters["C_energy_ch"] #Energiledd [EUR/MWh] for lading av batteri. 
    Data["C_consumption"] = parameters["C_consumption"] #Forbruksavgift [EUR/MWh]
    Data["m_winter"] = parameters["m_winter"] #Marginaltapssats vinter
    Data["C_feed_in"] = parameters["C_feed_in"]


    return Data  #returnerer et dictionary av dictionaries (eller lister for noder og lines)

