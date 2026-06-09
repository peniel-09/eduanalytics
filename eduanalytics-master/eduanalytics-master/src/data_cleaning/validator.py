import pandas as pd
from src.data_cleaning.cleaner import check_student_uniqueness


def validate_required_columns(df: pd.DataFrame) -> bool:
    """Vérifie la présence des colonnes essentielles."""
    required = ["student_id", "semestre", "ue_code", "note"]
    missing = [col for col in required if col not in df.columns]
    if missing:
        print(f"Colonnes manquantes : {missing}")
        return False
    return True


def validate_notes_range(df: pd.DataFrame) -> dict:
    """Vérifie que les notes sont dans [0,20] et retourne un rapport."""
    notes = df["note"].dropna()
    invalid = notes[(notes < 0) | (notes > 20)]
    return {
        "total_notes": len(notes),
        "invalid_count": len(invalid),
        "invalid_ratio": len(invalid) / len(notes) if len(notes) > 0 else 0,
    }


def validate_semesters(df: pd.DataFrame) -> dict:
    """Sépare les semestres par type (licence/master) selon la colonne filiere."""
    if "filiere" in df.columns and not df["filiere"].isna().all():
        # Pour chaque semestre, on regarde si la filière associée contient "Master"
        sem_licence = (
            df[df["filiere"].str.contains("Licence", na=False)]["semestre"]
            .dropna()
            .unique()
        )
        sem_master = (
            df[df["filiere"].str.contains("Master", na=False)]["semestre"]
            .dropna()
            .unique()
        )
    else:
        # Utiliser les numéros (1-6 licence, 7-10 master)
        sem = df["semestre"].dropna().unique()
        sem_licence = [s for s in sem if 1 <= s <= 6]
        sem_master = [s for s in sem if 7 <= s <= 10]
    return {
        "licence": sorted(sem_licence),
        "master": sorted(sem_master),
        "values": sorted(set(sem_licence) | set(sem_master)),
    }


def generate_validation_report(df: pd.DataFrame) -> dict:
    """Génère un rapport complet de validation"""
    report = {
        "required_columns_ok": validate_required_columns(df),
        "notes_range": validate_notes_range(df),
        "semestres": validate_semesters(df),
        "student_uniqueness": check_student_uniqueness(df),
        "nb_lignes": len(df),
        "nb_etudiants": df["student_id"].nunique() if "student_id" in df.columns else 0,
        "nb_ue": df["ue_code"].nunique() if "ue_code" in df.columns else 0,
    }
    return report
