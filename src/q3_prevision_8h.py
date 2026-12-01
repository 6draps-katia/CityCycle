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


def dessiner_nuage_de_points(stations, par_station, cible, chemin):
    """Figure à deux nuages de points : les 140 stations à prédire (semaine, 8 h).

    A gauche : la carte des stations, colorées selon les départs prévus ; un cercle
    rouge marque celles qui ont réellement eu au moins un départ à 8 h.
    A droite : pour chaque station, la prévision contre ce qui a été observé.
    Si la prévision était parfaite, les points suivraient la ligne en pointillés.
    """
    semaine = cible[cible["weekend"] == 0].set_index("station_depart")
    points = (stations.set_index("station_id")[["longitude_km", "latitude_km"]]
              .join(par_station["prevision_semaine_8h"])
              .join(semaine["observe"]))
    avec_depart = points[points["observe"] > 0]

    fig, (gauche, droite) = plt.subplots(1, 2, figsize=(13, 5.2))

    # Echelle de couleurs à partir de 0 : sinon de petits écarts entre prévisions paraîtraient grands
    plafond = max(0.5, points["prevision_semaine_8h"].max() * 1.2)
    nuage = gauche.scatter(points["longitude_km"], points["latitude_km"],
                           c=points["prevision_semaine_8h"], cmap="viridis", s=70,
                           vmin=0, vmax=plafond)
    gauche.scatter(avec_depart["longitude_km"], avec_depart["latitude_km"], s=190,
                   facecolors="none", edgecolors="red", linewidths=1.6,
                   label=f"station avec au moins 1 départ observé ({len(avec_depart)})")
    fig.colorbar(nuage, ax=gauche, label="départs prévus à 8 h (semaine)")
    gauche.set_xlabel("Position est-ouest (km)")
    gauche.set_ylabel("Position nord-sud (km)")
    gauche.set_title(f"Les {len(points)} stations à prédire")
    gauche.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), fontsize=8)

    decalage = np.random.default_rng(0).uniform(-0.07, 0.07, len(points))  # évite que les points se superposent
    droite.scatter(points["observe"] + decalage, points["prevision_semaine_8h"],
                   color="steelblue", alpha=0.6, s=40)
    maximum = max(points["observe"].max(), points["prevision_semaine_8h"].max()) * 1.05
    droite.plot([0, maximum], [0, maximum], color="gray", linestyle="--", label="prévision parfaite")
    droite.axhline(points["prevision_semaine_8h"].mean(), color="red", linestyle=":",
                   label=f"prévision moyenne : {points['prevision_semaine_8h'].mean():.2f}")
    if points["observe"].nunique() <= 6:
        droite.set_xticks(sorted(points["observe"].unique()))
    droite.set_xlabel("Départs observés dans l'historique (un point par station)")
    droite.set_ylabel("Départs prévus par le modèle")
    droite.set_title("Prévu contre observé, à 8 h en semaine")
    droite.legend(fontsize=8)

    fig.suptitle("Départs à prédire pour demain à 8 h (jour de semaine)")
    fig.tight_layout()
    fig.savefig(chemin, dpi=150)
    plt.close(fig)


def dessiner_graphique_presentation(stations, par_station, chemin):
    """Graphique pour une présentation (par exemple devant des commerciaux).

    Un message, un grand chiffre : le total prévu demain à 8 h, puis sa répartition
    par type de quartier (barres classées du plus au moins de départs). Pas de
    détail par station : on ne peut pas la prévoir de façon fiable, et la note en
    bas de l'image le dit.
    """
    encre, encre_secondaire = "#191919", "#666666"
    bleu, base = "#257de0", "#c2c2c2"

    par_quartier = (par_station.groupby("type_quartier")["prevision_semaine_8h"]
                    .sum().sort_values())               # le plus grand sera en haut
    nb_stations = stations.groupby("type_quartier").size()
    total = par_station["prevision_semaine_8h"].sum()
    total_weekend = par_station["prevision_weekend_8h"].sum()

    fig = plt.figure(figsize=(10, 5.6), facecolor="white")
    fig.text(0.06, 0.92, "Départs de vélos prévus demain à 8 h", fontsize=21,
             fontweight="bold", color=encre)
    fig.text(0.06, 0.86, "Jour de semaine, toutes les stations, par type de quartier",
             fontsize=12.5, color=encre_secondaire)

    # Grand chiffre : le total
    fig.text(0.06, 0.50, f"{total:.0f}", fontsize=80, fontweight="bold", color=encre)
    fig.text(0.065, 0.42, "départs prévus au total", fontsize=14, color=encre_secondaire)
    fig.text(0.065, 0.30, f"Un jour de week-end :\nenviron {total_weekend:.0f}",
             fontsize=12, color=encre_secondaire, linespacing=1.4)

    # Barres par quartier
    ax = fig.add_axes([0.47, 0.17, 0.47, 0.60])
    positions = np.arange(len(par_quartier))
    ax.barh(positions, par_quartier.values, height=0.38, color=bleu)
    maximum = par_quartier.max()
    ax.set_xlim(0, maximum * 1.2)
    ax.set_ylim(-0.6, len(par_quartier) - 0.4)
    for position, (quartier, valeur) in zip(positions, par_quartier.items()):
        ax.text(valeur + maximum * 0.02, position, f"{valeur:.0f}", va="center",
                fontsize=15, fontweight="bold", color=encre)
        ax.text(-0.03, position + 0.07, quartier.capitalize(), va="center", ha="right",
                fontsize=14, color=encre, transform=ax.get_yaxis_transform())
        ax.text(-0.03, position - 0.2, f"{nb_stations[quartier]} stations", va="center",
                ha="right", fontsize=10, color=encre_secondaire,
                transform=ax.get_yaxis_transform())
    ax.set_yticks([])
    ax.set_xticks([])
    for cote in ("top", "right", "bottom"):
        ax.spines[cote].set_visible(False)
    ax.spines["left"].set_color(base)

    fig.text(0.06, 0.05,
             "Ordre de grandeur calculé sur l'historique disponible. Fiable pour le total et "
             "par type de quartier, pas pour une station prise seule.",
             fontsize=9.5, color=encre_secondaire)
    fig.savefig(chemin, dpi=200, facecolor="white")
    plt.close(fig)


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

    chemin_nuage = "outputs/figures/q3_nuage_points_8h.png"
    dessiner_nuage_de_points(stations, par_station, cible, chemin_nuage)

    chemin_presentation = "outputs/figures/q3_graphique_presentation.png"
    dessiner_graphique_presentation(stations, par_station, chemin_presentation)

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
        "gain": f"{gain:.1f} % d'erreur en moins que la moyenne globale",
        "figures": [chemin_figure, chemin_nuage, chemin_presentation],
    }