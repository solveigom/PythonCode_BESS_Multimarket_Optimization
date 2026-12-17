from numpy import rint
import pyomo.environ as pyo
from pyomo.opt import SolverFactory

from Combined_model import run_model
from Results_CombinedModel import store_results_LinDistFlow,store_results_batteries, plot_voltages # plot_voltage_buses

from pathlib import Path


if __name__ == "__main__": 
    """
    Casevalg
    """""
    #Bestemm case som skal kjøres
    case = 0
    # Fast mappe der alle inputmappene ligger
    input_base = Path(r"C:\Users\solve\Prosjektoppgave\InputData\Caser")

    # Velger automatisk inputmappen for den valgte casen
    folder = input_base / f"Case{case}"
    
    """
    Modellvalg
    """
    #Bygger modellen
    model = run_model(folder)

    #Løser modellen
    opt = SolverFactory("gurobi")
    #opt.options["Presolve"] = 0 
    #opt.options["DualReductions"] = 0 
    results = opt.solve(model, load_solutions=True)


if pyo.check_optimal_termination(results):
    model.solutions.load_from(results)

    """
    Resultatlagring
    """
    #Må sørge for at resultatene lagres underpappen Results, og for riktig case nummer

    # Fast mappe der alle resultatmappene ligger
    result_base = Path(r"C:\Users\solve\Prosjektoppgave\FullModelCases\Results")

    # Velger automatisk Case0, Case1, Case2 osv.
    result_folder = result_base / f"Case{case}" #results_folder er en Path-objekt som representerer mappen der resultatene for den valgte casen skal lagres.


    # Sjekk om solver fant en optimal løsning
    if pyo.check_optimal_termination(results):
        store_results_LinDistFlow(model, result_folder) #lagrer resultatene for lindistflow i en excel fil i resultatmappen for den valgte casen
        store_results_batteries(model, result_folder) # Samme for batteriresultatene
        plot_voltages(model, result_folder) #plotter spenningene i alle noder og lagrer som png fil i resultatmappen for den valgte casen
        # plot_voltage_buses(model, result_folder)
    else:
        print("Results were not stored, solver did not find an optimal solution.")


    
