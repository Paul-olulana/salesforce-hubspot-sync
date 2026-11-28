import os 
import requests
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("HUBSPOT_TOKEN")
url = "https://api.hubapi.com/crm/v3/properties/contacts/salesforce_contact_id" # This is the URL for the HubSpot API endpoint that returns contact properties. objects = the records. properties = the fields records can have.

headers = {"Authorization": f"Bearer {TOKEN}",} 

response = requests.get(url, headers=headers)
print (response.status_code) # status_code is HubSpot’s verdict: 200 means OK, 401 means a bad token, 403 means a missing scope, 429 means too many requests.
print(response.text)
print(response.json().get("hasUniqueValue"))
