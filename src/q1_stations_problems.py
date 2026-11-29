"""Q1 - Les stations à problème sont-elles toujours les mêmes, et à quelles heures ?

Méthode (cours : statistiques descriptives + corrélation de rang + test de permutation)
  1. solde net = arrivées - départs, par station et par heure (features.py) ;
  2. on coupe les trajets en deux groupes de jours, on classe les stations par
     solde dans chaque groupe, et on mesure l'accord des deux classements par la
     corrélation de rang de Spearman (robuste aux valeurs extrêmes, pas besoin de
     normalité, adaptée à des soldes entiers très discrets) ;
  3. on compare ce rho à celui qu'on obtiendrait par pur hasard (permutation des
     étiquettes de jours) : sans cette référence, un rho de 0,1 ne veut rien dire ;
  4. on teste aussi, station par station, si le déséquilibre dépasse le hasard
     (z binomial, seuil corrigé pour 140 tests).

Lancer depuis la racine du projet :  python3 src/q1_stations_problems.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from data_loader import get_prepared_dataset
from features import flux_station_heure, preparer_trajets

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "outputs"
FIG = SORTIE / "figures"
rng = np.random.default_rng(42)

TRANCHES = {
    "journée entière": (0, 23),
    "matin 6-9 h": (6, 9),       # mêmes bornes que features.profil_stations
    "journée 10-15 h": (10, 15),
    "soir 16-19 h": (16, 19),
}
SEMAINE = ["lun", "mar", "mer", "jeu", "ven"]
SPLITS = {
    "semaine vs week-end": (SEMAINE, ["sam", "dim"]),
    "lun-mer-ven vs mar-jeu": (["lun", "mer", "ven"], ["mar", "jeu"]),
}


def solde_par_station(trajets, stations):
    a = trajets.groupby("station_arrivee").size().reindex(stations).fillna(0)
    d = trajets.groupby("station_depart").size().reindex(stations).fillna(0)
    return a - d


def stabilite(trajets, stations, n_perm=500):
    lignes = []
    for nom_split, (ga, gb) in SPLITS.items():
        for nom_tr, (h0, h1) in TRANCHES.items():
            t = trajets[trajets.heure.between(h0, h1) & trajets.jour.isin(ga + gb)]
            est_a = t.jour.isin(ga).values
            rho = spearmanr(solde_par_station(t[est_a], stations),
                            solde_par_station(t[~est_a], stations))[0]
            nuls = []
            for _ in range(n_perm):
                p = rng.permutation(est_a)
                nuls.append(spearmanr(solde_par_station(t[p], stations),
                                      solde_par_station(t[~p], stations))[0])
            lignes.append({
                "groupes": nom_split, "tranche": nom_tr, "n_trajets": len(t),
                "rho": round(rho, 3), "rho_hasard_moyen": round(float(np.mean(nuls)), 3),
                "rho_hasard_p95": round(float(np.percentile(nuls, 95)), 3),
                "p_permutation": round(float((np.array(nuls) >= rho).mean()), 3),
            })
    return pd.DataFrame(lignes)


def desequilibre_station(trajets, stations):
    a = trajets.groupby("station_arrivee").size().reindex(stations).fillna(0)
    d = trajets.groupby("station_depart").size().reindex(stations).fillna(0)
    n = a + d
    df = pd.DataFrame({"station": stations, "departs": d.values, "arrivees": a.values,
                       "solde": (a - d).values})
    df["z"] = df.solde / np.sqrt(n.replace(0, np.nan).values)
    return df


def figure_heatmap(flux, desq, trajets):
    top = desq.reindex(desq.solde.abs().sort_values(ascending=False).index).head(25)
    top = top.sort_values("solde")
    heures = list(range(5, 24))
    M = (flux[flux.station.isin(top.station)]
         .pivot(index="station", columns="heure", values="solde")
         .reindex(index=top.station, columns=heures))
    fig, (ax, ax2) = plt.subplots(
        2, 1, figsize=(11, 11), gridspec_kw={"height_ratios": [4, 1.3]}, sharex=False)
    lim = max(2, np.abs(M.values).max())
    im = ax.imshow(M.values, cmap="RdBu", vmin=-lim, vmax=lim, aspect="auto")
    ax.set_xticks(range(len(heures)), heures)
    ax.set_yticks(range(len(M)), [f"{s}  (total {int(v):+d})" for s, v in zip(top.station, top.solde)])
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M.values[i, j]
            if v != 0:
                ax.text(j, i, f"{int(v):+d}", ha="center", va="center", fontsize=7,
                        color="white" if abs(v) >= 2 else "black")
    ax.set_title("Q1 - Solde net (arrivées - départs) des 25 stations les plus déséquilibrées, par heure\n"
                 "rouge = se vide (plus de départs)   bleu = se remplit (plus d'arrivées)", fontsize=11)
    ax.set_xlabel("heure de la journée")
    fig.colorbar(im, ax=ax, label="solde (vélos)", shrink=0.6, pad=0.01)
    par_h = trajets.groupby("heure").size().reindex(range(5, 24), fill_value=0)
    ax2.bar(range(len(par_h)), par_h.values, color="#4c6a92")
    ax2.set_xticks(range(len(par_h)), par_h.index)
    ax2.set_ylabel("trajets")
    ax2.set_title("Quand le réseau est sollicité : pointes 7-9 h et 15-18 h", fontsize=10)
    ax2.set_xlabel("heure de départ")
    fig.tight_layout()
    fig.savefig(FIG / "q1_heatmap_solde.png", dpi=150)
    plt.close(fig)


def figure_stabilite(trajets, stations):
    a = solde_par_station(trajets[trajets.jour.isin(SEMAINE)], stations)
    b = solde_par_station(trajets[trajets.jour.isin(["sam", "dim"])], stations)
    rho = spearmanr(a, b)[0]
    fig, ax = plt.subplots(figsize=(6, 5.5))
    jit = lambda x: x + rng.uniform(-0.18, 0.18, len(x))
    ax.scatter(jit(a.values), jit(b.values), s=18, alpha=0.6, color="#4c6a92")
    ax.axhline(0, color="grey", lw=0.6); ax.axvline(0, color="grey", lw=0.6)
    ax.set_xlabel("solde en semaine (lun-ven)")
    ax.set_ylabel("solde le week-end (sam-dim)")
    ax.set_title(f"Une station déficitaire en semaine l'est-elle le week-end ?\nSpearman rho = {rho:+.2f} (≈ hasard)", fontsize=10)
    fig.tight_layout()
    fig.savefig(FIG / "q1_stabilite_semaine_weekend.png", dpi=150)
    plt.close(fig)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    df_stations, df_trajets, _ = get_prepared_dataset()
    trajets = preparer_trajets(df_trajets)
    flux = flux_station_heure(trajets, df_stations)
    stations = df_stations.station_id.tolist()

    stab = stabilite(trajets, stations)
    desq = desequilibre_station(trajets, stations)
    stab.to_csv(SORTIE / "q1_stabilite.csv", index=False)
    desq.sort_values("z").to_csv(SORTIE / "q1_stations_desequilibre.csv", index=False)

    figure_heatmap(flux, desq, trajets)
    figure_stabilite(trajets, stations)

    print(stab.to_string(index=False))
    n_test = desq.z.notna().sum()
    seuil = 3.3  # ~ Bonferroni 5 % pour ~140 tests bilatéraux
    print("\nStations |z|>2 : %d sur %d (hasard attendu : ~%.0f)" % ((desq.z.abs() > 2).sum(), n_test, .046 * n_test))
    print("Stations |z|>%.1f (corrigé) :" % seuil, desq[desq.z.abs() > seuil].station.tolist())
    print("\nVolume par heure (part des trajets) :")
    h = trajets.groupby("heure").size() / len(trajets)
    print(h.round(3).to_dict())
    pointe = h.reindex([7, 8, 9, 15, 16, 17, 18]).sum()
    print("Part des trajets entre 7-9 h et 15-18 h : %.0f %%" % (100 * pointe))


if __name__ == "__main__":
    main()
