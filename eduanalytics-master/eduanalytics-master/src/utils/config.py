import os
from pathlib import Path

# Racine du projet
ROOT_DIR = Path(__file__).parent.parent.parent
DATA_DIR = ROOT_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
DB_DIR = DATA_DIR / "database"

# Base de données
DATABASE_PATH = DB_DIR / "eduanalytics.db"

# Colonnes attendues après extraction
EXPECTED_COLUMNS = [
    "student_id", "semestre", "numero_ordre", "ue_code", "ue_name",
    "ec_name", "note", "resultat_ue", "decision_ue", "moyenne_ue"
]

# Seuils de validation
VALIDATION_THRESHOLD = 12.0  # note >= 12 = validé

# Création des dossiers si nécessaire
for dir_path in [RAW_DATA_DIR, PROCESSED_DATA_DIR, DB_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)