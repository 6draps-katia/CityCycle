"""Q3 - Combien de départs par station demain à 8 h ?

Méthode vue en cours : k plus proches voisins (k-NN), utilisée en régression.
Chaque ligne de la table (une station, une heure, une période semaine/week-end)
est un point placé selon ses variables ; son étiquette est son nombre de départs.
Pour prévoir une ligne, on prend ses k voisins les plus proches et on fait la
moyenne de leurs départs.

Pourquoi la moyenne et pas le vote ? Presque toutes les lignes ont 0 départ :
un vote répondrait 0 presque partout et on perdrait l'information « cette
station est plus active que celle-là ».

Pourquoi la fenêtre 7 h - 9 h ? Il y a trop peu de départs à 8 h seul (61) pour
que k-NN soit stable. Les heures voisines ont le même profil (même pointe du
matin) : on triple les exemples. Le test avec 8 h seul donne une erreur un peu
plus grande pour chaque valeur de k.

Contrat du projet : run(stations, trajets, abonnes) renvoie un dictionnaire
avec les clés question, chiffre_cle, methode, verification, decision, gain,
figures.
"""

import os

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.neighbors import KNeighborsRegressor
from sklearn.preprocessing import StandardScaler

HEURES_FENETRE = [7, 8, 9]
HEURE_CIBLE = 8
VALEURS_DE_K = [5, 10, 15, 20, 30, 40, 80]

# L'historique n'a pas de dates : les départs sont cumulés sur un nombre de jours
# inconnu. 1 = chiffres tels quels (unité de l'historique). A CONFIRMER : si
# l'historique couvre N semaines, mettre NB_JOURS_SEMAINE = 5 * N et
# NB_JOURS_WEEKEND = 2 * N pour obtenir une prévision « pour un jour ».
NB_JOURS_SEMAINE = 1
NB_JOURS_WEEKEND = 1


def construire_table(stations, trajets):
    """Une ligne par (station, heure, période) avec son nombre de départs (0 inclus)."""
    fenetre = trajets[trajets["heure"].isin(HEURES_FENETRE)].copy()
    fenetre["periode"] = np.where(fenetre["jour"].isin(["sam", "dim"]), "weekend", "semaine")
    comptes = fenetre.groupby(["station_depart", "heure", "periode"]).size()
    toutes = pd.MultiIndex.from_product(
        [stations["station_id"], HEURES_FENETRE, ["semaine", "weekend"]],
        names=["station_depart", "heure", "periode"],
    )
    return comptes.reindex(toutes, fill_value=0).reset_index(name="departs")


def preparer_variables(table, stations):
    """Variables numériques (quartier en 0/1, capacité, heure, week-end), à la même échelle."""
    t = table.merge(
        stations[["station_id", "type_quartier", "capacite"]],
        left_on="station_depart",
        right_on="station_id",
    )
    t["weekend"] = (t["periode"] == "weekend").astype(int)
    variables = pd.get_dummies(t[["type_quartier"]], dtype=float)
    variables["capacite"] = t["capacite"]
    variables["heure"] = t["heure"]
    variables["weekend"] = t["weekend"]
    return t, variables, StandardScaler().fit_transform(variables)


def erreurs_un_contre_tous(Xs, y, lignes, k):
    """Leave-one-out : chaque ligne testée est retirée, puis prédite par les autres."""
    erreurs = []
    for i in lignes:
        autres = np.delete(np.arange(len(y)), i)
        modele = KNeighborsRegressor(n_neighbors=k).fit(Xs[autres], y[autres])
        erreurs.append(modele.predict(Xs[[i]])[0] - y[i])
    return np.array(erreurs)


def rmse(erreurs):
    return float(np.sqrt(np.mean(np.square(erreurs))))


def run(stations, trajets, abonnes):
    table = construire_table(stations, trajets)
    t, variables, Xs = preparer_variables(table, stations)
    y = t["departs"].values
    weekend = t["weekend"].values
    lignes_8h = np.where(t["heure"] == HEURE_CIBLE)[0]

    # Choix de k par leave-one-out sur les lignes de 8 h
    rmse_par_k = {k: rmse(erreurs_un_contre_tous(Xs, y, lignes_8h, k)) for k in VALEURS_DE_K}
    k_final = min(rmse_par_k, key=rmse_par_k.get)
    rmse_knn = rmse_par_k[k_final]

    # Références à battre
    rmse_zero = rmse(-y[lignes_8h])
    rmse_global = rmse([(y.sum() - y[i]) / (len(y) - 1) - y[i] for i in lignes_8h])
    erreurs_periode = []
    for i in lignes_8h:
        meme_periode = weekend == weekend[i]
        meme_periode[i] = False
        erreurs_periode.append(y[meme_periode].mean() - y[i])
    rmse_periode = rmse(erreurs_periode)
    # Gain mesuré contre la meilleure référence (la moyenne par période), pas la plus faible
    gain = 100 * (rmse_periode - rmse_knn) / rmse_periode

    # Prévision finale : modèle appris sur toutes les lignes
    modele = KNeighborsRegressor(n_neighbors=k_final).fit(Xs, y)
    cible = t[t["heure"] == HEURE_CIBLE].copy()
    jours = np.where(cible["weekend"] == 1, NB_JOURS_WEEKEND, NB_JOURS_SEMAINE)
    cible["prevision"] = modele.predict(Xs[cible.index]) / jours
    cible["observe"] = cible["departs"] / jours

    par_station = cible.pivot(index="station_depart", columns="periode", values="prevision")
    par_station.columns = ["prevision_semaine_8h", "prevision_weekend_8h"]
    par_station = par_station.join(stations.set_index("station_id")["type_quartier"])

    total_semaine = par_station["prevision_semaine_8h"].sum()
    total_weekend = par_station["prevision_weekend_8h"].sum()
    observe_semaine = cible.loc[cible["weekend"] == 0, "observe"].sum()
    n_stations = len(par_station)

    # Sorties : tableau et graphique
    os.makedirs("outputs/tables", exist_ok=True)
    os.makedirs("outputs/figures", exist_ok=True)
    par_station.round(3).to_csv("outputs/tables/q3_previsions_8h.csv", index_label="station_id")

    par_quartier = par_station.groupby("type_quartier")[
        ["prevision_semaine_8h", "prevision_weekend_8h"]
    ].mean()
    x = np.arange(len(par_quartier))
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(x - 0.2, par_quartier["prevision_semaine_8h"], width=0.4,
           color="steelblue", label="jour de semaine")
    ax.bar(x + 0.2, par_quartier["prevision_weekend_8h"], width=0.4,
           color="lightgray", label="week-end")
    ax.axhline(par_station["prevision_semaine_8h"].mean(), color="red", linestyle="--",
               label="moyenne des stations (semaine)")
    ax.set_xticks(x)
    ax.set_xticklabels(par_quartier.index)
    ax.set_xlabel("Type de quartier")
    ax.set_ylabel("Départs prévus par station à 8 h")
    ax.set_title("Prévision de départs par station à 8 h, selon le quartier")
    ax.legend()
    fig.tight_layout()
    chemin_figure = "outputs/figures/q3_previsions_8h.png"
    fig.savefig(chemin_figure, dpi=150)
    plt.close(fig)

    n_fenetre = int(table["departs"].sum())
    n_8h = int(table.loc[table["heure"] == HEURE_CIBLE, "departs"].sum())

    if rmse_knn < rmse_periode:
        comparaison = "k-NN fait aussi mieux que la simple moyenne par période"
    else:
        comparaison = "k-NN ne fait pas mieux que la simple moyenne par période"

    return {
        "question": "Q3 - Combien de départs par station demain à 8 h ?",
        "chiffre_cle": (
            f"Demain à 8 h, environ {total_semaine:.0f} départs en semaine sur {n_stations} "
            f"stations (≈ {total_semaine / n_stations:.2f} par station) et environ "
            f"{total_weekend:.0f} le week-end (unité de l'historique)"
        ),
        "methode": (
            f"k plus proches voisins en régression (k = {k_final}, choisi par leave-one-out) ; "
            f"variables : quartier, capacité, heure, week-end, mises à la même échelle ; "
            f"fenêtre 7 h-9 h pour avoir {n_fenetre} départs au lieu de {n_8h} à 8 h seul"
        ),
        "verification": (
            f"RMSE leave-one-out sur les {len(lignes_8h)} lignes de 8 h : k-NN {rmse_knn:.3f} ; "
            f"toujours 0 : {rmse_zero:.3f} ; moyenne globale : {rmse_global:.3f} ; "
            f"moyenne par période : {rmse_periode:.3f}. Total prévu en semaine "
            f"{total_semaine:.1f} contre {observe_semaine:.0f} observés (k-NN lisse les prévisions)"
        ),
        "decision": (
            f"Prévision utilisable pour le total et par quartier, pas pour une station isolée "
            f"(≈ {total_semaine / n_stations:.2f} départ par station, et {comparaison}) : "
            f"seul l'écart semaine/week-end est net"
        ),
        "gain": (
            f"{gain:+.1f} % d'erreur par rapport à la moyenne par période, la meilleure "
            "référence simple (positif = k-NN meilleur)"
        ),
        "figures": [chemin_figure],
    }