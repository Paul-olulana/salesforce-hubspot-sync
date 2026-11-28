import os 
import requests
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("HUBSPOT_TOKEN")  

url = "https://api.hubapi.com/crm/v3/objects/contacts/search" # This goes to the search endpoint, which lets us filter contacts by country.

headers = { "Authorization": f"Bearer {TOKEN}",}

body = {                                                      # 
    "filterGroups": [
        {
            "filters": [
                {
                    "propertyName": "country",
                    "operator": "EQ",
                    "value": "Germany"
                },
                {
                    "propertyName": "lastmodifieddate",
                    "operator": "GTE",
                    "value": "2026-11-17T00:00:00Z"
                }
                ]  
        }  
        
    ],
    "properties": ["firstname", "lastname", "email", "country"],
    "limit": 100,
    
} 

all_contacts = []
page = 0

while True:
    response = requests.post(url, headers=headers, json=body)
    if not response.ok:
        print(response.text)
    response.raise_for_status()
    data = response.json()
    all_contacts.extend(data["results"])
    page += 1
    print(f"Page {page}: {len(data['results'])} contact(s)")

    after = data.get("paging", {}).get("next", {}).get("after")
    if not after:
        break
    body["after"] = after
    
print(f"Total contacts retrieved: {len(all_contacts)}")
for contact in all_contacts:
    print(contact["id"], contact["properties"].get("country"))
    

