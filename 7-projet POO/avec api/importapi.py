import os
import requests

# Définit le chemin exact dans le dossier "avec api"
dossier_courant = os.path.dirname(os.path.abspath(__file__))
chemin_csv = os.path.join(dossier_courant, "carburants.csv")

# Vérifie si le fichier existe déjà avant de télécharger
if os.path.exists(chemin_csv):
    print("Le fichier carburants.csv existe déjà, téléchargement ignoré.")
else:
    url = "https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/prix-des-carburants-en-france-flux-instantane-v2/exports/csv"

    params = {
        "delimiter": ";",
        "list_separator": ",",
        "quote_all": "false",
        "with_bom": "false"
    }

    response = requests.get(url, params=params, timeout=30)

    print("Code HTTP :", response.status_code)

    if response.status_code == 200:
        with open(chemin_csv, "wb") as fichier:
            fichier.write(response.content)
            
        print("Téléchargement réussi !")
    else:
        print("Erreur :", response.text)
