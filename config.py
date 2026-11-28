# Salesforce field -> HubSpot property
FIELD_MAP = {
    "FirstName": "firstname",
    "LastName": "lastname",
    "Email": "email",
    "MailingCountry": "country",
}

# Countries in scope. Adding a country = adding it here.
COUNTRIES = ["France", "Germany", "Spain", "Italy"]

# Unique HubSpot property used to match records
MATCH_PROPERTY = "salesforce_contact_id"

# Business rules live in config, and the logic lives in code. That's your answer to "a new country every quarter".
