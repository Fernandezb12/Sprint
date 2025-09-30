from datetime import time

DATA_FILE = "data.json"
CSV_FILE = "reportes.csv"
HORA_INICIO = time(8, 0)  # 08:00
HORA_FIN = time(17, 0)    # 17:00
TARDY_GRACE_MIN = 0       # Tolerancia en minutos
MAX_INTENTOS = 3          # Máximos intentos de login