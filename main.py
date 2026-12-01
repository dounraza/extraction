import csv
import json
import os
import requests
import pandas as pd
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

# ============================================================
# CONFIGURATION
# ============================================================

PARSE_APP_ID = os.getenv("PAY_PARSE_APP_ID")
PARSE_MASTER_KEY = os.getenv("PAY_PARSE_MASTER_KEY")
PARSE_URL = os.getenv("PAY_PARSE_URL")

# Classes Parse
VEHICLE_CLASS = "TaxibrousseVehicle"
QUITUS_CLASS = "CppQuitus"

# Fichiers de sortie
VEHICLE_FILE = "vehicule_cooperative_productName.csv"
COOPERATIVE_FILE = "cooperative_products.csv"
QUITUS_FILE = "quitus_aujourdhui.xlsx"


# ============================================================
# PARSE REQUEST
# ============================================================

HEADERS = {
    "X-Parse-Application-Id": PARSE_APP_ID,
    "X-Parse-Master-Key": PARSE_MASTER_KEY,
    "Content-Type": "application/json",
}

def parse_get(path, params=None):
    url = f"{PARSE_URL}/{path}"
    response = requests.get(url, headers=HEADERS, params=params, timeout=60)
    if not response.ok:
        print(f"Erreur Parse: {response.status_code} - {response.text}")
        response.raise_for_status()
    return response.json()

# ============================================================
# RECUPERATION
# ============================================================

def get_quitus_data():
    today_str = datetime.now(timezone.utc).strftime("%d/%m/%Y")

    where_query = {
        "departureDate": {
            "$gte": f"{today_str} 03:00:00",
            "$lte": f"{today_str} 20:00:00"
        }
    }
    params = {
        "where": json.dumps(where_query),
        "limit": 1000,
    }

    data = parse_get(f"classes/{QUITUS_CLASS}", params)
    return data.get("results", [])

# ============================================================
# MAIN
# ============================================================

def main():
    if not PARSE_APP_ID or not PARSE_MASTER_KEY or not PARSE_URL:
        raise RuntimeError("Configuration Parse manquante dans .env")

    print("Récupération des Quitus...")
    quitus_data = get_quitus_data()
    print(f"Quitus récupérés : {len(quitus_data)}")

    if quitus_data:
        df = pd.DataFrame(quitus_data)
        df.to_excel(QUITUS_FILE, index=False)
        print(f"Fichier créé : {QUITUS_FILE}")
    else:
        print("Aucun quitus trouvé pour aujourd'hui.")

    print("\nTerminé.")

if __name__ == "__main__":
    main()