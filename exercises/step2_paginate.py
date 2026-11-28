import os 
import requests
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("HUBSPOT_TOKEN")
url = "https://api.hubapi.com/crm/v3/objects/contacts" # 

headers = { "Authorization": f"Bearer {TOKEN}",}

params = { "limit": 1, "properties": "firstname,lastname,email,country" }  # Adjust the limit as needed

all_contacts = []  #all_contacts is an empty list where every page’s results will pile up.
page = 0           #page is a counter, only so we can watch the progress.

while True:        # Repeat forever, until I say stop.
    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()  # Raise an error if the request failed
    data = response.json()       # Turns the JSON reply into a Python dictionary.
    all_contacts.extend(data["results"])  # Add this page’s results to the growing list.
    page += 1
    print(f"Page {page}: {len(data['results'])} contact(s)")
    
    after = data.get("paging", {}).get("next", {}).get("after")
    if not after:
        break  # No more pages, exit the loop   
    params["after"] = after  # Update the params for the next request
    
    
print(f"Total contacts retrieved: {len(all_contacts)}")
for contact in all_contacts:
    print(contact["id"], contact["properties"].get("email"), contact["properties"].get("firstname"), contact["properties"].get("country"))
    