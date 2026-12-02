"""Q7 - Combien de types de stations existe-t-il, et qu'est-ce qui les caractérise ?

Méthode (cours) : K-Means sur trois variables d'exploitation standardisées
(capacite, altitude_m, interventions_mois). Les flux du matin (features.py) et
le type de quartier servent ensuite à décrire chaque groupe.

Contrat du projet : run(stations, trajets, abonnes) renvoie un dictionnaire
avec les clés question, chiffre_cle, methode, verification, decision, gain,
figures.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # pas de fenêtre : les figures sont enregistrées
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

try:  # importé par run_analysis.py (package src)
    from .data_loader import get_prepared_dataset
    from .features import flux_station_heure, profil_stations
except ImportError:  # lancé directement : python src/q7_typologie_stations.py
    from data_loader import get_prepared_dataset
    from features import flux_station_heure, profil_stations

COLONNES = ["capacite", "altitude_m", "interventions_mois"]
K_RETENU = 3
SEED = 42
RACINE = Path(__file__).resolve().parents[1]
FIG_DIR = RACINE / "outputs" / "figures"


def clusteriser(df_stations):
    """K-Means à K_RETENU groupes. Réutilisé par Q8 pour avoir les mêmes groupes."""
    X = StandardScaler().fit_transform(df_stations[COLONNES])
    return KMeans(n_clusters=K_RETENU, n_init=15, random_state=SEED).fit_predict(X)


def scores_par_k(df_stations):
    """Silhouette et inertie pour k = 2 à 5."""
    X = StandardScaler().fit_transform(df_stations[COLONNES])
    lignes = {}
    for k in range(2, 6):
        km = KMeans(n_clusters=k, n_init=10, random_state=SEED)
        labels = km.fit_predict(X)
        lignes[k] = {"silhouette": silhouette_score(X, labels), "inertie": km.inertia_}
    return pd.DataFrame(lignes).T


def analyse_stations(df_stations, df_trajets):
    # Variables de flux calculées par features.py
    flux = flux_station_heure(df_trajets, df_stations)
    df_profil = profil_stations(flux, df_stations)

    scores = scores_par_k(df_stations)

    # Regrouper les stations en 3 clusters avec K-Means
    df_stations["cluster"] = clusteriser(df_stations)
    df_profil["cluster"] = df_stations["cluster"].values

    # Résumer chaque cluster par moyenne et effectif
    profils = (
        df_profil.groupby("cluster")
        .agg(
            nb_stations=("station", "count"),
            capacite_moy=("capacite", "mean"),
            altitude_moy=("altitude_m", "mean"),
            interventions_moy=("interventions_mois", "mean"),
            dep_matin_moy=("dep_matin", "mean"),
            arr_matin_moy=("arr_matin", "mean"),
            taux_vidage_moy=("part_departs", "mean"),
        )
        .round(1)
    )
    quartiers = pd.crosstab(df_stations["cluster"], df_stations["type_quartier"])

    couleurs = {0: "#2E9E6B", 1: "#3B7EA1", 2: "#F38B2B"}
    fig, ax = plt.subplots(figsize=(10, 6))
    for c in sorted(df_stations["cluster"].unique()):
        subset = df_stations[df_stations["cluster"] == c]
        x = subset["capacite"]
        y = subset["interventions_mois"]
        ax.add_patch(Ellipse(
            xy=(x.mean(), y.mean()),
            width=max(x.std() * 3.2, 4.0),
            height=max(y.std() * 3.2, 3.0),
            edgecolor=couleurs[c], facecolor=couleurs[c],
            alpha=0.14, linestyle="--", linewidth=1.5, zorder=1,
        ))
        ax.scatter(x, y, color=couleurs[c], s=65,
                   label=f"Cluster {c} (n={len(subset)})", zorder=2)

    centroides = df_stations.groupby("cluster")[["capacite", "interventions_mois"]].mean()
    ax.scatter(centroides["capacite"], centroides["interventions_mois"], marker="X", s=180,
               color="#1B365D", edgecolor="white", linewidth=1.2, label="Centroïdes", zorder=3)
    ax.set_title("Les types de stations (Capacité vs Interventions/mois)",
                 fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Capacité (nombre de bornes)", fontsize=11)
    ax.set_ylabel("Interventions par mois", fontsize=11)
    ax.grid(True, alpha=0.35)
    ax.legend(frameon=True, facecolor="white", framealpha=0.95, loc="upper right")
    plt.tight_layout()

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    chemin = FIG_DIR / "q7_clusters.png"
    fig.savefig(chemin, dpi=150)
    plt.close(fig)

    return profils, quartiers, scores, str(chemin.relative_to(RACINE))


def run(stations, trajets, abonnes):
    profils, quartiers, scores, figure = analyse_stations(stations.copy(), trajets)

    critique = profils["interventions_moy"].idxmax()
    autres = profils.drop(index=critique)
    nb_gares = int(quartiers.loc[critique].get("gare", 0))
    sil = ", ".join(f"k={k} : {v:.2f}" for k, v in scores["silhouette"].items())
    inertie = ", ".join(f"k={k} : {v:.0f}" for k, v in scores["inertie"].items())
    description = " ; ".join(
        f"cluster {c} : {int(p.nb_stations)} stations, capacité {p.capacite_moy}, "
        f"altitude {p.altitude_moy} m, {p.interventions_moy} interventions/mois"
        for c, p in profils.iterrows()
    )

    return {
        "question": "Q7",
        "chiffre_cle": (
            f"{K_RETENU} types de stations. Groupe critique de "
            f"{int(profils.loc[critique, 'nb_stations'])} stations (dont {nb_gares} gares) "
            f"avec en moyenne {profils.loc[critique, 'interventions_moy']} interventions par mois, "
            f"contre {autres['interventions_moy'].min()} à {autres['interventions_moy'].max()} "
            "pour les deux autres groupes."
        ),
        "methode": (
            "K-Means sur trois variables d'exploitation standardisées (capacité, altitude, "
            "interventions par mois), puis description de chaque groupe par ses flux du matin "
            f"(features.py) et son type de quartier. k = {K_RETENU} retenu."
        ),
        "verification": (
            f"Silhouette : {sil}. Inertie : {inertie}. Profils : {description}."
        ),
        "decision": "Retenir cette typologie en 3 profils de stations (saturées en gare, grandes stations en plaine, stations en altitude) comme base opérationnelle pour différencier les politiques de rééquilibrage en Q8.",
        "gain": "Fin du traitement uniforme des 140 stations : visibilité claire sur le groupe critique qui concentre la majorité des interventions mensuelles et ciblage précis des besoins par profil.",
        "tables": {"profils": profils, "quartiers": quartiers, "scores_par_k": scores},
        "figures": [figure],
    }


if __name__ == "__main__":
    # Lancement direct, depuis la racine du projet : python src/q7_typologie_stations.py
    for cle, valeur in run(*get_prepared_dataset()).items():
        print(f"{cle.upper()} :\n  {valeur}\n")
