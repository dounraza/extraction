import os
import requests
from dotenv import load_dotenv

load_dotenv()

APP_ID = os.getenv("PAY_PARSE_APP_ID")
MASTER_KEY = os.getenv("PAY_PARSE_MASTER_KEY")
REST_KEY = os.getenv("PAY_PARSE_API_REST_KEY")
URL = os.getenv("PAY_PARSE_URL")

print("URL:", URL)
print("APP_ID:", APP_ID)
print("MASTER KEY présente:", bool(MASTER_KEY))
print("REST KEY présente:", bool(REST_KEY))

headers = {
    "X-Parse-Application-Id": APP_ID,
    "X-Parse-Master-Key": MASTER_KEY,
}

response = requests.get(
    f"{URL}/classes/TaxibrousseVehicle",
    headers=headers,
    params={"limit": 1},
    timeout=30,
)

print("\nSTATUS:", response.status_code)
print("BODY:", response.text)
