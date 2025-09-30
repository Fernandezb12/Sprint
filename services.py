from datetime import datetime, date, timedelta
from typing import Dict, List, Optional
from utils import str_to_dt, dt_to_str, today_str, week_bounds
from repository import save_db

def get_day_punches(db: Dict, uname: str, day: date) -> List[Dict]:
    ds = today_str(day)
    return sorted(
        [p for p in db["punches"] if p["username"] == uname and p["datetime"].startswith(ds)],
        key=lambda x: x["datetime"],
    )

def add_punch(db: Dict, uname: str, ptype: str, when: Optional[datetime] = None, force: bool = False) -> bool:
    when = when or datetime.now()
    ds = dt_to_str(when)
    punches_today = get_day_punches(db, uname, when.date())
    if not force and punches_today and punches_today[-1]["type"] == ptype:
        print("Rechazado. Doble marcación del mismo tipo.")
        return False
    db["punches"].append({"username": uname, "datetime": ds, "type": ptype})
    save_db(db)
    print(f"{'Entrada' if ptype=='in' else 'Salida'} registrada: {ds}")
    return True

def compute_hours_and_tardy(db: Dict, uname: str, day: date) -> tuple[timedelta, int, List[Dict]]:
    punches = get_day_punches(db, uname, day)
    total = timedelta(0)
    last_in = None
    for p in punches:
        if p["type"] == "in":
            last_in = str_to_dt(p["datetime"])
        elif p["type"] == "out" and last_in:
            total += str_to_dt(p["datetime"]) - last_in
            last_in = None
    cfg = db["config"]
    start_time = datetime.combine(day, datetime.strptime(cfg["start_time"], "%H:%M").time())
    grace = timedelta(minutes=cfg.get("tardy_grace_min", 0))
    tardy_min = 0
    first_in = next((str_to_dt(p["datetime"]) for p in punches if p["type"] == "in"), None)
    if first_in and first_in > start_time + grace:
        tardy_min = int((first_in - (start_time + grace)).total_seconds() // 60)
    return total, tardy_min, punches

def print_historial(db: Dict, uname: str, scope: str):
    assert scope in {"hoy", "semana"}
    if scope == "hoy":
        d0 = d1 = date.today()
    else:
        d0, d1 = week_bounds(date.today())
    cur = d0
    total_all = timedelta(0)
    tardy_all = 0
    while cur <= d1:
        total, tardy_min, punches = compute_hours_and_tardy(db, uname, cur)
        if punches:
            print(f"{cur}:")
            for p in punches:
                print(f"  - {p['type']:>3}  {p['datetime'][11:]}")
            print(f"  Horas: {total}  Tardanza(min): {tardy_min}")
            total_all += total
            tardy_all += tardy_min
        cur += timedelta(days=1)
    print(f"Totales -> Horas: {total_all}  Tardanza(min): {tardy_all}")

def export_csv(db: Dict):
    from config import CSV_FILE
    import csv
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["username", "fecha", "hora", "tipo"])
        for p in sorted(db["punches"], key=lambda x: (x["username"], x["datetime"])):
            dt = str_to_dt(p["datetime"])
            w.writerow([p["username"], dt.strftime("%Y-%m-%d"), dt.strftime("%H:%M:%S"), p["type"]])
    print(f"CSV exportado: {CSV_FILE}")

def reporte_global(db: Dict):
    print("=== Reporte global ===")
    modo = input("Ámbito [dia/semana]: ").strip().lower()
    if modo not in {"dia", "semana"}:
        print("Valor inválido.")
        return
    if modo == "dia":
        d0 = d1 = date.today()
    else:
        d0, d1 = week_bounds(date.today())
    resumen = {}
    cur = d0
    while cur <= d1:
        for uname in db["users"].keys():
            total, tardy, punches = compute_hours_and_tardy(db, uname, cur)
            if punches:
                r = resumen.setdefault(uname, {"horas": timedelta(0), "tardanza": 0, "dias": 0})
                r["horas"] += total
                r["tardanza"] += tardy
                r["dias"] += 1
        cur += timedelta(days=1)
    if not resumen:
        print("Sin datos.")
        return
    print("Usuario            Horas            Tardanza(min)  Días")
    for u, r in sorted(resumen.items()):
        print(f"{u:<18} {str(r['horas']):<15} {r['tardanza']:<14} {r['dias']}")