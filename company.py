import os
import pandas as pd
import requests
from dotenv import load_dotenv


# ============================================================
# CONFIGURATION
# ============================================================

load_dotenv()

PARSE_APP_ID = os.getenv("PAY_PARSE_APP_ID")
PARSE_MASTER_KEY = os.getenv("PAY_PARSE_MASTER_KEY")
PARSE_HOST = os.getenv("PAY_PARSE_HOST")
PARSE_ROUTE = os.getenv("PAY_PARSE_ROUTE")
PARSE_URL = f"{PARSE_HOST.rstrip('/')}/{PARSE_ROUTE.lstrip('/')}"

OPERATION_CODE = "FSQ0ijbut5"

OUTPUT_FILE = "company_catalogs.xlsx"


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
        print("========================================")
        print("ERREUR PARSE")
        print("========================================")
        print("STATUS :", response.status_code)
        print("BODY   :", response.text)
        print("URL    :", response.url)
        print()

        response.raise_for_status()

    return response.json()


# ============================================================
# RECUPERER TOUS LES COMPANY CATALOG
# ============================================================

def get_company_catalogs():
    # Filter CompanyCatalog by Pointer with OPERATION_CODE as the objectId
    catalogs = []
    skip = 0
    limit = 1000

    while True:
        # Structure for Pointer query
        where = {
            "operation_code": {
                "__type": "Pointer",
                "className": "CatalogOperation",
                "objectId": OPERATION_CODE
            }
        }
        
        import json
        params = {
            "where": json.dumps(where),
            "limit": limit,
            "skip": skip,
        }
        
        data = parse_get("classes/CompanyCatalog", params=params)
        results = data.get("results", [])

        if not results:
            break
        
        catalogs.extend(results)
        if len(results) < limit:
            break
        skip += limit

    return catalogs


# ============================================================
# EXPORT EXCEL
# ============================================================

def write_excel(catalogs):

    rows = []

    for catalog in catalogs:

        rows.append({
            "objectId": catalog.get(
                "objectId",
                "",
            ),

            "name": catalog.get(
                "name",
                "",
            ),

            "operation_code": catalog.get(
                "operation_code",
                "",
            ),

            "createdAt": catalog.get(
                "createdAt",
                "",
            ),

            "updatedAt": catalog.get(
                "updatedAt",
                "",
            ),
        })

    df = pd.DataFrame(rows)

    df.to_excel(
        OUTPUT_FILE,
        index=False,
        sheet_name="CompanyCatalog",
    )

    print()
    print("========================================")
    print("EXPORT TERMINE")
    print("========================================")
    print(
        f"Fichier : {OUTPUT_FILE}"
    )
    print(
        f"Nombre de CompanyCatalog : {len(df)}"
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print("========================================")
    print(" COMPANY CATALOG EXPORT")
    print("========================================")
    print()
    print(
        f"operation_code = {OPERATION_CODE}"
    )
    print()

    if not PARSE_APP_ID:
        raise RuntimeError(
            "PAY_PARSE_APP_ID manquant"
        )

    if not PARSE_MASTER_KEY:
        raise RuntimeError(
            "PAY_PARSE_MASTER_KEY manquant"
        )

    if not PARSE_URL:
        raise RuntimeError(
            "PAY_PARSE_URL manquant"
        )

    catalogs = get_company_catalogs()

    write_excel(catalogs)


if __name__ == "__main__":
    main()
