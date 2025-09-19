import gspread
import pandas as pd
import requests
import os
import json

# --- Google Authentication ---
# The 'google-github-actions/auth' step automatically handles authentication.
# gspread will find the credentials by default without needing a filename.
gc = gspread.service_account() 

# --- Get Secrets from Environment Variables ---
# These are passed from the `env` block in the YAML file.
try:
    file_name = os.environ['GDRIVE_FILE']
    mixpanel_secret = os.environ['MIXPANEL_SECRET']
    mixpanel_project = os.environ['MIXPANEL_PROJECTID']
except KeyError:
    print("Error: Ensure GCP_SA_KEY, MIXPANEL_SECRET, and GDRIVE_FILE are set in GitHub Secrets.")
    exit(1)

# --- Your Existing Logic (Example) ---
# 1. Fetch data from Mixpanel using your existing code
# For example:
# api_response = requests.get(f"https://mixpanel.com/api/...", auth=(mixpanel_secret, ''))
# mixpanel_data = api_response.json()
# new_data_df = pd.DataFrame(mixpanel_data)

# Dummy data for demonstration
# new_data_df = pd.DataFrame({
#     'user_id': [101, 102],
#     'amount': [50, 75],
#     'refunded': [False, True]
# })
events_to_export = ["New Payment Made", "Refund Granted"]

event_array_json = json.dumps(events_to_export)

url = (
    "https://data-eu.mixpanel.com/api/2.0/export?project_id=mixpanel_project&from_date=2025-09-01&to_date=2025-09-19&event="
    + event_array_json
)


headers = {
    "accept": "text/plain",
    "authorization": "Basic mixpanel_secret",
}

response = requests.get(url, headers=headers)

print(response.status_code)
if response.status_code == 200:
    # Parse the JSON response
    data_json = [json.loads(line) for line in response.text.strip().split("\n")]

    # Save data to a JSON file
    with open("int.json", "w", encoding="utf-8") as jsonfile:
        json.dump(data_json, jsonfile, ensure_ascii=False)

    print("Exported data saved as .json")
else:
    print("Error:", response.status_code)

certain_json1 = pd.read_json('int.json')
# Flatten the 'properties' column
properties_df1 = pd.json_normalize(certain_json1['properties'])

# Concatenate the flattened properties with the original DataFrame
df1 = pd.concat([certain_json1.drop(columns=['properties']), properties_df1], axis=1)
df1 = df1.drop_duplicates('$insert_id')


# 2. Open the Google Sheet and append the data
try:
    spreadsheet = gc.open(file_name)
    worksheet = spreadsheet.sheet1 # Or get worksheet by name: gc.worksheet("Sheet1")
    
    # Get existing data to find the last row (optional but good practice)
    existing_df = pd.DataFrame(worksheet.get_all_records())
    
    # Append the new data using gspread-dataframe
    from gspread_dataframe import set_with_dataframe
    
    # Append new data below existing data
    # The header=False is important so you don't add new headers every day
    set_with_dataframe(worksheet, new_data_df, row=len(existing_df) + 2, include_index=False, include_column_header=False)
    
    print(f"Successfully appended {len(new_data_df)} new rows to '{file_name}'.")

except gspread.exceptions.SpreadsheetNotFound:
    print(f"Error: Spreadsheet '{file_name}' not found. Make sure you have shared it with the service account.")
except Exception as e:
    print(f"An error occurred: {e}")