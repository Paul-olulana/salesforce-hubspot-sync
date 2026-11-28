import os 
import requests
from dotenv import load_dotenv

load_dotenv()
CLIENT_ID = os.getenv("SF_CLIENT_ID")
CLIENT_SECRET = os.getenv("SF_CLIENT_SECRET")
DOMAIN = os.getenv("SF_DOMAIN")

print("ID loaded:", CLIENT_ID is not None, "| starts:", repr(CLIENT_ID[:4]) if CLIENT_ID else None)
print("Secret loaded:", CLIENT_SECRET is not None)


token_url = f"https://{DOMAIN}/services/oauth2/token" # Salesforce token endpoint URL on your organization's domain.
                                                      # You don't call the API yet. You're asking for permission. 

data = {
    "grant_type": "client_credentials",  # says which OAuth flow you’re using, here the one you enabled.
    "client_id": CLIENT_ID,                # This is the public key that identifies your app to Salesforce. It's safe to share.
    "client_secret": CLIENT_SECRET,        # This is the private key that proves your app is who it says it is. Keep it secret.
}

response = requests.post(token_url, data=data) 
# Note: data=, not json=. OAuth token endpoints expect form-encoded data (like an HTML form), not JSON. Using json= here gives an error. 
# #That’s a nice detail to know.

print(response.status_code) # status_code is Salesforce’s verdict: 200 means OK, 401 means a bad token, 403 means a missing scope, 429 means too many requests.
if not response.ok:
    print(response.text)
response.raise_for_status()  # Raise an error if the request failed
token_info = response.json()
access_token = token_info["access_token"] # is the temporary pass. Never print it, for the same reason you don't paste keys.
instance_url = token_info["instance_url"] # is the base address for all your API calls. Salesforce tells you where your org lives instead of you hard-coding it.
print("Token received. Instance:", instance_url)

headers = {"Authorization": f"Bearer {access_token}"}
soql = "SELECT Id, FirstName, LastName, Email, MailingCountry FROM Contact LIMIT 5"
# Every field is named, because there's no SELECT *.
# MailingCountry is a standard Contact address field.

query_url = f"{instance_url}/services/data/v62.0/query"
response = requests.get(query_url, headers=headers, params={"q": soql})

if not response.ok:
    print(response.text)
response.raise_for_status()
result = response.json()
print("Total:", result["totalSize"], "| Done:", result["done"]) # totalSize is how many records match
#done is Salesforce's pagination flag. True means everything is in this response. False means there's a nextRecordsUrl to follow, the same idea as HubSpot's after.

for rec in result["records"]:
    print(rec["Id"], rec.get("Email"), rec.get("MailingCountry"))
    