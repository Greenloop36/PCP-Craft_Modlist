import json
import requests
import os
import time, datetime

from typing import LiteralString

# Constants
REQUESTS_PER_MINUTE: int = 275 # 300: 5 requests/second
FILE_NAME: str = "./candidate.json"
SAVE_LOCATION: str = "./export/"

# Variables
last_request: float = 0

class ModNotFoundError(Exception):
    def __init__(self, *args):
        super().__init__(*args)

# Main
def request_ratelimit() -> None:
    sleep_time: float = 1 / REQUESTS_PER_MINUTE

    return time.sleep(sleep_time)

def request(url: str, params: list | dict, url_prefix: str = "https://api.modrinth.com/v2/", method: str = "GET") -> requests.Response:
    default_headers = {
        "User-Agent": "Greenloop36/PCP-Craft_Modlist (ewanakira@gmail.com)"
    }

    request_ratelimit()

    print(f'Sending {method} to {url_prefix + url}')
    r: requests.Response = requests.request(
        method=method,
        url=url_prefix + url,
        params=params,
        headers=default_headers
    )

    if r.status_code != 200:
        try:
            response_json: dict = r.json()
            if 'error' in response_json and 'description' in response_json:
                raise Exception(f"Encountered {response_json['error']} error whilst accessing {url_prefix + url}: {response_json['description']}")
        except Exception: pass

    print(f'    HTTP {r.status_code} {r.reason}')

    return r

# def check_mod_

def get_modrinth(mod: dict) -> dict:
    # First, try to get the mod ID from the hashes

    hash_request = request(
        f"version_file/{mod['hash']}",
        { 'algorithm': 'sha1' }
    )
    if hash_request.status_code != 404:
        hash_request.raise_for_status()

        version_json: dict = hash_request.json()
        return {
            'mod_id': version_json['project_id'],
            'version_id': version_json['id'],
            'source': 'modrinth'
        }
        

    hash_request = request(
        f"version_file/{mod['hash512']}",
        { 'algorithm': 'sha512' }
        )
    if hash_request.status_code != 404:
        hash_request.raise_for_status()

        version_json: dict = hash_request.json()
        return {
            'mod_id': version_json['project_id'],
            'version_id': version_json['id'],
            'source': 'modrinth'
        }

    # Fallback to searching for the mod
    search_request = request(
        "search",
        {
            'query': mod['name'],
            'limit': 1
        }
    )

    search_hits: list = search_request.json()['hits']
    if len(search_hits) == 0:
        raise ModNotFoundError(f"Couldn't find mod \"{mod['name']}\"")
    else:
        mod_id: str = search_hits[0]['project_id']
        # Get version file from project ID
        list_version_request = request(
            f"project/{mod_id}/version",
            {
                "game_versions": "[1.21.1]",
                "include_changelog": "false"
            }
        )

        if list_version_request.status_code == 404:
            raise ModNotFoundError(f"No applicable versions for mod \"{mod['name']}\"")
        elif list_version_request.status_code != 200:
            list_version_request.raise_for_status()

        version_number: str = None

        for version in list_version_request.json():
            if version['version_number'] == mod['version']:
                version_number = version['version_number']
                break
            # elif version['files']['hashes']['sha1'] == mod['hash']:
            #     version_number = version['version_number']
            #     break
            elif ('platform' in mod) and version['version_number'] == f"{mod['platform']}-{mod['version']}":
                version_number = version['version_number']
                break
            else:
                # Compare all version hashes
                for v_file in version['files']:
                    if v_file['hashes']['sha1'] == mod['hash'] or v_file['hashes']['sha512'] == mod['hash512']:
                        version_number = version['version_number']
                        break

                if version_number: break


        if version_number:
            return {
                'mod_id': mod_id,
                'version_id': version_number,
                'source': 'modrinth'
            }

        raise FileNotFoundError(f"Version {mod['version']} not found for mod {mod['name']}")
        

def main():
    mod_list: dict = None

    with open(os.path.abspath(FILE_NAME), "r") as file:
        mod_list = json.load(file)

    failed_mods: list[dict] = []

    for i, mod in enumerate(mod_list['mod_list']):
        print(f"\nFinding mod {mod['name']}...")
        try:
            result: dict = get_modrinth(mod)
        except ModNotFoundError as e:
            print(f'[!] Failed to get data: {e}')
            failed_mods.append(mod)
            continue
        except FileNotFoundError as e:
            print(f'[!] Failed to get data: {e}')
            failed_mods.append(mod)
            continue

        if 'status' in mod and mod['status'] == '':
            result['status'] = 'active'

        for index, value in result.items():
            mod_list['mod_list'][i][index] = value
        # mod_list[i] = mod | result
        # mod['mod_id'] = id
        # mod['source'] = 'modrinth'

    print("\n\n/ Data retrieval finished!")

    if len(failed_mods) > 0:
        print(f"Failed to get information for {len(failed_mods)} mod(s):")
        for mod in failed_mods:
            print(f'    | {mod["name"]} ({mod["version"]})')

    # print(json.dumps(mod_list, indent=4))
    save_as: str = SAVE_LOCATION + (datetime.datetime.now().strftime("%Y-%m-%d %H-%M-%S")) + ".json"

    with open(os.path.abspath(save_as), "w") as file:
        json.dump(mod_list, file, indent=4)
        print(f"Saved to {save_as}")
        

if __name__ == "__main__":
    main()