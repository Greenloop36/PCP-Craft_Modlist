from tkinter import filedialog, messagebox
import zipfile as zip
import os
import json, tomllib
import tempfile
import hashlib

SAVE_TO: str = "./candidate.json"
READ_FROM: str = "./mods"

def add_defaults(d: dict) -> dict:
    return d | {
        'source': '',
        'mod_id': '',
        'status': '',
        'remarks': []
    }

def parse_manifest(m: str) -> dict:
    lines = m.splitlines()
    result = {}

    for i in lines:
        split = i.split(": ", 1)

        if len(split) == 1: continue

        result[split[0]] = split[1]

    return result

def parse_neoforge(base_path: str, hash: str, hash512: str) -> dict:
    with open(os.path.join(base_path, 'neoforge.mods.toml'), "r") as file:
        toml = tomllib.loads(file.read())
        mod_information: dict = toml['mods'][0]

        if mod_information['version'] == '${file.jarVersion}':
            with open(os.path.join(base_path, 'MANIFEST.MF')) as manifest_file:
                manifest = parse_manifest(manifest_file.read())

                mod_information['version'] = manifest['Implementation-Version']

        return add_defaults({
            'name': mod_information['displayName'],
            'version': mod_information['version'],
            'hash': hash,
            'hash512': hash512,
            'internal_mod_id': mod_information['modId']
        })

# Actually only just for Connector, so rename this later
# Fabric uses basically the same mods.toml as the above function
def parse_fabric(path: str, hash: str, hash512: str) -> dict:
    with open(path, "r") as file:
        manifest = parse_manifest(file.read())

        return add_defaults({
            'name': manifest['Implementation-Title'],
            'version': manifest['Implementation-Version'],
            'hash': hash,
            'hash512': hash512,
            'internal_mod_id': manifest['Implementation-Title']
        })

def analyse(dir: str):
    mod_list: list = []
    for mod_path in os.listdir(dir):
        absolute_path: str = os.path.join(dir, mod_path)
        
        if os.path.isfile(absolute_path) and absolute_path.endswith(".jar"):
            with open(absolute_path, "rb") as file:
                mod_hash: bytes = hashlib.file_digest(file, "sha1").hexdigest()
                mod_hash512: bytes = hashlib.file_digest(file, "sha512").hexdigest()

            try:
                with tempfile.TemporaryDirectory() as tempdir:
                    print(f'Extract {mod_path} to {tempdir}...')
                    with zip.ZipFile(absolute_path, "r") as mod:
                        mod.extractall(tempdir)
                
                    print(f'    Analyse...')
                    neoforge_base_path: str = os.path.join(tempdir, "META-INF")
                    neoforge_path: str = os.path.join(tempdir, "META-INF", "neoforge.mods.toml")
                    fabric_path: str = os.path.join(tempdir, "META-INF", "MANIFEST.MF")

                    if os.path.exists(neoforge_path):
                        # continue
                        mod_list.append(parse_neoforge(neoforge_base_path, mod_hash, mod_hash512))
                    elif os.path.exists(fabric_path):
                        mod_list.append(parse_fabric(fabric_path, mod_hash, mod_hash512))
                    else:
                        print(f'    [!] No parser for this mod!')

                    
            except Exception as e:
                exception_name = type(e).__name__
                raise Exception(f'Encountered {exception_name} whilst reading file {mod_path}: {e}')

    return mod_list

def main():
    # dir_to_analyse = filedialog.askdirectory(title="Select directory to analyse")
    dir_to_analyse = READ_FROM
    if not os.path.exists(dir_to_analyse): return messagebox.showerror("Error", "Invalid directory.")

    try:
        mod_list: list = analyse(dir_to_analyse)
        # print(json.dumps(mod_list))
    except Exception as e:
        raise e
        # return messagebox.showerror("Error", f'Error whilst analysing path:\n"{dir_to_analyse}"\n\n{e}')

    # save_to: str = filedialog.asksaveasfilename()
    save_to = SAVE_TO

    with open(save_to, "w") as file:
        file.write(json.dumps({
            'mod_list': mod_list
        }, indent=4))

    messagebox.showinfo("Information", "Mod dump successful")
    
            
if __name__ == "__main__":
    main()