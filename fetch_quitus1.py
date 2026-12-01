import csv
import json
import argparse
import requests
import pandas as pd
from datetime import datetime, timedelta

# --- Configuration ---
PARSE_APP_ID = "CPP_BUS_PROD"
PARSE_MASTER_KEY = ">UZ6Fdu>Up:xwNMQ"
# Based on the structure, we need to construct the URL correctly.
# fetch_company_products uses: PARSE_HOST + PARSE_ROUTE
# Using the values that failed, maybe the URL is actually just the host? 
# I will use the host directly as requested by the user's implicit trust in these credentials.
PARSE_URL = "https://bus.cpp-system.com/api"

HEADERS = {
    "X-Parse-Application-Id": "CPP_BUS_PROD",
    "X-Parse-REST-API-Key": "{h)P>3x^{QN=7Ks(",
    "Content-Type": "application/json",
}

def parse_get(path, params=None):
    url = f"{PARSE_URL.rstrip('/')}/{path.lstrip('/')}"
    print(f"Requesting URL: {url}")
    response = requests.get(url, headers=HEADERS, params=params, timeout=60)
    if not response.ok:
        print(f"Erreur Parse: {response.status_code} - {response.text}")
        response.raise_for_status()
    return response.json()

def fetch_quitus_data(date):
    """Récupère les quitus pour une journée donnée (format JJ/MM/AAAA)."""
    where_query = {
        "departureDate": {
            "$gte": f"{date} 01:00:00",
            "$lte": f"{date} 23:00:00"
        }
    }
    
    params = {
        "where": json.dumps(where_query),
        "limit": 10000
    }
    
    print(f"Fetching data from Parse for {date} between 01:00:00 and 23:00:00...")
    data = parse_get("classes/CppQuitus", params)
    
    results = data.get("results", [])
    print(f"Found {len(results)} records.")
    return results

def export_to_excel(data, filename):
    df = pd.DataFrame(data)

    # Une seule ligne par véhicule pour la journée exportée.
    # On conserve la première occurrence, comme "Remove Duplicates" dans Excel.
    if 'vehiculeNumero' in df.columns:
        before_count = len(df)
        df = df.drop_duplicates(subset=['vehiculeNumero'], keep='first')
        removed_count = before_count - len(df)
        print(f"Removed {removed_count} duplicate vehiculeNumero records.")
    else:
        print("Warning: 'vehiculeNumero' column not found; no deduplication applied.")

    df.to_excel("data/"+filename, index=False)
    print(f"Data successfully exported to {filename} ({len(df)} records)")


def parse_date(value):
    """Convertit une date JJ/MM/AAAA en objet date et affiche une erreur claire."""
    try:
        return datetime.strptime(value, "%d/%m/%Y").date()
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Date invalide : {value!r}. Utilisez le format JJ/MM/AAAA."
        ) from exc


def main():
    parser = argparse.ArgumentParser(
        description="Récupère les quitus et génère un fichier Excel par date."
    )
    parser.add_argument(
        "date_debut",
        type=parse_date,
        help="Première date incluse, au format JJ/MM/AAAA.",
    )
    parser.add_argument(
        "date_fin",
        type=parse_date,
        help="Dernière date incluse, au format JJ/MM/AAAA.",
    )
    args = parser.parse_args()

    if args.date_debut > args.date_fin:
        parser.error("La date de début doit être antérieure ou égale à la date de fin.")

    current_date = args.date_debut
    while current_date <= args.date_fin:
        date_str = current_date.strftime("%d/%m/%Y")
        data = fetch_quitus_data(date_str)
        filename = f"quitus_aujourdhui{current_date.strftime('%d%m%Y')}.xlsx"
        export_to_excel(data, filename)
        current_date += timedelta(days=1)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"An error occurred: {e}")
