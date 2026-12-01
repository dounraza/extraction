import csv
import json
import os
import requests
from dotenv import load_dotenv

load_dotenv()

# ============================================================
# CONFIGURATION
# ============================================================

PARSE_APP_ID = os.getenv("PAY_PARSE_APP_ID")
PARSE_MASTER_KEY = os.getenv("PAY_PARSE_MASTER_KEY")
PARSE_HOST = os.getenv("PAY_PARSE_HOST")
PARSE_ROUTE = os.getenv("PAY_PARSE_ROUTE")
PARSE_URL = f"{PARSE_HOST.rstrip('/')}/{PARSE_ROUTE.lstrip('/')}"
OPERATION_CODE = "FSQ0ijbut5"

# Classe Parse à récupérer
PRODUCT_CLASS = "CompanyProduct"
OUTPUT_FILE = "company_products_filtered.csv"

# ============================================================
# PARSE REQUEST
# ============================================================

HEADERS = {
    "X-Parse-Application-Id": PARSE_APP_ID,
    "X-Parse-Master-Key": PARSE_MASTER_KEY,
    "Content-Type": "application/json",
}

def parse_get(path, params=None):
    url = f"{PARSE_URL.rstrip('/')}/{path.lstrip('/')}"
    response = requests.get(url, headers=HEADERS, params=params, timeout=60)
    if not response.ok:
        print(f"Erreur Parse: {response.status_code} - {response.text}")
        response.raise_for_status()
    return response.json()

# ============================================================
# RECUPERATION
# ============================================================

def get_catalog_id_by_operation_code(op_code):
    # operation_code is a Pointer, not a string field
    where = {
        "operation_code": {
            "__type": "Pointer",
            "className": "CatalogOperation",
            "objectId": op_code
        }
    }
    params = {"where": json.dumps(where)}
    data = parse_get("classes/CompanyCatalog", params)
    results = data.get("results", [])
    
    # We might have multiple catalogs for one operation, returning all IDs
    return [r.get("objectId") for r in results]

def get_products(catalog_ids):
    products = []
    
    for catalog_id in catalog_ids:
        skip = 0
        limit = 1000
        while True:
            where = {
                "catalog": {
                    "__type": "Pointer",
                    "className": "CompanyCatalog",
                    "objectId": catalog_id
                }
            }
            params = {
                "where": json.dumps(where),
                "limit": limit,
                "skip": skip,
                "include": "catalog",
            }
            data = parse_get(f"classes/{PRODUCT_CLASS}", params)
            results = data.get("results", [])
            if not results:
                break
            products.extend(results)
            if len(results) < limit:
                break
            skip += limit
    return products

# ============================================================
# EXTRACTION & CSV
# ============================================================

def write_to_csv(products):
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["name", "catalog_objectId", "catalog_name", "price"]
        )
        writer.writeheader()

        for product in products:
            catalog = product.get("catalog")
            
            catalog_objectId = ""
            catalog_name = ""
            
            if isinstance(catalog, dict):
                catalog_objectId = catalog.get("objectId", "")
                catalog_name = catalog.get("name", "")

            writer.writerow({
                "name": product.get("name", ""),
                "catalog_objectId": catalog_objectId,
                "catalog_name": catalog_name,
                "price": product.get("price", ""),
            })

    print(f"Fichier créé : {OUTPUT_FILE}")

# ============================================================
# MAIN
# ============================================================

def main():
    if not PARSE_APP_ID or not PARSE_MASTER_KEY or not PARSE_URL:
        raise RuntimeError("Configuration Parse manquante dans .env")

    print(f"Recherche des catalogues pour operation_code : {OPERATION_CODE}")
    catalog_ids = get_catalog_id_by_operation_code(OPERATION_CODE)
    
    if not catalog_ids:
        print(f"Aucun catalogue trouvé pour l'operation_code : {OPERATION_CODE}")
        return

    print(f"Catalogues trouvés (IDs: {catalog_ids}). Récupération des produits...")
    products = get_products(catalog_ids)
    write_to_csv(products)
    print("Terminé.")

if __name__ == "__main__":
    main()
