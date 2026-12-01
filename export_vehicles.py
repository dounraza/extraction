import os
import requests
import pandas as pd
from dotenv import load_dotenv


# ============================================================
# CHARGEMENT CONFIGURATION
# ============================================================

load_dotenv()

PARSE_APP_ID = os.getenv("PAY_PARSE_APP_ID")
PARSE_MASTER_KEY = os.getenv("PAY_PARSE_MASTER_KEY")
PARSE_REST_KEY = os.getenv("PAY_PARSE_API_REST_KEY")
PARSE_URL = os.getenv("PAY_PARSE_URL")

VEHICLE_CLASS = "TaxibrousseVehicle"

OUTPUT_FILE = "export_taxibrousse.xlsx"


# ============================================================
# VERIFICATION CONFIGURATION
# ============================================================

def check_config():
    missing = []

    if not PARSE_APP_ID:
        missing.append("PAY_PARSE_APP_ID")

    if not PARSE_MASTER_KEY:
        missing.append("PAY_PARSE_MASTER_KEY")

    if not PARSE_URL:
        missing.append("PAY_PARSE_URL")

    if missing:
        raise RuntimeError(
            "Variables manquantes dans .env : "
            + ", ".join(missing)
        )

    print("========================================")
    print("Configuration")
    print("========================================")
    print(f"Parse URL : {PARSE_URL}")
    print(f"App ID    : {PARSE_APP_ID}")
    print(f"Classe    : {VEHICLE_CLASS}")
    print()


# ============================================================
# HEADERS PARSE
# ============================================================

HEADERS = {
    "X-Parse-Application-Id": PARSE_APP_ID,
    "X-Parse-Master-Key": PARSE_MASTER_KEY,
    "Content-Type": "application/json",
}


# ============================================================
# REQUETE PARSE
# ============================================================

def parse_get(path, params=None):
    url = f"{PARSE_URL.rstrip('/')}/{path.lstrip('/')}"

    response = requests.get(
        url,
        headers=HEADERS,
        params=params,
        timeout=60,
    )

    if not response.ok:
        print()
        print("========================================")
        print("ERREUR PARSE")
        print("========================================")
        print("URL :", response.url)
        print("STATUS :", response.status_code)
        print("BODY :", response.text)
        print()

        response.raise_for_status()

    return response.json()


# ============================================================
# RECUPERATION DES VEHICULES
# ============================================================

def get_vehicles():
    vehicles = []

    skip = 0
    limit = 1000

    print("========================================")
    print("Récupération des véhicules")
    print("========================================")

    while True:

        params = {
            "limit": limit,
            "skip": skip,

            # Récupération des relations
            #
            # TaxibrousseVehicle
            #       |
            #       └── product
            #              |
            #              └── catalog
            #
            "include": "product,product.catalog",
        }

        data = parse_get(
            f"classes/{VEHICLE_CLASS}",
            params=params,
        )

        results = data.get("results", [])

        if not results:
            break

        vehicles.extend(results)

        print(
            f"Véhicules récupérés : {len(vehicles)}"
        )

        if len(results) < limit:
            break

        skip += limit

    print()
    print(f"Total véhicules : {len(vehicles)}")
    print()

    return vehicles


# ============================================================
# HELPERS
# ============================================================

def get_pointer_name(value):
    """
    Récupère le nom d'un objet Parse.

    On essaie plusieurs champs possibles.
    """

    if not isinstance(value, dict):
        return ""

    # Priorité au champ name
    if value.get("name"):
        return str(value["name"])

    # Fallbacks
    for field in [
        "title",
        "label",
        "code",
        "username",
    ]:
        if value.get(field):
            return str(value[field])

    # Dernier recours : objectId
    return str(value.get("objectId", ""))


def get_vehicle_name(vehicle):
    """
    Détermine le nom/identifiant du véhicule.

    Adapte cette liste si ton champ réel possède
    un autre nom.
    """

    possible_fields = [
        "name",
        "registrationNumber",
        "registration",
        "immatriculation",
        "plateNumber",
        "plate",
        "vehicleNumber",
        "code",
    ]

    for field in possible_fields:

        value = vehicle.get(field)

        if value is not None and value != "":
            return str(value)

    # Si aucun champ n'est trouvé,
    # on utilise l'objectId Parse
    return str(vehicle.get("objectId", ""))


# ============================================================
# EXTRACTION DES DONNEES
# ============================================================

def extract_data(vehicles):

    vehicle_rows = []

    cooperative_products = {}

    print("========================================")
    print("Traitement des données")
    print("========================================")

    skipped_without_product = 0
    skipped_without_catalog = 0

    for vehicle in vehicles:

        # ----------------------------------------------------
        # VEHICULE
        # ----------------------------------------------------

        vehicle_name = get_vehicle_name(vehicle)

        # ----------------------------------------------------
        # PRODUCT
        # ----------------------------------------------------

        product = vehicle.get("product")

        if not isinstance(product, dict):

            skipped_without_product += 1

            continue

        product_name = product.get("name", "")

        product_name = (
            str(product_name)
            if product_name is not None
            else ""
        )

        # ----------------------------------------------------
        # CATALOG
        # ----------------------------------------------------

        catalog = product.get("catalog")

        if not isinstance(catalog, dict):

            cooperative_name = ""

            skipped_without_catalog += 1

        else:

            cooperative_name = get_pointer_name(
                catalog
            )

        # ----------------------------------------------------
        # ONGLET VEHICULES
        # ----------------------------------------------------

        vehicle_rows.append({
            "vehicule": vehicle_name,
            "cooperative": cooperative_name,
            "productName": product_name,
        })

        # ----------------------------------------------------
        # ONGLET COOPERATIVES
        # ----------------------------------------------------

        if cooperative_name:

            if cooperative_name not in cooperative_products:
                cooperative_products[cooperative_name] = set()

            if product_name:
                cooperative_products[
                    cooperative_name
                ].add(product_name)

    print(
        f"Lignes véhicules : {len(vehicle_rows)}"
    )

    print(
        f"Véhicules sans product : "
        f"{skipped_without_product}"
    )

    print(
        f"Produits sans catalog : "
        f"{skipped_without_catalog}"
    )

    print()

    return vehicle_rows, cooperative_products


# ============================================================
# CREATION EXCEL
# ============================================================

def write_excel(
    vehicle_rows,
    cooperative_products,
):

    print("========================================")
    print("Création du fichier Excel")
    print("========================================")

    # --------------------------------------------------------
    # DATAFRAME VEHICULES
    # --------------------------------------------------------

    df_vehicles = pd.DataFrame(
        vehicle_rows,
        columns=[
            "vehicule",
            "cooperative",
            "productName",
        ],
    )

    # --------------------------------------------------------
    # DATAFRAME COOPERATIVES
    # --------------------------------------------------------

    cooperative_rows = []

    for cooperative in sorted(
        cooperative_products.keys()
    ):

        products = cooperative_products[
            cooperative
        ]

        for product in sorted(products):

            cooperative_rows.append({
                "cooperative": cooperative,
                "productName": product,
            })

    df_cooperatives = pd.DataFrame(
        cooperative_rows,
        columns=[
            "cooperative",
            "productName",
        ],
    )

    # --------------------------------------------------------
    # CREATION XLSX
    # --------------------------------------------------------

    with pd.ExcelWriter(
        OUTPUT_FILE,
        engine="openpyxl",
    ) as writer:

        df_vehicles.to_excel(
            writer,
            sheet_name="Vehicules",
            index=False,
        )

        df_cooperatives.to_excel(
            writer,
            sheet_name="Cooperatives",
            index=False,
        )

        # ----------------------------------------------------
        # FORMATAGE DES COLONNES
        # ----------------------------------------------------

        workbook = writer.book

        # ====================================================
        # FEUILLE VEHICULES
        # ====================================================

        ws_vehicles = workbook["Vehicules"]

        # Largeur des colonnes
        ws_vehicles.column_dimensions[
            "A"
        ].width = 25

        ws_vehicles.column_dimensions[
            "B"
        ].width = 35

        ws_vehicles.column_dimensions[
            "C"
        ].width = 40

        # Freeze header
        ws_vehicles.freeze_panes = "A2"

        # Filtre automatique
        ws_vehicles.auto_filter.ref = (
            ws_vehicles.dimensions
        )

        # ====================================================
        # FEUILLE COOPERATIVES
        # ====================================================

        ws_cooperatives = workbook[
            "Cooperatives"
        ]

        ws_cooperatives.column_dimensions[
            "A"
        ].width = 35

        ws_cooperatives.column_dimensions[
            "B"
        ].width = 40

        ws_cooperatives.freeze_panes = "A2"

        ws_cooperatives.auto_filter.ref = (
            ws_cooperatives.dimensions
        )

    print()
    print("Fichier Excel créé :")
    print(OUTPUT_FILE)
    print()

    print(
        f"Nombre de véhicules : "
        f"{len(df_vehicles)}"
    )

    print(
        f"Nombre de relations "
        f"coopérative/product : "
        f"{len(df_cooperatives)}"
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("========================================")
    print(" EXPORT TAXIBROUSSE")
    print("========================================")
    print()

    # 1. Vérification configuration
    check_config()

    # 2. Récupération Parse
    vehicles = get_vehicles()

    # 3. Extraction
    (
        vehicle_rows,
        cooperative_products,
    ) = extract_data(vehicles)

    # 4. Création Excel
    write_excel(
        vehicle_rows,
        cooperative_products,
    )

    print("========================================")
    print("Terminé !")
    print("========================================")


# ============================================================
# EXECUTION
# ============================================================

if __name__ == "__main__":
    main()
