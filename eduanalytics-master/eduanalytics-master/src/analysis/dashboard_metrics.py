import pandas as pd
import numpy as np
from scipy import stats


# ----------------------------------------------------------------------
# Métriques globales
# ----------------------------------------------------------------------
def compute_global_metrics(df_etudiants, df_valid):
    """Calcule les indicateurs généraux du tableau de bord."""
    total_etu = df_etudiants["student_id"].nunique()
    moy_glob = df_etudiants["moyenne_generale"].mean()
    med_glob = df_etudiants["moyenne_generale"].median()
    admis_set = {"Admis", "Continue", "Enjambement"}
    n_admis = df_etudiants[df_etudiants["decision_finale"].isin(admis_set)][
        "student_id"
    ].nunique()
    taux_reussite = n_admis / total_etu * 100 if total_etu else 0
    n_rattrapage = df_valid[df_valid["resultat_ue"] == "V*"]["student_id"].nunique()
    taux_rattrapage_pct = n_rattrapage / total_etu * 100 if total_etu else 0
    return {
        "total_etu": total_etu,
        "moy_glob": moy_glob,
        "med_glob": med_glob,
        "taux_reussite": taux_reussite,
        "taux_rattrapage_pct": taux_rattrapage_pct,
    }


# ----------------------------------------------------------------------
# Statistiques par matière (EC)
# ----------------------------------------------------------------------
# def compute_stats_ec(df_notes):
#     """Retourne un DataFrame agrégé par EC : moyenne, médiane, écart-type, etc."""
#     stats_ec = (
#         df_notes.groupby(["semestre", "ue_code", "ue_name", "ec_name"])["note"]
#         .agg(
#             moyenne="mean",
#             mediane="median",
#             ecart_type="std",
#             note_max="max",
#             note_min="min",
#             nb_notes="count",
#         )
#         .reset_index()
#     )
#     stats_ec["taux_sous_moy"] = (
#         df_notes.groupby(["semestre", "ue_code", "ue_name", "ec_name"])["note"]
#         .apply(lambda x: (x < 12).mean() * 100)
#         .values
#     )
#     return stats_ec.sort_values("moyenne")


def compute_stats_ec(df_notes):
    stats_ec = (
        df_notes.groupby(["semestre", "ue_code", "ue_name", "ec_name"])["note"]
        .agg(
            moyenne="mean",
            mediane="median",
            ecart_type="std",
            note_max="max",
            note_min="min",
            nb_notes="count",
        )
        .reset_index()
    )
    # Calcul du taux sous la moyenne
    taux = (
        df_notes.groupby(["semestre", "ue_code", "ue_name", "ec_name"])["note"]
        .apply(lambda x: (x < 12).mean() * 100)
        .values
    )
    stats_ec["taux_sous_moy"] = taux
    return stats_ec


def get_ec_detail(df_notes, ec_name):
    """Retourne la série des notes pour un EC donné."""
    return df_notes[df_notes["ec_name"] == ec_name]["note"]


def shapiro_normality_test(series):
    """Test de normalité de Shapiro-Wilk, retourne (stat, p_value)."""
    if len(series) >= 8:
        return stats.shapiro(series.dropna())
    return (None, None)


# ----------------------------------------------------------------------
# Résultats & admissions
# ----------------------------------------------------------------------
def compute_admission_stats(df_etudiants, df_valid):
    total_etu = df_etudiants["student_id"].nunique()
    admis_normale = df_etudiants[df_etudiants["decision_finale"] == "Admis"][
        "student_id"
    ].nunique()
    admis_continue = df_etudiants[
        df_etudiants["decision_finale"].isin(["Continue", "Enjambement"])
    ]["student_id"].nunique()
    redoublants = df_etudiants[df_etudiants["decision_finale"] == "Redouble"][
        "student_id"
    ].nunique()
    via_rattrapage = df_valid[df_valid["resultat_ue"] == "V*"]["student_id"].nunique()
    return {
        "total_etu": total_etu,
        "admis_normale": admis_normale,
        "admis_continue": admis_continue,
        "redoublants": redoublants,
        "via_rattrapage": via_rattrapage,
    }


def compute_decision_counts(df_etudiants):
    """Nombre d'étudiants par décision finale."""
    return (
        df_etudiants.groupby("decision_finale")["student_id"]
        .nunique()
        .reset_index(name="nb_etudiants")
    )


def compute_taux_echec_ue_top(df_valid, top=15):
    """Top N UE par taux d'échec (NV)."""
    ue_total = df_valid.groupby("ue_name")["student_id"].nunique()
    ue_nv = (
        df_valid[df_valid["resultat_ue"] == "NV"]
        .groupby("ue_name")["student_id"]
        .nunique()
    )
    taux = (ue_nv / ue_total * 100).fillna(0).sort_values(ascending=False).head(top)
    return taux


def compute_taux_reussite_par_filiere(df_etudiants, admis_set):
    """Taux de réussite par filière."""
    taux = (
        df_etudiants.groupby("filiere")
        .apply(lambda x: x["decision_finale"].isin(admis_set).mean() * 100)
        .reset_index(name="taux_reussite")
    )
    return taux


def compute_taux_reussite_par_niveau(df_etudiants, admis_set):
    """Taux de réussite par niveau (L1, L2, ...)."""
    taux = (
        df_etudiants.groupby("annee")
        .apply(lambda x: x["decision_finale"].isin(admis_set).mean() * 100)
        .reset_index(name="taux_reussite")
    )
    return taux


def compute_ue_difficiles(df_valid):
    """Matières difficiles : taux d'échec (NV) et taux de rattrapage (V*)."""
    ue_v_star = (
        df_valid[df_valid["resultat_ue"] == "V*"]
        .groupby("ue_name")["student_id"]
        .nunique()
    )
    ue_nv = (
        df_valid[df_valid["resultat_ue"] == "NV"]
        .groupby("ue_name")["student_id"]
        .nunique()
    )
    ue_total = df_valid.groupby("ue_name")["student_id"].nunique()
    df_difficile = pd.DataFrame(
        {
            "NV": ue_nv,
            "V*": ue_v_star.reindex(ue_nv.index, fill_value=0),
            "Total": ue_total,
        }
    ).fillna(0)
    df_difficile["Taux NV (%)"] = (
        df_difficile["NV"] / df_difficile["Total"] * 100
    ).round(1)
    df_difficile["Taux V* (%)"] = (
        df_difficile["V*"] / df_difficile["Total"] * 100
    ).round(1)
    return df_difficile.sort_values("Taux NV (%)", ascending=False).head(20)


# ----------------------------------------------------------------------
# Analyse du rattrapage
# ----------------------------------------------------------------------
def compute_rattrapage_stats(df_valid, total_etu):
    """Statistiques globales sur les V*, V, NV."""
    total_ue_obs = len(df_valid)
    n_v = (df_valid["resultat_ue"] == "V").sum()
    n_vs = (df_valid["resultat_ue"] == "V*").sum()
    n_nv = (df_valid["resultat_ue"] == "NV").sum()
    etu_rattrapage = df_valid[df_valid["resultat_ue"].isin(["V*", "NV"])][
        "student_id"
    ].nunique()
    etu_reussi_ratt = df_valid[df_valid["resultat_ue"] == "V*"]["student_id"].nunique()
    taux_succes_ratt = etu_reussi_ratt / etu_rattrapage * 100 if etu_rattrapage else 0
    return {
        "total_ue_obs": total_ue_obs,
        "n_v": n_v,
        "n_vs": n_vs,
        "n_nv": n_nv,
        "etu_rattrapage": etu_rattrapage,
        "etu_reussi_ratt": etu_reussi_ratt,
        "taux_succes_ratt": taux_succes_ratt,
    }


def compute_rattrapage_ue_gain(df_valid):
    """Pour chaque UE, moyenne des V* et nombre de V*."""
    gain = (
        df_valid.groupby("ue_name")
        .apply(
            lambda x: pd.Series(
                {
                    "moy_Vs": x[x["resultat_ue"] == "V*"]["moyenne_ue"].mean(),
                    "n_Vs": (x["resultat_ue"] == "V*").sum(),
                }
            )
        )
        .dropna(subset=["moy_Vs"])
        .reset_index()
    )
    return gain.sort_values("moy_Vs", ascending=False).head(15)


# ----------------------------------------------------------------------
# Distribution des moyennes
# ----------------------------------------------------------------------
def get_mention(moyenne):
    if moyenne >= 16:
        return "Très Bien (≥16)"
    elif moyenne >= 14:
        return "Bien (14-16)"
    elif moyenne >= 12:
        return "Assez Bien (12-14)"
    elif moyenne >= 10:
        return "Passable (10-12)"
    else:
        return "Ajourné (<10)"


def compute_distribution_moyennes(df_etudiants):
    """Retourne la série des moyennes et les statistiques de base."""
    moyennes = df_etudiants["moyenne_generale"].dropna()
    return {
        "moyennes": moyennes,
        "mean": moyennes.mean(),
        "median": moyennes.median(),
        "std": moyennes.std(),
    }


def compute_mentions(df_etudiants):
    """Ajoute la mention et retourne les effectifs par mention et par filière."""
    df = df_etudiants.copy()
    df["mention"] = df["moyenne_generale"].apply(get_mention)
    ordre = [
        "Très Bien (≥16)",
        "Bien (14-16)",
        "Assez Bien (12-14)",
        "Passable (10-12)",
        "Ajourné (<10)",
    ]
    counts = df["mention"].value_counts().reindex(ordre).fillna(0)
    # Par filière
    by_filiere = (
        df.groupby(["filiere", "mention"])["student_id"]
        .nunique()
        .reset_index(name="nb")
    )
    by_filiere["mention"] = pd.Categorical(
        by_filiere["mention"], categories=ordre, ordered=True
    )
    by_filiere = by_filiere.sort_values("mention")
    return counts, by_filiere, ordre
