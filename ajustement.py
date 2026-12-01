import pandas as pd
import requests
import json
import os

# Configuration from environment variables
PARSE_APP_ID = os.getenv("PAY_PARSE_APP_ID", "CPP_BUS_PROD") # Fallback to existing if not set
PARSE_MASTER_KEY = os.getenv("PAY_PARSE_MASTER_KEY", ">UZ6Fdu>Up:xwNMQ")
PARSE_HOST = os.getenv("PAY_PARSE_HOST", "https://bus.cpp-system.com/api")
PARSE_ROUTE = os.getenv("PAY_PARSE_ROUTE", "classes")
PARSE_URL = f"{PARSE_HOST.rstrip('/')}/{PARSE_ROUTE.lstrip('/')}"

HEADERS = {
    "X-Parse-Application-Id": PARSE_APP_ID,
    "X-Parse-REST-API-Key": "{h)P>3x^{QN=7Ks(",
    "Content-Type": "application/json",
}

def get_zone_from_manifold(manifest_number):
    if not manifest_number or pd.isna(manifest_number):
        return None
    
    where_query = {"manifestNumber": str(manifest_number)}
    params = {"where": json.dumps(where_query), "limit": 1}
    
    url = f"{PARSE_URL}/CompanyManifold"
    response = requests.get(url, headers=HEADERS, params=params, timeout=60)
    
    if response.ok:
        data = response.json()
        if data.get("results"):
            return data["results"][0].get("zone")
    return None

def process_quitus_file(input_file, output_file):
    df = pd.read_excel(input_file)
    
    if 'manifestNumber' not in df.columns:
        print("Error: 'manifestNumber' column not found in the Excel file.")
        return

    print("Fetching zones for each record. This might take a while...")
    df['zone'] = df['manifestNumber'].apply(get_zone_from_manifold)
    
    df.to_excel(output_file, index=False)
    print(f"File updated and saved to {output_file}")

if __name__ == "__main__":
    input_filename = "quitus_aujourdhui16.xlsx"
    output_filename = "quitus_aujourdhui16_with_zone.xlsx"
    
    if os.path.exists(input_filename):
        process_quitus_file(input_filename, output_filename)
    else:
        print(f"File {input_filename} not found.")
