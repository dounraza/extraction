import csv
import json
import requests
import pandas as pd
from datetime import datetime, timezone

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

def fetch_quitus_data():
    today_str ="22/09/2026";
    #datetime.now(timezone.utc).strftime("%d/%m/%Y")
    
    where_query = {
        "departureDate": {
            "$gte": f"{today_str} 01:00:00",
            "$lte": f"{today_str} 23:00:00"
        }
    }
    
    params = {
        "where": json.dumps(where_query),
        "limit": 1000
    }
    
    print(f"Fetching data from Parse for today ({today_str}) between 03:00:00 and 20:00:00...")
    data = parse_get("classes/CppQuitus", params)
    
    results = data.get("results", [])
    print(f"Found {len(results)} records.")
    return results

def export_to_excel(data, filename="quitus_aujourdhui22.xlsx"):
    if not data:
        print("No data found for today.")
        return
    
    df = pd.DataFrame(data)
    # Sorting data by koperativa and destination
    if 'koperativa' in df.columns and 'destination' in df.columns:
        df = df.sort_values(by=['koperativa', 'destination'])
        
    df.to_excel(filename, index=False)
    print(f"Data successfully exported to {filename}")

if __name__ == "__main__":
    try:
        data = fetch_quitus_data()
        export_to_excel(data)
    except Exception as e:
        print(f"An error occurred: {e}")
