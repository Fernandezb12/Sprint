from typing import Dict, Optional
import getpass
from config import MAX_INTENTOS
from utils import hash_pw, now_ts, dt_to_str, today_str, str_to_dt
from services import add_punch, print_historial
from repository import save_db
from services import get_day_punches, compute_hours_and_tardy, reporte_global, export_csv
from datetime import datetime, date, timedelta
def input_int(prompt: str, min_v: int, max_v: int) -> int:
    while True:
        s = input(prompt).strip()
        if not s.isdigit():
            print("Entrada inválida. Use número.")
            continue
        v = int(s)
        if v < min_v or v > max_v:
            print(f"Opción fuera de rango [{min_v}-{max_v}].")
            continue
        return v

def pause():
    input("Enter para continuar...")

def pick_user(db: Dict, only_active: bool = True) -> Optional[str]:
    users = [u for u in db["users"].values() if (u["active"] or not only_active)]
    users.sort(key=lambda x: x["username"].lower())
    if not users:
        print("No hay usuarios.")
        return None
    for i, u in enumerate(users, 1):
        print(f"{i}. {u['username']}  ({u['role']})  {'activo' if u['active'] else 'inactivo'}")
    idx = input_int("Seleccione: ", 1, len(users))
    return users[idx - 1]["username"]

def crear_usuario(db: Dict):
    print("=== Alta de usuario ===")
    while True:
        uname = input("Username: ").strip()
        if not uname:
            print("Requerido.")
            continue
        if uname.lower() in (u.lower() for u in db["users"].keys()):
            print("Ya existe. Intente otro.")
            continue
        break
    while True:
        pw = getpass.getpass("Contraseña (>=6): ")
        if len(pw) < 6:
            print("Muy corta.")
            continue
        pw2 = getpass.getpass("Repita: ")
        if pw != pw2:
            print("No coincide.")
            continue
        break
    role = "empleado"
    role_in = input("Rol [empleado/admin] (enter=empleado): ").strip().lower()
    if role_in in {"empleado", "admin"}:
        role = role_in
    db["users"][uname] = {
        "username": uname,
        "password_hash": hash_pw(pw),
        "role": role,
        "active": True,
    }
    save_db(db)
    print("Creado.")

def editar_usuario(db: Dict):
    print("=== Editar usuario ===")
    uname = pick_user(db, only_active=False)
    if not uname:
        return
    u = db["users"][uname]
    print("1. Cambiar contraseña")
    print("2. Cambiar rol")
    print("3. Activar/Desactivar")
    print("4. Eliminar")
    print("5. Cancelar")
    op = input_int("Opción: ", 1, 5)
    if op == 1:
        pw = getpass.getpass("Nueva contraseña (>=6): ")
        if len(pw) < 6:
            print("Muy corta.")
            return
        u["password_hash"] = hash_pw(pw)
        print("Actualizada.")
    elif op == 2:
        role = input("Nuevo rol [empleado/admin]: ").strip().lower()
        if role in {"empleado", "admin"}:
            u["role"] = role
            print("Actualizado.")
        else:
            print("Rol inválido.")
    elif op == 3:
        u["active"] = not u["active"]
        print(f"Ahora {'activo' if u['active'] else 'inactivo'}.")
    elif op == 4:
        confirm = input("Confirme escribiendo ELIMINAR: ").strip()
        if confirm == "ELIMINAR":
            del db["users"][uname]
            print("Eliminado.")
        else:
            print("Cancelado.")
    save_db(db)

def listar_usuarios(db: Dict):
    print("=== Usuarios ===")
    for u in sorted(db["users"].values(), key=lambda x: x["username"].lower()):
        print(f"- {u['username']:<15} rol={u['role']:<8} estado={'activo' if u['active'] else 'inactivo'}")

def admin_ver_editar_fichajes(db: Dict):
    print("=== Ver/Editar fichajes ===")
    uname = pick_user(db, only_active=False)
    if not uname:
        return
    f_in = input("Fecha inicio [YYYY-MM-DD] (enter=hoy): ").strip() or today_str()
    f_fin = input("Fecha fin    [YYYY-MM-DD] (enter=igual): ").strip() or f_in
    try:
        d0 = datetime.strptime(f_in, "%Y-%m-%d").date()
        d1 = datetime.strptime(f_fin, "%Y-%m-%d").date()
    except ValueError:
        print("Formato de fecha inválido.")
        return
    cur = d0
    idx_map = []
    k = 1
    while cur <= d1:
        ps = get_day_punches(db, uname, cur)
        for p in ps:
            print(f"{k}. {p['datetime']}  {p['type']}")
            idx_map.append(p)
            k += 1
        cur += timedelta(days=1)
    if not idx_map:
        print("Sin registros.")
        return
    print("Acciones: 1) Editar  2) Borrar  3) Insertar nuevo  4) Cancelar")
    op = input_int("Opción: ", 1, 4)
    if op in {1, 2}:
        i = input_int("Índice: ", 1, len(idx_map)) - 1
        p = idx_map[i]
        if op == 2:
            db["edited_log"].append({"op": "delete", "prev": p, "at": dt_to_str(now_ts())})
            db["punches"].remove(p)
            save_db(db)
            print("Borrado.")
        else:
            nd = input("Nueva fecha-hora [YYYY-MM-DD HH:MM:SS]: ").strip()
            nt = input("Nuevo tipo [in/out]: ").strip()
            prev = p.copy()
            p["datetime"] = nd
            if nt in {"in", "out"}:
                p["type"] = nt
            db["edited_log"].append({"op": "edit", "prev": prev, "new": p.copy(), "at": dt_to_str(now_ts())})
            save_db(db)
            print("Editado.")
    elif op == 3:
        nd = input("Fecha-hora [YYYY-MM-DD HH:MM:SS]: ").strip()
        nt = input("Tipo [in/out]: ").strip()
        try:
            _ = str_to_dt(nd)
        except ValueError:
            print("Fecha-hora inválida.")
            return
        if nt not in {"in", "out"}:
            print("Tipo inválido.")
            return
        db["punches"].append({"username": uname, "datetime": nd, "type": nt})
        save_db(db)
        print("Insertado.")

def login(db: Dict) -> Optional[Dict]:
    fails = 0
    while fails < MAX_INTENTOS:
        print("=== Iniciar sesión ===")
        user = input("Usuario: ").strip()
        if user not in db["users"]:
            print("Usuario o contraseña inválidos.")
            fails += 1
            continue
        if not db["users"][user]["active"]:
            print("Usuario inactivo.")
            return None
        pw = getpass.getpass("Contraseña: ")
        if hash_pw(pw) == db["users"][user]["password_hash"]:
            return db["users"][user]
        print("Usuario o contraseña inválidos.")
        fails += 1
    print("Máximo de intentos fallidos alcanzado.")
    return None

def menu_empleado(db: Dict, user: Dict):
    while True:
        print("\n=== Menú empleado ===")
        print("1. Registrar entrada")
        print("2. Registrar salida")
        print("3. Ver mi historial (hoy/semana)")
        print("4. Cerrar sesión")
        op = input_int("Opción: ", 1, 4)
        if op == 1:
            add_punch(db, user["username"], "in")
        elif op == 2:
            add_punch(db, user["username"], "out")
        elif op == 3:
            alc = input("Ámbito [hoy/semana]: ").strip().lower()
            if alc not in {"hoy", "semana"}:
                print("Valor inválido.")
            else:
                print_historial(db, user["username"], alc)
                pause()
        elif op == 4:
            return

def menu_admin(db: Dict, user: Dict):
    while True:
        print("\n=== Menú admin ===")
        print("1. Alta/baja/edición de usuarios")
        print("2. Listar usuarios")
        print("3. Ver/editar fichajes por empleado y fecha")
        print("4. Reporte global (día/semana, totales y tardanzas)")
        print("5. Exportar CSV")
        print("6. Cerrar sesión")
        op = input_int("Opción: ", 1, 6)
        if op == 1:
            print("1) Crear  2) Editar")
            sub = input_int("Opción: ", 1, 2)
            if sub == 1:
                crear_usuario(db)
            else:
                editar_usuario(db)
            pause()
        elif op == 2:
            listar_usuarios(db)
            pause()
        elif op == 3:
            admin_ver_editar_fichajes(db)
            pause()
        elif op == 4:
            reporte_global(db)
            pause()
        elif op == 5:
            export_csv(db)
            pause()
        elif op == 6:
            return