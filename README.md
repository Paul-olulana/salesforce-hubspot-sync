# Salesforce → HubSpot incremental contact sync

A Python job that syncs Contacts from Salesforce to HubSpot. Each run pulls only the
contacts changed since the last successful run, maps the fields, and upserts them into
HubSpot without creating duplicates.

## How it works
1. Load the last successful run time from `state.json` (none on the first run → full pull)
2. Record this run's start time (UTC)
3. Authenticate to Salesforce (OAuth 2.0 client credentials, External Client App)
4. Query contacts with SOQL: countries in scope AND `LastModifiedDate` after the last run
   (follows `nextRecordsUrl` pagination)
5. Map Salesforce fields to HubSpot properties (config-driven), trimming whitespace
6. Batch upsert to HubSpot (100 per call), matched on a unique `salesforce_contact_id` property
7. Save the run start time only if every record succeeded

## Design decisions
- **Upsert on an external ID, not email.** The Salesforce ID never changes and links the two
  systems 1:1; emails can be missing, shared or changed. Upsert makes re-runs idempotent.
- **Run time saved at the start of the run, and only on full success.** Records edited during
  the run, or records that failed, are picked up again next time. No silent data loss.
- **Failed batches are retried record by record** to isolate the bad record(s). Safe because
  upsert is idempotent. Failures are logged to `errors.csv` with the API's error message.
- **Retry with exponential backoff** on 429 and 5xx (respects `Retry-After`); 4xx errors are
  not retried because they need a fix, not a wait.
- **Clean on write:** values are trimmed, and empty Salesforce fields don't overwrite HubSpot values.
- **Config-driven scope:** field mapping and countries live in `config.py`, so adding a
  country is a config change, not a code change.

## Tested scenarios
| Scenario | Result |
|---|---|
| First run | 3 read, 3 created |
| Immediate re-run | 0 read (incremental filter works) |
| Contact edited in Salesforce | 1 read, 1 updated |
| Duplicate email (allowed in SF, rejected by HubSpot) | batch failed → isolated → 1 logged to `errors.csv`, run time not saved → fixed → synced |
| New country added + backfill | [fill in after your backfill run] |

## Setup
1. `python -m venv venv` and activate it
2. `pip install -r requirements.txt`
3. Create a `.env` file:

HUBSPOT_TOKEN=...
SF_CLIENT_ID=...
SF_CLIENT_SECRET=...
SF_DOMAIN=yourorg.my.salesforce.com

4. In HubSpot, create a unique contact property `salesforce_contact_id`
   (see `exercises/step4_create_property.py`)
5. `python sync.py`

## Next steps
- HubSpot → Salesforce direction, with field ownership rules and sync-loop prevention
- One-off backfill mode for newly added countries (the incremental filter won't pick up
  older records)
- Companies/Accounts and associations
- Scheduling, alerting on failures, and secrets in a vault instead of `.env`

## Repository structure
- `sync.py`: the sync job
- `config.py`: field mapping, countries, match key
- `exercises/`: step-by-step learning scripts (HubSpot reads, pagination, search, upsert;
  Salesforce auth + SOQL)