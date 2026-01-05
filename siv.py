import requests

url = "https://api.apiplaqueimmatriculation.com/plaque"

params = {
    "immatriculation": "GQ-419-JW",
    "token": "TokenDemo2025A",
    "pays": "FR"
}

headers = {
    "Accept": "application/json"
}

response = requests.get(url, params=params, headers=headers)

print("Status:", response.status_code)
print("Response:", response.text)
