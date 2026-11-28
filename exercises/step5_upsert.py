import os 
import requests 
from dotenv import load_dotenv

load_dotenv ()
TOKEN = os.getenv("HUBSPOT_TOKEN")
url = "https://api.hubapi.com/crm/v3/objects/contacts/batch/upsert" # This is the URL for the HubSpot API endpoint that upserts contact data.
headers = {"Authorization": f"Bearer {TOKEN}",}

sf_records = [
    {"Id": "003SF0000001", "Email": "lena.mueller@example.com", "FirstName": "Lena", "LastName": "Müller", "Country": "Austria"},
    {"Id": "003SF0000002", "Email": "jonas.weber@example.com", "FirstName": "Jonas", "LastName": "Weber", "Country": "Germany"},
    {"Id": "003SF0000003", "Email": "camille.durand@example.com", "FirstName": "Camille", "LastName": "Durand", "Country": "France"},
] # This is a list of dictionaries, one per record. The keys use Salesforce-style names (FirstName, Email) on purpose.

inputs = []
for rec in sf_records:
    inputs.append({
        "idProperty": "salesforce_contact_id",
        "id": rec["Id"],
        "properties": {
            "email": rec["Email"],
            "firstname": rec["FirstName"],
            "lastname": rec["LastName"],
            "country": rec["Country"],
        },
    })
body = {"inputs": inputs}

response = requests.post(url, headers=headers, json=body) # sends a POST request, which means “create data”. Writing data uses POST or PATCH
if not response.ok:
    print(response.text)
response.raise_for_status()  # Raise an error if the request failed
print("Upserted:", len(response.json()["results"]))
for result in response.json()["results"]:
    
    print(result["id"], result["properties"].get("email"), result["properties"].get("firstname"), result["properties"].get("country"))
    print(result.get("new"))
    