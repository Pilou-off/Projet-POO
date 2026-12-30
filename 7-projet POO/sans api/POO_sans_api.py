import folium, csv
from folium.plugins import MarkerCluster

class Station:
    def __init__(self, dico):
        self.cp = dico["Code postal"]
        self.adresse = dico["Adresse"]
        self.ville = dico["Ville"]
        lat, lon = dico["geom"].split(', ')
        self.coord = [float(lat), float(lon)]
        self.prix = {
            "gazole": dico["Prix Gazole"],
            "sp95": dico["Prix SP95"],
            "e85": dico["Prix E85"],
            "gplc": dico["Prix GPLc"],
            "e10": dico["Prix E10"],
            "sp98": dico["Prix SP98"]
        }
        self.automate = bool(dico["Automate 24-24 (oui/non)"] == 'Oui')
        self.departement = dico["Département"]
        self.code_departement = dico["code_departement"]
        self.region = dico["Région"]

    def get_prix(self, carburant):
        """Retourne le prix en float ou None si la station ne vend pas ce carburant"""
        valeur = self.prix.get(carburant, "").strip()
        if not valeur:
            return None
        return float(valeur.replace(',', '.'))

    def popup_clic(self, carburant_actif, est_moins_cher): #avec ia pour mettre en gras et pour que ça soit beau
        """Tous les carburants + automate 24/24"""
        noms_carburants = {
            "gazole": "Gazole",
            "sp95": "SP95",
            "e10": "SP95-E10",
            "sp98": "SP98",
            "e85": "E85",
            "gplc": "GPLc"
        }

        lignes_prix = []
        for cle, nom in noms_carburants.items():
            p = self.get_prix(cle)
            if p is not None:
                if cle == carburant_actif:
                    
                    lignes_prix.append(f"<li><b>{nom} : {p:.3f} €</b></li>")      
                else:
                    lignes_prix.append(f"<li>{nom} : {p:.3f} €</li>")

        liste_html = f"<ul style='margin: 5px 0; padding-left: 18px;'>{''.join(lignes_prix)}</ul>"
        texte_automate = "Oui" if self.automate else "Non"
        badge_record = "<div style='color:#1f77b4; font-weight:bold; margin-bottom:4px;'>★ MEILLEUR PRIX ★</div>" if est_moins_cher else ""

        return (
            f"<div style='font-family: Arial, sans-serif; font-size: 13px;'>"
            f"{badge_record}"
            f"<b>{self.ville}</b> ({self.cp})<br>"
            f"<span style='color:#555;'>{self.adresse}</span><br>"
            f"<hr style='margin: 6px 0;'>"
            f"<b>Automate 24/24 :</b> {texte_automate}<br>"
            f"<b>Carburants vendus :</b>"
            f"{liste_html}"
            f"</div>"
        )

    def creer_marqueur(self, carburant, prix_min, seuil_bas, seuil_haut):
        """Crée un marqueur coloré avec toutes les infos de la station au clic."""
        prix_actuel = self.get_prix(carburant)
        if prix_actuel is None:
            return None

        est_moins_cher = (prix_actuel == prix_min) 

        if est_moins_cher:                              #bleu   :   meilleurs prix
            couleur = "blue"
            icone = "star"
        elif prix_actuel <= seuil_bas:                  #vert   :   min -> Prix_min + 1/3 de l'écart
            couleur = "green"
            icone = "gas-pump"
        elif prix_actuel <= seuil_haut:                 #orange :   Prix_min + 1/3 de l'écart -> Prix_min + 2/3 de l'écart
            couleur = "orange"
            icone = "gas-pump"
        else:                                           #rouge  :   Prix_min + 2/3 de l'écart -> max
            couleur = "red"
            icone = "gas-pump"

        html_popup = self.popup_clic(carburant, est_moins_cher)

        return folium.Marker(
            location=self.coord,
            popup=folium.Popup(html_popup, max_width=280),
            tooltip=f"{self.ville} : {prix_actuel:.3f} € ({carburant.upper()})",
            icon=folium.Icon(color=couleur, icon=icone, prefix="fa")
        )

# --- 1. CHARGEMENT DU CSV ---
stations = []
with open(r'7-projet POO\prix-des-carburants-en-france-flux-instantane-v2.csv', newline='', encoding="utf-8-sig") as fichier:
    lectureCSV = csv.DictReader(fichier, delimiter=';')
    for ligne in lectureCSV:
        if ligne.get("geom"):
            stations.append(Station(dict(ligne)))

# --- 2. CHOIX DU DÉPARTEMENT (OU FRANCE ENTIÈRE SI VIDE / INVALIDE) ---
choix_dept = input("Entrez le nom ou numéro du département (laissez vide pour toute la France) : ")

if choix_dept:
    stations_cibles = [
        s for s in stations
        if s.departement.lower() == choix_dept.lower() or s.code_departement.lstrip("0") == choix_dept.lstrip("0")
    ]
else:
    stations_cibles = []

if not stations_cibles:
    if choix_dept:
        print(f"Département '{choix_dept}' introuvable. Affichage de toutes les stations de France.")
    else:
        print("Aucun département saisi. Affichage de toutes les stations de France.")
    stations_cibles = stations
    mode_france_entiere = True
    lat_centre, lon_centre, zoom = 46.71, 2.0, 6
else:
    mode_france_entiere = False
    lat_centre = sum(s.coord[0] for s in stations_cibles) / len(stations_cibles)
    lon_centre = sum(s.coord[1] for s in stations_cibles) / len(stations_cibles)
    zoom = 9

# --- 3. CRÉATION DE LA CARTE ---
carte = folium.Map(location=[lat_centre, lon_centre], zoom_start=zoom, tiles=None)
folium.TileLayer("OpenStreetMap", control=False).add_to(carte)

# --- 4. GÉNÉRATION DES CALQUES EXCLUSIFS PAR CARBURANT ---
carburants = {
    "gazole": "Gazole",
    "sp95": "SP95",
    "e10": "SP95-E10",
    "sp98": "SP98",
    "e85": "Superéthanol E85",
    "gplc": "GPLc"
}

for cle_carb, nom_affiche in carburants.items():
    calque = folium.FeatureGroup(name=nom_affiche, overlay=False, show=(cle_carb == "gazole"))
    stations_valides = [s for s in stations_cibles if s.get_prix(cle_carb) is not None]
    
    if stations_valides:
        liste_prix = [s.get_prix(cle_carb) for s in stations_valides]
        prix_min = min(liste_prix)
        prix_max = max(liste_prix)
        
        ecart = (prix_max - prix_min) / 3
        seuil_bas = prix_min + ecart
        seuil_haut = prix_min + 2 * ecart

        conteneur = MarkerCluster().add_to(calque) if mode_france_entiere else calque

        for s in stations_valides:
            marqueur = s.creer_marqueur(cle_carb, prix_min, seuil_bas, seuil_haut)
            if marqueur:
                marqueur.add_to(conteneur)
                
    calque.add_to(carte)

folium.LayerControl(collapsed=False).add_to(carte)
carte.save("carte.html")
print(f"Carte générée dans 'carte.html' avec {len(stations_cibles)} stations !")
