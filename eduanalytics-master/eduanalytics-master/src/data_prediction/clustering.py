import os

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import dendrogram, fcluster, linkage
from scipy.spatial.distance import pdist
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

from src.utils.config import DATABASE_PATH
from src.utils.helpers import get_annee_etude

# Features utilisées pour le clustering
FEATURES = [
    "moyenne_generale_mean",  # niveau global
    "ecart_type_ue",  # homogénéité entre UE
    "nb_ue_nv",  # fragilité : UE échouées
    "nb_ue_vstar",  # recours au rattrapage
    "taux_reussite",  # proportion UE validées (V + V*)
    "taux_rattrapage",  # proportion V* parmi les validations
]

# Décisions "positives" dans la DB
DECISIONS_ADMIS = {
    "Admis",
    "Continue",
    "Enjambement",
    "InstanceSout",
    "Instance",
    "Soutenance",
}


# ── Chargement des données ────────────────────────────────────────────────────


def load_data(
    filiere_filter=None, semestre_filter=None, annee_filter=None, niveau_filter=None
) -> pd.DataFrame:

    if not os.path.exists(DATABASE_PATH):
        return pd.DataFrame()

    engine = create_engine(f"sqlite:///{DATABASE_PATH}")
    query = "SELECT * FROM resultats_ec"
    conditions = []
    if filiere_filter:
        conditions.append(f"filiere = '{filiere_filter}'")
    if semestre_filter is not None:
        conditions.append(f"semestre = {semestre_filter}")
    if annee_filter:
        conditions.append(f"annee_universitaire = '{annee_filter}'")
    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    try:
        df = pd.read_sql_query(query, engine)
    except OperationalError:
        return pd.DataFrame()

    if df.empty:
        return df

    df["annee"] = df.apply(
        lambda row: get_annee_etude(row["semestre"], row["filiere"]), axis=1
    )

    if niveau_filter and niveau_filter != "Tous":
        df = df[df["annee"] == niveau_filter]

    return df


def normaliser_decision(valeur) -> str:
    """Normalise decision_finale → 'Admis' | 'Ajourné' | 'Inconnu'."""
    if pd.isna(valeur):
        return "Inconnu"
    if str(valeur).strip() in DECISIONS_ADMIS:
        return "Admis"
    if str(valeur).strip() in {"Redouble"}:
        return "Ajourné"
    return "Inconnu"


_normaliser_decision = normaliser_decision


# ── Agrégation EC → profil étudiant ──────────────────────────────────────────


def construire_profil_etudiant(df: pd.DataFrame) -> pd.DataFrame:

    if df.empty:
        return pd.DataFrame()

    df_ue = df.drop_duplicates(subset=["student_id", "semestre", "ue_code"]).copy()

    profil = (
        df_ue.groupby(["student_id", "semestre"])
        .apply(_agreger_un_etudiant)
        .reset_index()
    )

    meta = (
        df[
            [
                "student_id",
                "semestre",
                "filiere",
                "annee",
                "annee_universitaire",
                "moyenne_generale",
                "decision_finale",
            ]
        ]
        .drop_duplicates(subset=["student_id", "semestre"])
        .rename(
            columns={"moyenne_generale": "moy_gen_raw", "decision_finale": "decision"}
        )
    )
    profil = profil.merge(meta, on=["student_id", "semestre"], how="left")

    profil["moyenne_generale_mean"] = (
        profil["moy_gen_raw"].fillna(profil["moy_calculee"]).round(2)
    )
    profil["resultat_final"] = profil["decision"].apply(normaliser_decision)

    cols = [
        "student_id",
        "filiere",
        "annee",
        "semestre",
        "annee_universitaire",
        "moyenne_generale_mean",
        "ecart_type_ue",
        "nb_ue_nv",
        "nb_ue_vstar",
        "nb_ue_v",
        "nb_ue_total",
        "taux_reussite",
        "taux_rattrapage",
        "est_alle_en_rattrapage",
        "resultat_final",
    ]
    return profil[[c for c in cols if c in profil.columns]]


def _agreger_un_etudiant(group: pd.DataFrame) -> pd.Series:
    nb_v = (group["resultat_ue"] == "V").sum()
    nb_vstar = (group["resultat_ue"] == "V*").sum()
    nb_nv = (group["resultat_ue"] == "NV").sum()
    nb_total = len(group)

    total_valid = nb_v + nb_vstar
    taux_reussite = total_valid / nb_total if nb_total > 0 else 0.0
    taux_rattrapage = nb_vstar / total_valid if total_valid > 0 else 0.0

    moy_ue_vals = group["moyenne_ue"].dropna()
    ecart_type_ue = float(moy_ue_vals.std()) if len(moy_ue_vals) > 1 else 0.0
    moy_calculee = float(moy_ue_vals.mean()) if len(moy_ue_vals) > 0 else np.nan

    return pd.Series(
        {
            "nb_ue_v": int(nb_v),
            "nb_ue_vstar": int(nb_vstar),
            "nb_ue_nv": int(nb_nv),
            "nb_ue_total": int(nb_total),
            "taux_reussite": round(taux_reussite, 4),
            "taux_rattrapage": round(taux_rattrapage, 4),
            "ecart_type_ue": round(ecart_type_ue, 4),
            "moy_calculee": (
                round(moy_calculee, 2) if not np.isnan(moy_calculee) else np.nan
            ),
            "est_alle_en_rattrapage": nb_vstar > 0,
        }
    )


def preparer_features(df: pd.DataFrame) -> tuple[np.ndarray, pd.DataFrame]:
    cols_requises = FEATURES + [
        "student_id",
        "filiere",
        "annee",
        "semestre",
        "resultat_final",
    ]
    cols_presentes = [c for c in cols_requises if c in df.columns]
    df_clean = df[cols_presentes].copy()
    df_clean = df_clean.dropna(subset=FEATURES)

    if df_clean.empty:
        raise ValueError(
            "Aucune donnée suffisante pour le clustering. "
            "Vérifiez que les données sont bien importées."
        )
    if len(df_clean) < 2:
        raise ValueError(
            f"Pas assez d'étudiants ({len(df_clean)}) pour le clustering. "
            "Importez plus de données ou élargissez les filtres."
        )

    X = df_clean[FEATURES].values
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    return X_scaled, df_clean


# ── CAH — Cœur de l'algorithme ────────────────────────────────────────────────


def calculer_linkage(X_scaled: np.ndarray) -> np.ndarray:
    """
    Calcule la matrice de linkage avec le critère Ward.

    Ward minimise l'augmentation de variance intra-cluster à chaque fusion,
    produisant des clusters compacts et bien séparés.
    """
    return linkage(X_scaled, method="ward", metric="euclidean")


def _k_depuis_seuil(Z: np.ndarray, seuil: float) -> int:
    """
    Retourne le nombre de groupes = nombre d'intersections de la ligne
    horizontale à `seuil` avec le dendrogramme.
    C'est exactement ce que fait fcluster — la seule source de vérité.
    """
    labels = fcluster(Z, t=seuil, criterion="distance")
    return int(len(np.unique(labels)))


def trouver_k_naturel(Z: np.ndarray) -> int:
    """
    Estime le nombre optimal de clusters via un vote entre 3 méthodes.

    Toutes les méthodes calculent d'abord un SEUIL de coupure, puis
    convertissent via _k_depuis_seuil — même logique que figure_dendrogramme,
    donc suggestion et dendrogramme sont toujours synchronisés.

      1. Accélération (2ème dérivée) — coude dans la courbe de coût.
      2. Z-score local — fusion anormalement coûteuse vs ses voisines.
      3. Saut relatif — ratio h[i]/h[i-1], robuste aux échelles étalées.

    Résultat = médiane des 3 votes, contraint dans [2, min(8, n//3)].
    """
    n = len(Z) + 1
    hauteurs = Z[:, 2]  # croissant (ordre scipy)
    k_max = min(8, max(2, n // 3))

    # ── Méthode 1 : accélération (2ème dérivée) ──────────────────────────────
    last = hauteurs[-(k_max + 1) :]  # k_max+1 dernières fusions (croissant)
    if len(last) >= 3:
        acc = np.diff(last, n=2)
        idx = int(np.argmax(acc))
        # Le coude est entre last[idx] et last[idx+1]
        seuil1 = (last[idx] + last[idx + 1]) / 2
        k_accel = _k_depuis_seuil(Z, seuil1)
    else:
        k_accel = 2

    # ── Méthode 2 : z-score local ─────────────────────────────────────────────
    k_incons = 2
    best_z = -np.inf
    start = max(len(hauteurs) - k_max - 1, 4)
    for i in range(len(hauteurs) - 1, start, -1):
        voisins = hauteurs[max(0, i - 4) : i]
        if len(voisins) < 2:
            continue
        mu, sigma = voisins.mean(), voisins.std()
        if sigma < 1e-10:
            continue
        z = (hauteurs[i] - mu) / sigma
        if z > best_z:
            best_z = z
            seuil2 = (hauteurs[i - 1] + hauteurs[i]) / 2
            k_incons = _k_depuis_seuil(Z, seuil2)

    # ── Méthode 3 : saut relatif ─────────────────────────────────────────────
    k_relatif = 2
    best_ratio = -np.inf
    start_r = max(len(hauteurs) - k_max - 1, 1)
    for i in range(len(hauteurs) - 1, start_r, -1):
        if hauteurs[i - 1] < 1e-10:
            continue
        ratio = hauteurs[i] / hauteurs[i - 1]
        if ratio > best_ratio:
            best_ratio = ratio
            seuil3 = (hauteurs[i - 1] + hauteurs[i]) / 2
            k_relatif = _k_depuis_seuil(Z, seuil3)

    # ── Vote : médiane des trois estimations ─────────────────────────────────
    votes = sorted([max(2, k_accel), max(2, k_incons), max(2, k_relatif)])
    k_vote = votes[1]

    return int(np.clip(k_vote, 2, k_max))


def couper_arbre(
    Z: np.ndarray, df_clean: pd.DataFrame, k: int = None, seuil: float = None
) -> pd.DataFrame:
    """
    Coupe le dendrogramme pour produire k clusters (ou selon un seuil de hauteur).
    Nomme ensuite les clusters automatiquement.
    """
    if k is not None:
        labels = fcluster(Z, t=k, criterion="maxclust")
    elif seuil is not None:
        labels = fcluster(Z, t=seuil, criterion="distance")
    else:
        k = trouver_k_naturel(Z)
        labels = fcluster(Z, t=k, criterion="maxclust")

    df_result = df_clean.copy()
    df_result["cluster"] = labels
    noms = nommer_clusters(df_result)
    df_result["cluster_label"] = df_result["cluster"].map(noms)
    return df_result


# ── Nommage automatique ───────────────────────────────────────────────────────


def nommer_clusters(df_clustered: pd.DataFrame) -> dict:
    """
    Attribue un nom unique à chaque cluster en combinant des seuils absolus
    et un système de différenciation en cas de doublons (k > 5).
    """
    stats = df_clustered.groupby("cluster")[FEATURES].mean()
    noms_bruts = {}

    for idx, row in stats.iterrows():
        moyenne = row["moyenne_generale_mean"]
        reussite = row["taux_reussite"]
        rattrapage = row["taux_rattrapage"]
        ue_echouees = row["nb_ue_nv"]

        if moyenne >= 13.5 and reussite >= 0.85 and ue_echouees < 0.5:
            profil = "Excellent régulier"
        elif reussite < 0.4 or ue_echouees >= 3:
            profil = "En décrochage"
        elif reussite >= 0.4 and reussite < 0.7 and moyenne < 10.5:
            profil = "Fragile chronique"
        elif rattrapage > 0.40 and reussite >= 0.7:
            profil = "Rattrapeur résilient"
        else:
            profil = "Niveau intermédiaire"

        noms_bruts[idx] = profil

    noms_finals = {}
    comptes_profils = {}
    for profil in noms_bruts.values():
        comptes_profils[profil] = comptes_profils.get(profil, 0) + 1

    indices_actuels = {}
    for idx, profil in noms_bruts.items():
        if comptes_profils[profil] > 1:
            indices_actuels[profil] = indices_actuels.get(profil, 0) + 1
            noms_finals[idx] = f"{profil} (Groupe {indices_actuels[profil]})"
        else:
            noms_finals[idx] = profil

    return noms_finals


# ── Résumé & visualisation ────────────────────────────────────────────────────


def resume_clusters(df_clustered: pd.DataFrame) -> pd.DataFrame:
    """Tableau de synthèse par profil identifié."""
    return (
        df_clustered.groupby("cluster_label")
        .agg(
            nb_etudiants=("student_id", "count"),
            moyenne_generale=("moyenne_generale_mean", "mean"),
            ecart_type_moyen=("ecart_type_ue", "mean"),
            taux_reussite_moyen=("taux_reussite", "mean"),
            taux_rattrapage_moyen=("taux_rattrapage", "mean"),
            nb_ue_nv_moyen=("nb_ue_nv", "mean"),
            taux_admis=("resultat_final", lambda x: (x == "Admis").mean() * 100),
        )
        .round(2)
        .reset_index()
        .sort_values("moyenne_generale", ascending=False)
    )


def projeter_pca(X_scaled: np.ndarray, df_clustered: pd.DataFrame) -> pd.DataFrame:
    """Projette les données en 2D via PCA pour la visualisation des clusters."""
    pca = PCA(n_components=2, random_state=42)
    coords = pca.fit_transform(X_scaled[: len(df_clustered)])
    df_out = df_clustered.copy()
    df_out["pca_x"] = coords[:, 0].round(4)
    df_out["pca_y"] = coords[:, 1].round(4)
    df_out["variance_expliquee"] = round(
        float(pca.explained_variance_ratio_.sum()) * 100, 1
    )
    return df_out


def figure_dendrogramme(
    Z: np.ndarray, df_clean: pd.DataFrame, k: int = None, max_feuilles: int = 50
) -> plt.Figure:
    """
    Génère la figure matplotlib du dendrogramme, prête pour st.pyplot().

    Affiche une ligne horizontale rouge à la hauteur de coupure correspondant
    au k choisi (ou suggéré).
    """
    k_final = k if k is not None else trouver_k_naturel(Z)

    # Trouver le seuil tel que fcluster donne exactement k_final groupes.
    # On cherche par bisection entre les hauteurs de fusion triées.
    hauteurs_triees = np.sort(Z[:, 2])[::-1]
    seuil_coupe = hauteurs_triees[-1]  # fallback
    for i in range(len(hauteurs_triees) - 1):
        seuil_candidat = (hauteurs_triees[i] + hauteurs_triees[i + 1]) / 2
        if _k_depuis_seuil(Z, seuil_candidat) == k_final:
            seuil_coupe = seuil_candidat
            break

    fig, ax = plt.subplots(figsize=(14, 5))
    fig.patch.set_facecolor("#FAFAFA")
    ax.set_facecolor("#FAFAFA")

    tronque = len(df_clean) > max_feuilles

    dendro_kwargs = dict(
        ax=ax,
        color_threshold=seuil_coupe,
        above_threshold_color="#AAAAAA",
        leaf_rotation=90,
        leaf_font_size=8,
    )
    if tronque:
        dendro_kwargs.update(truncate_mode="lastp", p=max_feuilles)

    dendrogram(Z, **dendro_kwargs)

    ax.axhline(
        y=seuil_coupe,
        color="#C0392B",
        linestyle="--",
        linewidth=1.5,
        label=f"Coupure → {k_final} profils",
    )

    ax.set_title(
        f"Dendrogramme — Clustering Hiérarchique (Ward)  |  "
        f"{'Tronqué aux ' + str(max_feuilles) + ' dernières fusions' if tronque else str(len(df_clean)) + ' étudiants'}",
        fontsize=12,
        pad=14,
        color="#1F3864",
    )
    ax.set_xlabel(
        "Étudiants (ou groupes fusionnés)" if tronque else "Étudiants",
        fontsize=10,
        color="#404040",
    )
    ax.set_ylabel("Distance de Ward (coût de fusion)", fontsize=10, color="#404040")
    ax.legend(fontsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    return fig
