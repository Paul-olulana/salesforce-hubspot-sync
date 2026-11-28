import os 
import requests
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("HUBSPOT_TOKEN")
url = "https://api.hubapi.com/crm/v3/properties/contacts" # This is the URL for the HubSpot API endpoint that returns contact properties. objects = the records. properties = the fields records can have.

headers = {"Authorization": f"Bearer {TOKEN}",} 

body = { "name": "salesforce_contact_id",    #name is the internal name, used by the API: lowercase, with underscores.
        "label": "Salesforce_ID",    # label is the human-readable name, used in the HubSpot UI.
        "type": "string",            # type is how the value is stored (string, number, date, etc.)
        "fieldType": "text",         # fieldType is how the value is displayed in the UI (text, dropdown, checkbox, etc.)
        "groupName": "contactinformation", # is the folder the property appears in on the record. contactinformation is the standard o
        "hasUniqueValue": True,            # is the key line. HubSpot will refuse two contacts with the same value, so this property can be used as an upsert key. Note the Python True with a capital T. requests converts it to JSON’s true.
        }

response = requests.post(url, headers=headers, json=body) # sends a POST request, which means “create data”. Writing data uses POST or PATCH
if not response.ok:
    print(response.text)
response.raise_for_status()  # Raise an error if the request failed
print("Created:", response.json()["name"])

