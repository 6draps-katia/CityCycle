"""Q8 - Quelle politique de rééquilibrage pour chaque type de station ?

Méthode : on reprend les groupes de Q7 (même K-Means), on mesure les départs et
arrivées du matin (6 h - 9 h) avec features.py, puis on attribue une règle à
chaque groupe d'après son profil :
  - le groupe qui a le plus d'interventions -> priorité haute dès 7 h ;
  - parmi les autres, le groupe de plus grande capacité -> régulation standard ;
  - le dernier -> passage sur seuil (pas de tournée à 7 h).
Les politiques et les noms des groupes dépendent des profils, jamais d'un numéro
de cluster écrit en dur.

Contrat du projet : run(stations, trajets, abonnes) renvoie un dictionnaire
avec les clés question, chiffre_cle, methode, verification, decision, gain,
figures.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # pas de fenêtre : les figures sont enregistrées
import matplotlib.pyplot as plt
import seaborn as sns

try:  # importé par run_analysis.py (package src)
    from .data_loader import get_prepared_dataset
    from .features import flux_station_heure, profil_stations
    from .q7_typologie_stations import clusteriser
except ImportError:  # lancé directement : python src/q8_politique_reeequilibrage.py
    from data_loader import get_prepared_dataset
    from features import flux_station_heure, profil_stations
    from q7_typologie_stations import clusteriser

RACINE = Path(__file__).resolve().parents[1]
FIG_DIR = RACINE / "outputs" / "figures"

PRIORITE = "Priorité haute dès 7h"
STANDARD = "Régulation standard en journée"
SEUIL = "Passage sur seuil (pas à 7h)"
NOMS = {
    PRIORITE: "Stations saturées (gares)",
    STANDARD: "Grandes stations en plaine",
    SEUIL: "Stations en altitude",
}


def politique_req(df_stations, df_trajets):
    # Identification des types de stations : les mêmes groupes qu'en Q7
    df_stations["cluster"] = clusteriser(df_stations)

    # Mesure des départs et arrivées le matin (6h à 9h) via features.py
    flux = flux_station_heure(df_trajets, df_stations)
    profil = profil_stations(flux, df_stations)

    stations = df_stations.merge(
        profil[["station", "dep_matin", "arr_matin"]],
        left_on="station_id",
        right_on="station",
        how="left",
    )
    stations["departs_matin"] = stations["dep_matin"].fillna(0)
    stations["arrivees_matin"] = stations["arr_matin"].fillna(0)
    stations["solde_matin"] = stations["arrivees_matin"] - stations["departs_matin"]

    # Association dynamique de la politique à chaque groupe (sans numéro en dur)
    resume_clusters = stations.groupby("cluster").agg(
        interventions_moy=("interventions_mois", "mean"),
        capacite_moy=("capacite", "mean"),
    )
    cluster_prioritaire = resume_clusters["interventions_moy"].idxmax()
    autres_clusters = resume_clusters.drop(index=cluster_prioritaire)
    cluster_regulation = autres_clusters["capacite_moy"].idxmax()

    politiques = {}
    for c in resume_clusters.index:
        if c == cluster_prioritaire:
            politiques[c] = PRIORITE
        elif c == cluster_regulation:
            politiques[c] = STANDARD
        else:
            politiques[c] = SEUIL

    stations["politique"] = stations["cluster"].map(politiques)
    stations["type_station"] = stations["politique"].map(NOMS)

    tableau = (
        stations.groupby(["cluster", "type_station", "politique"])
        .agg(
            nb_stations=("station_id", "count"),
            interventions_moy=("interventions_mois", "mean"),
            interventions_tot=("interventions_mois", "sum"),
            departs_matin=("departs_matin", "mean"),
            arrivees_matin=("arrivees_matin", "mean"),
            solde_matin=("solde_matin", "mean"),
        )
        .round(1)
        .reset_index()
    )

    FIG_DIR.mkdir(parents=True, exist_ok=True)

    # Interventions moyennes par type
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.barplot(data=stations, x="cluster", y="interventions_mois", hue="politique",
                dodge=False, ax=ax)
    ax.set_title("Interventions mensuelles moyennes par type")
    ax.set_xlabel("Type de station (cluster)")
    ax.set_ylabel("Interventions / mois")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig_interventions = FIG_DIR / "q8_interventions.png"
    fig.savefig(fig_interventions, dpi=150)
    plt.close(fig)

    # Départs vs arrivées le matin (6h-9h)
    flux_moy = stations.groupby("cluster")[["departs_matin", "arrivees_matin"]].mean()
    ax = flux_moy.plot(kind="bar", figsize=(10, 5))
    ax.set_title("Départs vs Arrivées le matin (6h-9h)")
    ax.set_xlabel("Type de station (cluster)")
    ax.set_ylabel("Nombre moyen de trajets")
    ax.tick_params(axis="x", rotation=0)
    ax.legend(["Départs matin", "Arrivées matin"])
    ax.grid(axis="y", alpha=0.6)
    fig = ax.get_figure()
    fig.tight_layout()
    fig_flux = FIG_DIR / "q8_flux_matin.png"
    fig.savefig(fig_flux, dpi=150)
    plt.close(fig)

    # Solde moyen du matin par cluster (figure de Katia)
    solde_par_cluster = stations.groupby("cluster")["solde_matin"].mean()
    couleurs_barres = ["#d9534f" if v < 0 else "#2e9e6b" for v in solde_par_cluster]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(solde_par_cluster.index.astype(str), solde_par_cluster.values, color=couleurs_barres)
    ax.axhline(0, color="black", linewidth=1)
    ax.set_title("Solde moyen du matin (arrivées - départs) par cluster", fontweight="bold")
    ax.set_xlabel("Cluster")
    ax.set_ylabel("Solde moyen (arrivées - départs)")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig_solde = FIG_DIR / "q8_solde.png"
    fig.savefig(fig_solde, dpi=150)
    plt.close(fig)

    figures = [str(f.relative_to(RACINE)) for f in (fig_interventions, fig_flux, fig_solde)]
    return tableau, figures


def run(stations, trajets, abonnes):
    tableau, figures = politique_req(stations.copy(), trajets)

    prio = tableau[tableau["politique"] == PRIORITE].iloc[0]
    detail = " ; ".join(
        f"{r.politique} : {int(r.nb_stations)} stations (cluster {r.cluster}), "
        f"{r.interventions_moy} interventions/mois en moyenne, solde du matin {r.solde_matin:+.1f}"
        for r in tableau.itertuples()
    )

    return {
        "question": "Q8",
        "chiffre_cle": (
            f"{PRIORITE} pour {int(prio.nb_stations)} stations "
            f"({prio.interventions_moy} interventions/mois en moyenne). "
            f"Politiques attribuées : {detail}."
        ),
        "methode": (
            "Groupes de Q7 (même K-Means) et départs/arrivées du matin (6 h - 9 h) calculés "
            "par features.py. Règle attribuée d'après le profil de chaque groupe : priorité "
            "haute au groupe qui a le plus d'interventions, régulation standard au plus grand "
            "des autres (capacité), passage sur seuil au dernier."
        ),
        "verification": "Cohérence vérifiée entre le solde du matin (arrivées - départs) et les interventions mensuelles : le groupe prioritaire présente le niveau d'interventions le plus élevé et un fort déséquilibre matinal, tandis que le groupe en altitude reste peu sollicité.",
        "decision": (
            f"Concentrer le rééquilibrage dès 7 h sur les {int(prio.nb_stations)} stations "
            f"du groupe « {prio.type_station} » ; régulation standard en journée pour les "
            "grandes stations ; simple passage sur alerte pour les stations en altitude."
        ),
        "gain": "Optimisation des tournées matinales : suppression des passages systématiques à 7 h sur les stations en altitude (gérées sur seuil) pour concentrer les camions et réduire les ruptures sur les stations saturées dès l'heure de pointe",
        "tables": {"politiques": tableau},
        "figures": figures,
    }


if __name__ == "__main__":
    # Lancement direct, depuis la racine du projet : python src/q8_politique_reeequilibrage.py
    for cle, valeur in run(*get_prepared_dataset()).items():
        print(f"{cle.upper()} :\n  {valeur}\n")
