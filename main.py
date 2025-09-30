import sys
from repository import load_db
from ui import login, menu_empleado, menu_admin

def main():
    db = load_db()
    while True:
        print("\n=== Menú principal ===")
        print("1. Iniciar sesión")
        print("2. Salir")
        op = int(input("Opción: "))
        if op == 2:
            print("Fin.")
            return
        elif op == 1:
            user = login(db)
            if not user:
                continue
            if user["role"] == "admin":
                menu_admin(db, user)
            else:
                menu_empleado(db, user)
        else: 
            print("Opción inválida.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrumpido.")
        sys.exit(0)