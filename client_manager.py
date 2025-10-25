#!/usr/bin/env python3
"""Cliente manager: crea/lee/actualiza/elimina archivos de clientes usando una tabla hash (dict).
Cada cliente tiene un archivo JSON en la carpeta 'clients/'. El mapeo nombre->archivo se guarda en index.json.
También se simula la interacción de dos usuarios del equipo y se registra la actividad en activity.log.
"""

import os, json, hashlib, sys
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).parent
CLIENTS_DIR = BASE / "clients"
INDEX_FILE = BASE / "index.json"
ACTIVITY_LOG = BASE / "activity.log"

TEAM = ["alice.dev", "bob.dev"]  # usuarios del equipo (ficticios)

CLIENTS_DIR.mkdir(exist_ok=True)

def save_index(index):
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)

def load_index():
    if not INDEX_FILE.exists():
        return {}
    with open(INDEX_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def normalize_name(name):
    return name.strip().lower()

def filename_for(name):
    # deterministically create a filename based on hash of name
    h = hashlib.sha1(name.encode("utf-8")).hexdigest()[:10]
    safe = "".join(c for c in name if c.isalnum() or c in (' ','.','_')).strip().replace(' ','_')
    return f"{safe}_{h}.json"

def log_activity(user, action, client_name):
    ts = datetime.now().isoformat(timespec='seconds')
    line = f"{ts} | {user} | {action} | {client_name}\n"
    with open(ACTIVITY_LOG, "a", encoding="utf-8") as f:
        f.write(line)

def create_client(user, name, info, service_desc):
    index = load_index()
    n = normalize_name(name)
    if n in index:
        raise ValueError("Cliente ya existe. Use actualizar en su lugar.")
    fname = filename_for(n)
    data = {
        "name": name,
        "created_by": user,
        "created_at": datetime.now().isoformat(),
        "info": info,
        "services": [ { "desc": service_desc, "requested_at": datetime.now().isoformat(), "requested_by": user } ]
    }
    with open(CLIENTS_DIR / fname, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    index[n] = str((CLIENTS_DIR / fname).name)
    save_index(index)
    log_activity(user, "CREATE_CLIENT", name)
    return fname

def update_client(user, name, service_desc, add_info=None):
    index = load_index()
    n = normalize_name(name)
    if n not in index:
        raise ValueError("Cliente no existe.")
    fname = CLIENTS_DIR / index[n]
    with open(fname, "r", encoding="utf-8") as f:
        data = json.load(f)
    if add_info:
        data["info"].update(add_info)
    data.setdefault("services", []).append({
        "desc": service_desc,
        "requested_at": datetime.now().isoformat(),
        "requested_by": user
    })
    with open(fname, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    log_activity(user, "UPDATE_CLIENT", name)

def read_client(name):
    index = load_index()
    n = normalize_name(name)
    if n not in index:
        raise ValueError("Cliente no existe.")
    fname = CLIENTS_DIR / index[n]
    with open(fname, "r", encoding="utf-8") as f:
        return json.load(f)

def delete_client(user, name):
    index = load_index()
    n = normalize_name(name)
    if n not in index:
        raise ValueError("Cliente no existe.")
    fname = CLIENTS_DIR / index[n]
    os.remove(fname)
    del index[n]
    save_index(index)
    log_activity(user, "DELETE_CLIENT", name)

def list_clients():
    index = load_index()
    # return list of stored display names by reading each file
    out = []
    for key, fname in index.items():
        try:
            with open(CLIENTS_DIR / fname, "r", encoding="utf-8") as f:
                data = json.load(f)
                out.append(data["name"])
        except Exception:
            out.append(key)
    return out

def simulate_interaction():
    print("Simulación de interacción del equipo (2 usuarios):")
    print("Miembros:", ", ".join(TEAM))
    try:
        # Crear cliente nuevo por alice
        c1 = create_client(TEAM[0], "Comercial Norte S.A.", {"rfc":"CNS123456"}, "Servicio inicial de onboarding")
        print("Creado:", c1)
        # Actualizar por bob
        update_client(TEAM[1], "Comercial Norte S.A.", "Solicitud de mantenimiento mensual", {"telefono":"555-1234"})
        print("Actualizado cliente recurrente")
        # Leer
        data = read_client("Comercial Norte S.A.")
        print("Lectura:", data["name"], "con", len(data.get("services",[])), "servicios.")
        # Borrar cliente para demo
        delete_client(TEAM[0], "Comercial Norte S.A.")
        print("Cliente eliminado (demo)")
    except Exception as e:
        print("Error en simulación:", e)

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Gestor de archivos de clientes")
    parser.add_argument("--simulate", action="store_true", help="Ejecuta una simulación con dos usuarios")
    args = parser.parse_args()
    if args.simulate:
        simulate_interaction()
    else:
        # interactive menu
        while True:
            print("\n--- Gestor de Clientes ---")
            print("1) Crear cliente nuevo")
            print("2) Actualizar cliente recurrente (agregar servicio)")
            print("3) Consultar cliente")
            print("4) Borrar cliente")
            print("5) Listar clientes")
            print("6) Salir")
            choice = input("Opción: ").strip()
            if choice == '1':
                user = input("Usuario (alice.dev/bob.dev): ").strip() or TEAM[0]
                name = input("Nombre cliente: ").strip()
                info_raw = input("Datos extra (JSON) o dejar vacío: ").strip()
                info = json.loads(info_raw) if info_raw else {}
                service = input("Descripción del servicio solicitado: ").strip()
                try:
                    fname = create_client(user, name, info, service)
                    print("Cliente creado ->", fname)
                except Exception as e:
                    print("Error:", e)
            elif choice == '2':
                user = input("Usuario (alice.dev/bob.dev): ").strip() or TEAM[1]
                name = input("Nombre cliente: ").strip()
                service = input("Descripción del nuevo servicio: ").strip()
                add_info_raw = input("Datos a agregar al perfil (JSON) o vacío: ").strip()
                add_info = json.loads(add_info_raw) if add_info_raw else None
                try:
                    update_client(user, name, service, add_info)
                    print("Cliente actualizado.")
                except Exception as e:
                    print("Error:", e)
            elif choice == '3':
                name = input("Nombre cliente: ").strip()
                try:
                    data = read_client(name)
                    print(json.dumps(data, indent=2, ensure_ascii=False))
                except Exception as e:
                    print("Error:", e)
            elif choice == '4':
                user = input("Usuario que borra: ").strip() or TEAM[0]
                name = input("Nombre cliente a borrar: ").strip()
                try:
                    delete_client(user, name)
                    print("Cliente borrado.")
                except Exception as e:
                    print("Error:", e)
            elif choice == '5':
                print("Clientes:", list_clients())
            elif choice == '6':
                print("Saliendo...")
                break
            else:
                print("Opción inválida.")

if __name__ == '__main__':
    main()
