import os
import csv
import json # json reads and writes the state file.
import requests
import time # time.sleep() is used to pause between retries.
from datetime import datetime, timezone # datetime is used to timestamp the state file. Both APIs work in UTC, so never use local time here.
from config import FIELD_MAP, COUNTRIES, MATCH_PROPERTY
from dotenv import load_dotenv

load_dotenv()
STATE_FILE = "state.json"   
ERROR_FILE = "errors.csv"
API_VERSION = "v62.0"
BATCH_SIZE = 100
HUBSPOT_UPSERT_URL = "https://api.hubapi.com/crm/v3/objects/contacts/batch/upsert"

def check_settings():
    required = ["HUBSPOT_TOKEN", "SF_CLIENT_ID", "SF_CLIENT_SECRET", "SF_DOMAIN"]
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise SystemExit(f"Missing settings in .env: {', '.join(missing)}")
    

def load_last_run():                   # def defines a function: a named, reusable block. Nothing runs until you call it.
    if not os.path.exists(STATE_FILE): # on the very first run the file doesn't exist, so we return None, meaning "no previous run
        return None
    with open(STATE_FILE) as f:        # opens the file and closes it automatically afterwards.
        return json.load(f).get("last_run") # turns the file's JSON into a dictionary. .get("last_run") is your safe key lookup.
    
def save_last_run(timestamp):
    with open(STATE_FILE, "w") as f:   # "w" means write mode, which replaces the file's contents.
        json.dump({"last_run": timestamp}, f) # json.dump writes the dictionary as JSON. timestamp is a parameter, the value you hand the function when you call it.
        

def request_with_retry(method, url, max_attempts=5, **kwargs):         # **kwargs passes through any extra arguments (headers, json=, data=, params=), so one function serves every call.
    for attempt in range(1, max_attempts + 1):
        response = requests.request(method, url, timeout=30, **kwargs) # timeout=30: never wait forever on a hung connection.
        if response.status_code == 429 or response.status_code >= 500: #429 (rate limit) and 5xx (server errors) are temporary, so it's worth waiting and retrying.
                                                                       #400 is your mistake, and retrying won't fix it, so it's returned straight away.
            retry_after = response.headers.get("Retry-After")
            wait = int(retry_after) if retry_after and retry_after.isdigit() else 2 ** attempt #2 ** attempt waits 2, 4, 8, 16 seconds. 
                                                                                               # That's exponential backoff: each retry waits longer, giving the API time to recover. If the API sends a Retry-After header, we respect it.
            print(f"  {response.status_code} received, retrying in {wait}s ({attempt}/{max_attempts})")
            time.sleep(wait)
            continue
        return response
    return response



#Salesforce (token + incremental query with pagination)
    
def get_salesforce_token():                                         # The function returns two values (token and instance URL). 
    url = f"https://{os.getenv('SF_DOMAIN')}/services/oauth2/token"
    data = {
        "grant_type": "client_credentials",
        "client_id": os.getenv("SF_CLIENT_ID"),
        "client_secret": os.getenv("SF_CLIENT_SECRET"),
    }
    response = request_with_retry("POST", url, data=data)
    if not response.ok:
        print(response.text)
    response.raise_for_status()
    info = response.json()
    return info["access_token"], info["instance_url"]


def fetch_changed_contacts(token, instance_url, last_run):
    fields = ", ".join(["Id", "LastModifiedDate"] + list(FIELD_MAP.keys()))
    countries = ", ".join(f"'{c}'" for c in COUNTRIES)
    soql = f"SELECT {fields} FROM Contact WHERE MailingCountry IN ({countries})"
    if last_run:
        soql += f" AND LastModifiedDate > {last_run}"
    print("SOQL:", soql)

    headers = {"Authorization": f"Bearer {token}"}
    url = f"{instance_url}/services/data/{API_VERSION}/query"
    params = {"q": soql}
    records = []
    while url:
        response = request_with_retry("GET", url, headers=headers, params=params)
        if not response.ok:
            print(response.text)
        response.raise_for_status()
        data = response.json()
        records.extend(data["records"])
        next_path = data.get("nextRecordsUrl")
        url = f"{instance_url}{next_path}" if next_path else None
        params = None
    return records

# mapping with cleaning

def to_hubspot_input(record):
    properties = {}
    for sf_field, hs_property in FIELD_MAP.items():
        value = record.get(sf_field)
        if isinstance(value, str):
            value = value.strip()                  # .strip() removes leading and trailing spaces. Your "Germany " bug, fixed at the source.
        if value:                                 # if value: skips empty fields. Design decision: a blank in Salesforce doesn't wipe a value in HubSpot.
            properties[hs_property] = value
    return {"idProperty": MATCH_PROPERTY, "id": record["Id"], "properties": properties}

# HubSpot upsert and error logging
def upsert(inputs):
    headers = {"Authorization": f"Bearer {os.getenv('HUBSPOT_TOKEN')}"}
    return request_with_retry("POST", HUBSPOT_UPSERT_URL, headers=headers, json={"inputs": inputs})


def log_errors(errors):
    if not errors:
        return
    new_file = not os.path.exists(ERROR_FILE)
    with open(ERROR_FILE, "a", newline="", encoding="utf-8") as f:  # "a" = append, so errors from every run accumulate. The header is written only when the file is new.
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["run_started", "salesforce_id", "email", "status", "message"])
        writer.writerows(errors)
        
# main, which runs the whole thing

def main():
    check_settings()
    run_started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    last_run = load_last_run()
    print("Last run:", last_run, "| This run started:", run_started)

    token, instance_url = get_salesforce_token()
    records = fetch_changed_contacts(token, instance_url, last_run)
    print(f"Read {len(records)} changed contact(s) from Salesforce")

    inputs = [to_hubspot_input(r) for r in records]
    created, updated, errors = 0, 0, []

    for i in range(0, len(inputs), BATCH_SIZE):
        batch = inputs[i:i + BATCH_SIZE]
        response = upsert(batch)

        if response.status_code == 200:
            results = response.json()["results"]
            created += sum(1 for r in results if r.get("new"))
            updated += sum(1 for r in results if not r.get("new"))
        else:
            print(f"Batch returned {response.status_code}, retrying records one by one")
            for item in batch:
                single = upsert([item])
                if single.status_code == 200:
                    if single.json()["results"][0].get("new"):
                        created += 1
                    else:
                        updated += 1
                else:
                    errors.append([run_started, item["id"], item["properties"].get("email"),
                                   single.status_code, single.text[:300]])

    log_errors(errors)
    print(f"Summary: read={len(records)} created={created} updated={updated} failed={len(errors)}")

    if errors:
        print(f"Last run time NOT saved: {len(errors)} failure(s), see {ERROR_FILE}. They'll be retried next run.")
    else:
        save_last_run(run_started)
        print("Last run time saved:", run_started)


if __name__ == "__main__":
    main()
    
#Batches of 100: range(0, len(inputs), 100) steps 0, 100, 200…, and inputs[i:i + 100] slices out each batch.
#If a batch fails, records are retried one by one to isolate the bad record(s). This is safe because upsert is idempotent: re-sending records that already succeeded changes nothing. That's your idempotency lesson doing real work.
#The run time is saved only with zero failures, so failed records are picked up again next run.
# if __name__ == "__main__": runs main() only when you run this file directly, not when it's imported.