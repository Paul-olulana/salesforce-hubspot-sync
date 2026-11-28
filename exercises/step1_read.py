import os           #lets Python read environment variables (settings stored outside the code).
import requests     #is the library that talks to the API.
from dotenv import load_dotenv   #lets Python read the .env file, where we store our secret token.

load_dotenv()        #load_dotenv() reads .env and puts HUBSPOT_TOKEN into the environment.
TOKEN = os.getenv("HUBSPOT_TOKEN") # fetches is and stores it in token, so we can use it in the code below.

url = "https://api.hubapi.com/crm/v3/objects/contacts" # This is the URL for the HubSpot API endpoint that returns contact data.

headers = {"Authorization": f"Bearer {TOKEN}",} # Password for the API, in the form of a header. The f-string inserts the token into the header.

params = { "limit": 10, "properties": "firstname,lastname,email" }  # Properties lists which fields to return. Without it, HubSpot sends only a few default fields.

response = requests.get(url,headers=headers, params=params) # sends a GET request, which means “read data”. Writing data uses POST or PATCH

print(response.status_code) # status_code is HubSpot’s verdict: 200 means OK, 401 means a bad token, 403 means a missing scope, 429 means too many requests.
data = response.json()


for contacts in data["results"]:
    print (contacts["id"], contacts["properties"].get("email"))
    
print(data.get("paging"))


for contact in data["results"]:
    print(contact["id"], contact["properties"].get("email"))

print(data.get("paging", {}).get("next"))