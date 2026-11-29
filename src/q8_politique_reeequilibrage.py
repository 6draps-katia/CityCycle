import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from data_loader import get_prepared_dataset
from features import flux_station_heure, profil_stations
from pathlib import Path

def politique_req():
    # Chargement des données nettoyées (stations et trajets)
    df_stations, df_trajets, _ = get_prepared_dataset()

    #Identification des types de stations
    cols = ["capacite", "altitude_m", "interventions_mois"]
    X = StandardScaler().fit_transform(df_stations[cols])
    df_stations["cluster"] = KMeans(n_clusters=3, n_init=10, random_state=42).fit_predict(X)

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

    # Association dynamique de la politique de rééquilibrage à chaque type (sans numéro en dur)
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
            politiques[c] = "Priorité haute dès 7h"
        elif c == cluster_regulation:
            politiques[c] = "Régulation standard en journée"
        else:
            politiques[c] = "Passage sur seuil (pas à 7h)"

    stations["politique"] = stations["cluster"].map(politiques)

    # Affichage du tableau de décision par type
    noms_clusters = {
        0: "Stations en altitude",
        1: "Grandes stations en plaine",
        2: "Stations saturées (gares)",
    }

    stations["type_station"] = stations["cluster"].map(noms_clusters)

    print("Politique de rééquilibrage par type")
    tableau = (
        stations.groupby(["type_station", "politique"])
        .agg(
            nb_stations=("station_id", "count"),
            interventions_moy=("interventions_mois", "mean"),
            interventions_tot=("interventions_mois", "sum"),
            departs_matin=("departs_matin", "mean"),
            arrivees_matin=("arrivees_matin", "mean"),
            solde_matin=("solde_matin", "mean"),
        )
        .round(1)
    )
    print(tableau.to_string())

    #solde par cluster
    solde_par_cluster = stations.groupby("cluster")["solde_matin"].mean()
    couleurs_barres = ["#d9534f" if v < 0 else "#2e9e6b" for v in solde_par_cluster]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(solde_par_cluster.index.astype(str), solde_par_cluster.values, color=couleurs_barres)
    ax.axhline(0, color="black", linewidth=1)
    ax.set_title("Solde moyen du matin (arrivées - départs) par cluster", fontweight="bold")
    ax.set_xlabel("Cluster")
    ax.set_ylabel("Solde moyen (arrivées - départs)")
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    Path("outputs/figures").mkdir(parents=True, exist_ok=True)
    plt.savefig("outputs/figures/q8_solde.png", dpi=150)
    plt.show()

    #interventions moyennes par cluster
    plt.figure(figsize=(8, 5))
    sns.barplot(data=stations, x="cluster", y="interventions_mois", hue="politique", dodge=False)
    plt.title("Interventions mensuelles moyennes par type")
    plt.xlabel("Type de station (cluster)")
    plt.ylabel("Interventions / mois")
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    Path("outputs/figures").mkdir(parents=True, exist_ok=True)
    plt.savefig("outputs/figures/q8_intrv_moy.png", dpi=150)
    plt.show()

    #départs vs arrivées le matin (6h-9h)
    flux_moy = stations.groupby("cluster")[["departs_matin", "arrivees_matin"]].mean()
    flux_moy.plot(kind="bar", figsize=(10, 5))
    plt.title("Départs vs Arrivées le matin (7h-9h)")
    plt.xlabel("Type de station (cluster)")
    plt.ylabel("Nombre moyen de trajets")
    plt.xticks(rotation=0)
    plt.legend(["Départs matin", "Arrivées matin"])
    plt.grid(axis="y", alpha=0.6)
    Path("outputs/figures").mkdir(parents=True, exist_ok=True)
    plt.savefig("outputs/figures/q8_departs_arrivees.png", dpi=150)
    plt.show()

    return stations


def run():
    return politique_req()


if __name__ == "__main__":
    politique_req()