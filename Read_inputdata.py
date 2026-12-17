from pathlib import Path
import pandas as pd 


def read_input_data(folder):
    data = {}  # Tom dictionary for å lagre innhold fra filene

    for file_path in Path(folder).iterdir():  # Path(folder) gjør mappenavnet om til en Path som Python kan arbeide med
                                              # .iterdir() gir oss innholdet i mappen, ett element/fil om gangen
#Hvis dataen er csv-format:
        if file_path.suffix.lower() == ".csv":  # Hvis filnavnet slutter på .csv, les den som CSV --> .suffix.lower() henter ut filendelsen(csv/xls..)
            data[file_path.stem] = pd.read_csv(file_path, sep=";")  # .stem henter ut kun filnavnet uten endelse. Nøkkelen blir filnavnet, verdien blir innholdet i filen. 

#Hvis dataen er excel-format:
        elif file_path.suffix.lower() in (".xlsx", ".xls"): #hvis filnavnet slutter på .xlsx eller .xls, les som excel fil
          
            excel_file = pd.ExcelFile(file_path)  # ExcelFile() gir oversikt over filen, som gjør at vi kan bruke .sheet_names tilå hente ut sheets

            if len(excel_file.sheet_names) == 1:  # Filen har kun ett sheet, med eget navn, bruk filnanvet som nøkkel
                data[file_path.stem] = pd.read_excel(excel_file)

            else:
                # Flere ark: les bare arkene vi trenger nå, "bus" og "branch". Per nå bruker vi kun csv-filene for bus og branch, men vi kan bruke denne koden hvis vi kun får tilgang til excel, eller vi får inn andre excel ark med flere sheets. 
                for sheet_name in excel_file.sheet_names:
                    data[sheet_name] = pd.read_excel(
                    excel_file, sheet_name=sheet_name    #Navnet på sheetet blir nøkkelen, innholdet i sheetet blir verdien
                        )
    return data


