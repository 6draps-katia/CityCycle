"""Q9 - Où ouvrir des stations ? Y a-t-il des zones que le réseau ignore ?

Ce que les données permettent (et ne permettent pas)
  * Les trajets ne contiennent QUE des stations de départ et d'arrivée : on ne
    voit jamais où quelqu'un voulait aller sans station. La demande non servie
    est donc invisible directement.
  * Piste du sujet : comparer `distance_km` à la distance entre stations. Contrôle
    fait ci-dessous : l'écart médian est de 0,07 % (max 3,7 %, arrondis sur trajets très courts) : `distance_km` est calculée depuis les
    coordonnées des stations, elle ne révèle aucun détour -> piste sans signal.

Méthode retenue (cours : clustering de densité DBSCAN + analyse spatiale)
  1. DBSCAN sur les coordonnées des stations -> zones denses du réseau ;
  2. matrice de flux zone -> zone ;
  3. corridors : nombre de trajets dont le segment départ-arrivée passe à moins
     de 300 m d'un point de la grille, en ne gardant que les points à >= 1 km de
     toute station (= trafic qui traverse un trou du maillage) ;
  4. saturation : mouvements (départs + arrivées) par place de capacité.

Lancer depuis la racine du projet :  python3 src/q9_carte_flux.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from scipy.stats import spearmanr
from sklearn.cluster import DBSCAN

try:  # importé par run_analysis.py (package src)
    from .data_loader import get_prepared_dataset
    from .features import preparer_trajets
except ImportError:  # lancé directement : python3 src/q9_carte_flux.py
    from data_loader import get_prepared_dataset
    from features import preparer_trajets

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "outputs"
FIG = SORTIE / "figures"

SEUIL_TROU_KM = 1.0      # un point est "hors réseau" si la station la plus proche est à >= 1 km
RAYON_CORRIDOR_KM = 0.3
PAS_GRILLE_KM = 0.25
SEP_CANDIDATS_KM = 1.5


def distance_segment_point(p, a, b):
    ab = b - a
    L = (ab ** 2).sum(1)
    u = np.clip(((p - a) * ab).sum(1) / np.where(L == 0, 1, L), 0, 1)
    return np.hypot(*(p - (a + u[:, None] * ab)).T)


def analyse(df_stations, df_trajets):
    FIG.mkdir(parents=True, exist_ok=True)
    t = preparer_trajets(df_trajets)
    s = df_stations.set_index("station_id").copy()
    xy = s[["longitude_km", "latitude_km"]].values

    # --- contrôle de la piste "distance parcourue vs distance entre stations"
    a = s.loc[t.station_depart, ["longitude_km", "latitude_km"]].values
    b = s.loc[t.station_arrivee, ["longitude_km", "latitude_km"]].values
    eucl = np.hypot(*(a - b).T)
    # les boucles (départ = arrivée) ont une distance nulle : on les écarte du rapport
    ecart = (t.distance_km.values[eucl > 0] / eucl[eucl > 0] - 1)
    print("Contrôle distance_km / distance entre stations : écart max %.1f %%, médian %.2f %%"
          % (100 * np.abs(ecart).max(), 100 * np.median(np.abs(ecart))))

    # --- 1. zones denses
    s["zone"] = DBSCAN(eps=0.9, min_samples=4).fit_predict(xy)
    s["dep"] = t.station_depart.value_counts().reindex(s.index).fillna(0)
    s["arr"] = t.station_arrivee.value_counts().reindex(s.index).fillna(0)
    s["mouvements"] = s.dep + s.arr
    s["mvt_par_place"] = s.mouvements / s.capacite
    zone = s.zone
    nom = {z: ("isolées" if z == -1 else "zone %d" % z) for z in zone.unique()}
    t["zd"], t["za"] = t.station_depart.map(zone), t.station_arrivee.map(zone)
    flux_zone = pd.crosstab(t.zd.map(nom), t.za.map(nom))
    resume = s.groupby(zone.map(nom)).agg(
        stations=("capacite", "size"), x=("longitude_km", "mean"), y=("latitude_km", "mean"),
        places=("capacite", "sum"), mouvements=("mouvements", "sum"))
    resume["mvt_par_place"] = (resume.mouvements / resume.places).round(2)
    print("\n", resume.round(2).to_string())
    print("\nFlux zone (départ, en lignes) -> zone (arrivée, en colonnes) :\n", flux_zone.to_string())
    inter = (t.zd != t.za)
    print("\nTrajets entre zones différentes : %.0f %% (distance médiane %.1f km) ; au sein d'une zone : %.1f km"
          % (100 * inter.mean(), t.distance_km[inter].median(), t.distance_km[~inter].median()))
    resume.to_csv(SORTIE / "q9_zones.csv")

    # --- 2. corridors à travers les trous du maillage
    xs = np.arange(0, 10.01, PAS_GRILLE_KM)
    ys = np.arange(0.5, 10.01, PAS_GRILLE_KM)
    G = np.array([(x, y) for x in xs for y in ys])
    nn = cdist(G, xy).min(1)
    cnt = np.array([(distance_segment_point(g, a, b) < RAYON_CORRIDOR_KM).sum() for g in G])
    grille = pd.DataFrame(G, columns=["x_km", "y_km"]).assign(dist_station_km=nn, trajets_traversants=cnt)
    trous = grille[grille.dist_station_km >= SEUIL_TROU_KM].sort_values("trajets_traversants", ascending=False)

    cand = []
    for _, r in trous.iterrows():
        if r.trajets_traversants < 10:
            break
        if all(np.hypot(r.x_km - c.x_km, r.y_km - c.y_km) >= SEP_CANDIDATS_KM for c in cand):
            cand.append(r)
        if len(cand) == 5:
            break
    cand = pd.DataFrame(cand).reset_index(drop=True)
    cand.index = ["C%d" % (i + 1) for i in cand.index]
    cand.round(2).to_csv(SORTIE / "q9_sites_candidats.csv")
    print("\nSites candidats (traversés par >= 10 trajets, station la plus proche >= 1 km) :\n",
          cand.round(2).to_string())
    ref = grille[grille.dist_station_km < 0.5].trajets_traversants.mean()
    # repère : 90e centile du trafic traversant des points déjà desservis (< 500 m d'une station)
    ref_p90 = grille[grille.dist_station_km < 0.5].trajets_traversants.quantile(0.9)
    print("Pour comparaison : trafic traversant moyen d'un point à <500 m d'une station : %.0f trajets" % ref)

    # --- 3. saturation
    r_cap = spearmanr(s.capacite, s.mouvements)[0]
    print("\nSpearman capacité vs mouvements : %+.2f" % r_cap)
    sat = s.sort_values("mvt_par_place", ascending=False).head(8)[
        ["type_quartier", "capacite", "mouvements", "mvt_par_place", "longitude_km", "latitude_km"]]
    print("Stations les plus sollicitées par place :\n", sat.round(2).to_string())
    sat.to_csv(SORTIE / "q9_stations_saturees.csv")
    iso = s[s.zone == -1]
    print("\nMouvements/place : stations isolées %.2f vs réseau %.2f"
          % (iso.mouvements.sum() / iso.capacite.sum(), s.mouvements.sum() / s.capacite.sum()))

    # --- carte
    fig, axes = plt.subplots(1, 2, figsize=(15, 7.2))
    ax = axes[0]
    for (_, tr), x0, x1 in zip(t.iterrows(), a, b):
        ax.plot([x0[0], x1[0]], [x0[1], x1[1]], color="#7a8aa3", alpha=0.07, lw=0.8, zorder=1)
    solde = s.arr - s.dep
    sc = ax.scatter(s.longitude_km, s.latitude_km, s=20 + 14 * s.mouvements, c=solde, cmap="RdBu",
                    vmin=-8, vmax=8, edgecolor="k", lw=0.4, zorder=3)
    fig.colorbar(sc, ax=ax, shrink=0.7, label="solde (arrivées - départs)")
    for z, r in resume.iterrows():
        ax.annotate(z, (r.x, r.y + (1.9 if z != "isolées" else 1.6)), ha="center", fontsize=9, weight="bold",
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85), zorder=6)
    ax.set_title("Départs et arrivées : taille = mouvements, couleur = solde\ntraits = trajets (départ -> arrivée)", fontsize=10)
    ax.set_xlabel("x (km)"); ax.set_ylabel("y (km)"); ax.set_aspect("equal")

    ax = axes[1]
    sub = grille[grille.dist_station_km >= SEUIL_TROU_KM]
    sc2 = ax.scatter(sub.x_km, sub.y_km, c=sub.trajets_traversants, cmap="YlOrRd", s=60, marker="s", vmin=0, vmax=45)
    fig.colorbar(sc2, ax=ax, shrink=0.7, label="trajets traversant le point (<300 m)")
    ax.scatter(s.longitude_km, s.latitude_km, s=10, color="#2b4a7a", label="stations existantes")
    ax.scatter(cand.x_km, cand.y_km, s=240, marker="*", color="limegreen", edgecolor="k", zorder=5, label="sites candidats")
    for n, r in cand.iterrows():
        ax.annotate(n, (r.x_km, r.y_km), xytext=(7, 7), textcoords="offset points", weight="bold")
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title("Trous du maillage (station la plus proche >= 1 km)\ncouleur = trafic inter-stations qui les traverse", fontsize=10)
    ax.set_xlabel("x (km)"); ax.set_ylabel("y (km)"); ax.set_aspect("equal")
    ax.set_xlim(axes[0].get_xlim()); ax.set_ylim(axes[0].get_ylim())
    fig.tight_layout()
    fig.savefig(FIG / "q9_carte.png", dpi=150)
    plt.close(fig)

    return {
        "ecart_median": 100 * np.median(np.abs(ecart)), "n_zones": int((resume.index != "isolées").sum()),
        "part_inter": 100 * inter.mean(), "candidats": cand, "ref_traversant": ref, "ref_p90": ref_p90,
        "mvt_iso": iso.mouvements.sum() / iso.capacite.sum(),
        "mvt_reseau": s.mouvements.sum() / s.capacite.sum(), "r_cap": r_cap,
        "n_isolees": int((s.zone == -1).sum()), "top_sollicitees": list(sat.index[:3]),
    }


def run(stations, trajets, abonnes):
    r = analyse(stations, trajets)
    cand, ref = r["candidats"], r["ref_traversant"]
    if len(cand):
        meilleur = cand.iloc[0]
        detail_cand = (
            f"{len(cand)} sites candidats ; le meilleur ({cand.index[0]}, x = {meilleur.x_km:.2f} km, "
            f"y = {meilleur.y_km:.2f} km) est traversé par {int(meilleur.trajets_traversants)} trajets, "
            f"contre {ref:.0f} en moyenne pour un point à moins de 500 m d'une station existante "
            f"(90e centile : {r['ref_p90']:.0f})"
        )
        # Un site n'est retenu que s'il dépasse 90 % des points déjà desservis
        exceptionnel = meilleur.trajets_traversants > r["ref_p90"]
    else:
        detail_cand, exceptionnel = "aucun site candidat traversé par au moins 10 trajets", False
    conclusion = (
        "Le meilleur site est plus traversé que 90 % des zones déjà desservies : "
        "piste à creuser avant d'ouvrir."
        if exceptionnel else
        "Même le meilleur site n'est pas plus traversé qu'une zone déjà desservie : "
        "les données ne montrent pas de zone ignorée par le réseau."
    )
    return {
        "question": "Q9",
        "chiffre_cle": f"{detail_cand}. {conclusion}",
        "methode": (
            f"DBSCAN sur les coordonnées des stations ({r['n_zones']} zones denses, "
            f"{r['n_isolees']} stations isolées), matrice de flux zone -> zone, trafic des segments "
            f"départ-arrivée passant à moins de {RAYON_CORRIDOR_KM * 1000:.0f} m des points de grille "
            f"situés à au moins {SEUIL_TROU_KM:.0f} km de toute station, et mouvements par place."
        ),
        "verification": (
            f"distance_km comparée à la distance entre stations : écart médian {r['ecart_median']:.2f} %, "
            "donc aucun détour détectable. Mouvements par place : stations isolées "
            f"{r['mvt_iso']:.2f} contre {r['mvt_reseau']:.2f} pour le réseau. Limite : un trajet tracé "
            "en ligne droite qui passe près d'un point ne prouve pas que des usagers veulent s'y arrêter."
        ),
        "decision": (
            "Ne pas ouvrir de station : les données ne montrent pas de zone ignorée par le réseau. "
            f"Piste : la capacité ne suit pas la demande (corrélation {r['r_cap']:+.2f}) ; les stations "
            f"les plus sollicitées par place ({', '.join(r['top_sollicitees'])}) sont de petites "
            "stations, à vérifier sur place avant de les agrandir."
            if not exceptionnel else
            f"Étudier en priorité l'ouverture d'une station au site {cand.index[0]}, "
            "à valider par une enquête ou un comptage sur place."
        ),
        "gain": (
            "Sans objet : aucune ouverture n'est décidée."
            if not exceptionnel else
            "Sans objet tant que le site n'est pas validé sur place."
        ),
        "figures": ["outputs/figures/q9_carte.png"],
    }


if __name__ == "__main__":
    for cle, valeur in run(*get_prepared_dataset()).items():
        print(f"{cle.upper()} :\n  {valeur}\n")
