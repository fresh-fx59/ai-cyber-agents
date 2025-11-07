import requests

from src.commons.util import config_loader


def get_auth_token():
    url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"

    payload={
      'scope': 'GIGACHAT_API_PERS'
    }
    headers = {
      'Content-Type': 'application/x-www-form-urlencoded',
      'Accept': 'application/json',
      'RqUID': 'bc0b6a3d-e914-4fe0-a49f-6abaf0ab10bb',
      'Authorization': f'Basic {config_loader.load_config()["llm"]["api-key"]['GIGACHAT']}'
    }

    response = requests.request("POST", url, headers=headers, data=payload)
    token = response.json()["access_token"]
    return token