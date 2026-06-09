import pandas as pd
import numpy as np
from src.utils.helpers import get_annee_etude


def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Supprime les doublons complets (lignes identiques)."""
    initial = len(df)
    df = df.drop_duplicates()
    print(f"Doublons supprimés : {initial - len(df)}")
    return df


def handle_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    """Gère les valeurs manquantes :
    - note : laisser NaN (sera ignoré dans les calculs)
    - resultat_ue : si manquant, déduire de moyenne_ue si possible (note>=10 -> V, <10 -> NV)
    - moyenne_ue : si manquante, sera calculée ultérieurement
    """
    # resultat_ue manquant : le déduire de moyenne_ue
    mask = df["resultat_ue"].isna() & df["moyenne_ue"].notna()
    df.loc[mask, "resultat_ue"] = df.loc[mask, "moyenne_ue"].apply(
        lambda x: "V" if x >= 10 else "NV"
    )
    return df


def compute_missing_ue_averages(df: pd.DataFrame) -> pd.DataFrame:
    """Calcule la moyenne_ue pour les lignes où elle est manquante, en agrégeant les notes des EC."""
    grouped = df.groupby(["student_id", "semestre", "ue_code", "ue_name"])
    for (student, sem, ue_code, ue_name), group in grouped:
        if group["moyenne_ue"].isna().any():
            mean_note = group["note"].mean()
            if not pd.isna(mean_note):
                df.loc[group.index, "moyenne_ue"] = mean_note
    return df


def normalize_notes(df: pd.DataFrame) -> pd.DataFrame:
    """Normalise les notes : s'assurer qu'elles sont entre 0 et 20, et remplacer les notes aberrantes par NaN."""
    df.loc[(df["note"] < 0) | (df["note"] > 20), "note"] = np.nan
    df.loc[(df["moyenne_ue"] < 0) | (df["moyenne_ue"] > 20), "moyenne_ue"] = np.nan
    return df


def harmonize_formats(df: pd.DataFrame) -> pd.DataFrame:
    """Harmonise les codes UE, noms, résultats."""
    if "ue_code" in df.columns:
        df["ue_code"] = df["ue_code"].str.strip().str.upper()
    if "ue_name" in df.columns:
        df["ue_name"] = df["ue_name"].str.strip()
    if "ec_name" in df.columns:
        df["ec_name"] = df["ec_name"].str.strip()
    if "resultat_ue" in df.columns:
        df["resultat_ue"] = df["resultat_ue"].str.strip().str.upper()
    if "decision_finale" in df.columns:
        df["decision_finale"] = df["decision_finale"].str.strip()
    return df


def detect_duplicate_students(
    df: pd.DataFrame, mapping_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Détecte les anomalies dans les identifiants étudiants :
    - Même student_id avec des noms/matricules différents
    - Même matricule avec des student_id différents
    Retourne un DataFrame des conflits.
    """
    conflicts = []

    # Vérifier les étudiants avec le même student_id mais des noms différents
    if "student_id" in df.columns and "nom_prenom" in mapping_df.columns:
        grouped = mapping_df.groupby("student_id")["nom_prenom"].nunique()
        dup_student_id = grouped[grouped > 1].index.tolist()
        for sid in dup_student_id:
            rows = mapping_df[mapping_df["student_id"] == sid][
                ["student_id", "matricule", "nom_prenom", "filiere"]
            ]
            conflicts.append(
                {
                    "type": "student_id_collision",
                    "student_id": sid,
                    "details": rows.to_dict(orient="records"),
                }
            )

    # Vérifier les mêmes matricules avec des student_id différents
    if "matricule" in mapping_df.columns:
        grouped = mapping_df.groupby("matricule")["student_id"].nunique()
        dup_matricule = grouped[grouped > 1].index.tolist()
        for mat in dup_matricule:
            rows = mapping_df[mapping_df["matricule"] == mat][
                ["student_id", "matricule", "nom_prenom", "filiere"]
            ]
            conflicts.append(
                {
                    "type": "matricule_collision",
                    "matricule": mat,
                    "details": rows.to_dict(orient="records"),
                }
            )

    return pd.DataFrame(conflicts) if conflicts else pd.DataFrame()


def check_semester_continuity(df: pd.DataFrame) -> pd.DataFrame:
    """
    Vérifie la continuité des semestres pour chaque étudiant.
    Retourne un DataFrame des étudiants avec des semestres manquants.
    """
    # Grouper par étudiant et lister les semestres uniques
    semesters = df.groupby("student_id")["semestre"].unique().reset_index()
    semesters["semestres"] = semesters["semestre"].apply(sorted)
    # On attend une progression normale : semestre = 1,2,3,... mais peut avoir des redoublements
    # On va simplement signaler les étudiants qui ont des sauts (>1) sans redoublement apparent ?
    # Simplifié : on détecte les écarts >1 entre semestres consécutifs
    anomalies = []
    for _, row in semesters.iterrows():
        sid = row["student_id"]
        sems = row["semestres"]
        if len(sems) > 1:
            gaps = [sems[i + 1] - sems[i] for i in range(len(sems) - 1)]
            if max(gaps) > 1:
                anomalies.append(
                    {
                        "student_id": sid,
                        "semestres": sems.tolist(),
                        "max_gap": max(gaps),
                    }
                )
    return pd.DataFrame(anomalies)


def check_student_uniqueness(df: pd.DataFrame) -> dict:
    """Vérifie les incohérences par étudiant (filières multiples, décisions contradictoires)."""
    issues = []
    for student_id, group in df.groupby("student_id"):
        filieres = group["filiere"].dropna().unique()
        if len(filieres) > 1:
            issues.append(
                {
                    "student_id": student_id,
                    "type": "filières multiples",
                    "values": list(filieres),
                }
            )
        # Vérifier si un même semestre a des décisions finales différentes
        for sem, sub in group.groupby("semestre"):
            decisions = sub["decision_finale"].dropna().unique()
            if len(decisions) > 1:
                issues.append(
                    {
                        "student_id": student_id,
                        "semestre": sem,
                        "type": "décisions contradictoires",
                        "values": list(decisions),
                    }
                )
    return {"nb_issues": len(issues), "issues": issues}


def handle_student_inconsistencies(df: pd.DataFrame) -> pd.DataFrame:
    """Corrige les incohérences simples :
    - pour les filières multiples, prend la plus fréquente.
    - pour les décisions contradictoires, prend la décision majoritaire (ou la plus favorable ?).
    """
    # Correction des filières multiples
    for student_id, group in df.groupby("student_id"):
        if group["filiere"].nunique() > 1:
            major_filiere = group["filiere"].mode()[0]
            df.loc[df["student_id"] == student_id, "filiere"] = major_filiere
    # Correction des décisions contradictoires (par semestre)
    for student_id, group in df.groupby("student_id"):
        for sem, sub in group.groupby("semestre"):
            if sub["decision_finale"].nunique() > 1:
                # On prend la décision la plus fréquente, ou "Continue" si égalité
                major_decision = sub["decision_finale"].mode()
                if len(major_decision) > 0:
                    decision = major_decision[0]
                else:
                    decision = "Continue"
                df.loc[
                    (df["student_id"] == student_id) & (df["semestre"] == sem),
                    "decision_finale",
                ] = decision
    return df


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Pipeline complet de nettoyage avec gestion des incohérences étudiants."""
    df = remove_duplicates(df)
    df = normalize_notes(df)
    df = compute_missing_ue_averages(df)
    df = handle_missing_values(df)
    df = harmonize_formats(df)
    df = handle_student_inconsistencies(df)  # <-- ajout
    return df
