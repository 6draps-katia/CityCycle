# CityCycle — Réponses aux 9 questions de la direction

Citycycle exploite 140 stations de vélos en libre-service. La direction a posé neuf questions en comité. Ce document y répond une par une, avec les graphiques produits par le projet.

Chaque réponse suit le même plan :

- **la réponse courte**, en une ou deux phrases ;
- **la méthode**, et pourquoi on l'a choisie ;
- **les graphiques**, avec comment les lire et ce qu'ils montrent ;
- **les limites**, ce que les données ne permettent pas de dire ;
- **la décision** proposée.

Tous les chiffres viennent des modules `src/q1_…py` à `src/q9_…py` et du notebook `notebooks/A_q2_exploration.ipynb`. On peut les régénérer avec une seule commande (voir [Reproduire les résultats](#reproduire-les-résultats)).

## Sommaire

- [Les données utilisées](#les-données-utilisées)
- [Q1 — Les stations à problème sont-elles toujours les mêmes ?](#q1--les-stations-à-problème-sont-elles-toujours-les-mêmes-et-à-quelles-heures-)
- [Q2 — Qu'est-ce qui pèse vraiment sur l'usage ?](#q2--quest-ce-qui-pèse-vraiment-sur-lusage--la-météo-le-jour-lemplacement-)
- [Q3 — Combien de départs par station demain à 8 h ?](#q3--combien-de-trajets-partiront-de-chaque-station-demain-à-8-h-)
- [Q4 — La prévision tient-elle les jours particuliers ?](#q4--la-prévision-tient-elle-les-jours-particuliers-)
- [Q5 — Quand et à quels signes repérer un abonné qui va partir ?](#q5--au-bout-de-combien-de-temps-et-à-quels-signes-repérer-un-abonné-qui-ne-renouvellera-pas-)
- [Q6 — Combien d'abonnés solliciter, et jusqu'à quel coût ?](#q6--combien-dabonnés-solliciter-pour-en-retenir-la-moitié-et-à-partir-de-quel-coût-ça-ne-vaut-plus-le-coup-)
- [Q7 — Combien de types de stations ?](#q7--combien-de-types-de-stations-existe-t-il-et-quest-ce-qui-les-caractérise-)
- [Q8 — Quelle politique de rééquilibrage pour chaque type ?](#q8--quelle-politique-de-rééquilibrage-pour-chaque-type-)
- [Q9 — Où ouvrir des stations ?](#q9--où-faut-il-ouvrir-des-stations-et-y-a-t-il-des-zones-que-le-réseau-ignore-)
- [Le plan en bref](#le-plan-en-bref)
- [Reproduire les résultats](#reproduire-les-résultats)

---

## Les données utilisées

Trois fichiers bruts, dans `data/raw/` :

| Fichier | Contenu | Lignes |
|---|---|---|
| `Citycycle_stations.csv` | une station par ligne : position, type de quartier, capacité, altitude, interventions de rééquilibrage par mois | 140 |
| `Citycycle_trajets.csv` | un trajet par ligne : stations de départ et d'arrivée, heure, jour, météo, température, abonnement, distance, durée | 760 |
| `Citycycle_abonnes.csv` | un abonné par ligne : ancienneté, trajets par mois, incidents, formule, renouvellement | 500 |

**Le nettoyage** est fait par `src/data_loader.py`. Chaque anomalie et chaque décision est notée dans [docs/journal_donnees.md](docs/journal_donnees.md). Les principales :

- 60 trajets en double et 3 trajets d'une durée de 24 h pile sont retirés. Il reste **697 trajets**.
- 3 distances à −1 sont recalculées à partir des coordonnées des stations.
- 16 températures manquantes sont remplacées par la médiane.
- Pour Q5 et Q6, on ne garde que les **360 abonnés annuels**.

⚠️ **Une limite pour tout le projet : les trajets n'ont pas de date**, seulement un jour (lundi à dimanche) et une heure. On ne sait donc pas combien de semaines couvre l'historique, ni combien de temps il a plu.

---

## Q1 — Les stations à problème sont-elles toujours les mêmes, et à quelles heures ?

> **Réponse courte.** Non, ce ne sont pas toujours les mêmes stations. En revanche, les problèmes reviennent aux mêmes heures : **60 % des cas tombent aux heures de pointe** (7 h - 9 h et 16 h - 18 h).

**Définition.** Une station est « à problème » à une heure donnée quand elle gagne ou perd au moins 2 vélos sur cette heure, c'est-à-dire quand l'écart entre arrivées et départs (le **solde**) atteint +2 ou −2.

**Méthode : k plus proches voisins (k-NN) en classification.** On sépare les jours en deux groupes de même taille : lundi et mercredi d'un côté, mardi et jeudi de l'autre. On apprend sur le premier groupe quelles stations posent problème et à quelle heure, puis on essaie de retrouver les problèmes du second groupe. Si ce sont toujours les mêmes stations, le premier groupe doit permettre de prédire le second.

### À quelles heures ?

![Nombre de cas à problème par heure](outputs/figures/q1_problemes_par_heure.png)

**Comment lire ce graphique.** Chaque barre compte les cas à problème d'une heure de la journée. En rouge, les stations qui se vident ; en bleu, celles qui se remplissent.

**Ce qu'il montre.**
- Les problèmes se concentrent en deux moments : **le matin de 7 h à 9 h**, et surtout **l'après-midi de 15 h à 17 h**, avec un pic à 16 h (18 cas).
- La nuit et le soir après 19 h, il n'y a presque aucun problème.
- Au total, il y a **101 cas sur 3 360** couples station-heure, soit 3 %.

### Toujours les mêmes stations ?

![Solde par heure des 25 stations les plus déséquilibrées](outputs/figures/q1_heatmap_solde.png)

**Comment lire ce graphique.** Chaque ligne est une station, chaque colonne une heure. Une case rouge veut dire que la station a perdu des vélos à cette heure, une case bleue qu'elle en a gagné. Plus la couleur est foncée, plus l'écart est grand.

**Ce qu'il montre.**
- Même pour les 25 stations les plus déséquilibrées, les cases foncées (±2 ou ±3) sont **isolées** : aucune station n'est en difficulté à toutes les heures.
- La plupart des cases valent seulement +1 ou −1.

**Le test confirme ce que montre le graphique.**
- Lundi et mercredi : 22 cas à problème. Mardi et jeudi : 14 cas. **Aucun cas n'est commun** aux deux groupes.
- Le k-NN ne retrouve presque rien : son score F1 vaut 0,00 d'un groupe à l'autre et 0,10 en validation croisée. Ce score va de 0 (aucun problème retrouvé) à 1 (tous retrouvés).
- On utilise ce score plutôt que le taux de bonnes réponses, car les problèmes sont rares : en répondant toujours « pas de problème », on aurait déjà 97 % de bonnes réponses sans rien trouver.

**Limite.** Le seuil de ±2 vélos s'applique à des trajets cumulés sur un nombre de semaines inconnu.

**Décision.** Organiser le rééquilibrage **par créneau horaire** (7 h - 9 h et 16 h - 18 h) plutôt que sur une liste fixe de stations. Une tournée limitée aux heures de pointe couvre 60 % des cas à problème.

---

## Q2 — Qu'est-ce qui pèse vraiment sur l'usage : la météo, le jour, l'emplacement ?

> **Réponse courte.** La météo n'explique pas tout. **C'est l'heure qui fait le plus varier l'usage**, puis la semaine ou le week-end. La météo compte, mais on ne peut pas mesurer exactement son poids sans relevé daté. L'emplacement de la station ne joue presque pas.

**Méthode.** On compte les trajets par **créneau** (un jour × une heure, soit 133 créneaux), en comptant aussi les créneaux sans trajet. On compare ensuite les moyennes selon chaque facteur. Des tests statistiques vérifient si un écart peut venir du hasard : quand *p* < 0,05, on considère l'écart comme réel. Une régression linéaire mesure enfin la part de l'usage expliquée par chaque groupe de facteurs.

### L'heure : deux pics par jour

![Profil horaire en semaine et le week-end](outputs/figures/q2_profil_horaire.png)

**Comment lire ce graphique.** Chaque point donne le nombre moyen de trajets à une heure, pour un jour. En bleu la semaine, en orange le week-end.

**Ce qu'il montre.**
- Il y a **deux pics** : le matin (7 h - 9 h) et la fin d'après-midi (16 h - 18 h). Le plus haut est à 16 h en semaine (environ 11,6 trajets).
- **Le week-end a la même forme**, en plus bas : les deux courbes montent et descendent aux mêmes heures. Un test confirme que leurs formes ne sont pas différentes (*p* = 0,57).
- Dans les deux cas, environ la moitié des trajets ont lieu pendant ces deux pics : 49 % en semaine, 52 % le week-end.

### Le jour : semaine contre week-end

![Trajets selon le jour de la semaine](outputs/figures/q2_jour.png)

**Comment lire ce graphique.** Chaque barre donne le nombre moyen de trajets par créneau pour un jour de la semaine.

**Ce qu'il montre.**
- Les jours forment **deux blocs** : du lundi au vendredi, entre 5,2 et 6,3 trajets par créneau ; samedi et dimanche, environ 3,6 et 3,8.
- Les jours de semaine se valent entre eux (*p* = 0,62), samedi et dimanche aussi (*p* = 0,74).
- Un jour de semaine compte donc **1,6 fois plus de trajets** qu'un jour de week-end. Tout l'effet du jour se résume à « semaine ou week-end ».

### La météo : la pluie et la température

![Trajets selon la pluie](outputs/figures/q2_pluie.png)

**Comment lire ce graphique.** Nombre moyen de trajets par créneau, sans pluie (à gauche) et avec pluie (à droite).

**Ce qu'il montre.** Il y a **3,2 fois plus de trajets par temps sec** (4,00 par créneau) que sous la pluie (1,24). 76 % des trajets ont lieu sans pluie.

![Trajets selon la température](outputs/figures/q2_temperature.png)

**Comment lire ce graphique.** Nombre moyen de trajets par créneau, par tranche de 5 °C.

**Ce qu'il montre.**
- L'usage forme une **cloche** : il est le plus fort entre 10 et 15 °C (1,53 trajet par créneau).
- Il baisse quand il fait froid (0,49 sous 5 °C, 3 fois moins) et encore plus quand il fait chaud (0,29 au-dessus de 25 °C, 5 fois moins).

⚠️ **Prudence sur ces deux graphiques.** Comme les trajets n'ont pas de date, on ne sait pas combien d'heures il a plu, ni combien d'heures il a fait chaud. S'il pleut rarement, il y a forcément peu de trajets sous la pluie, même si la pluie ne décourage personne. Ces deux graphiques montrent donc la **répartition** des trajets, pas l'effet exact de la météo.

### Ce que la pluie change, mesuré sans hypothèse

![Effet de la pluie sur le comportement](outputs/figures/q2_pluie_comportement.png)

**Comment lire ce graphique.** À gauche, la vitesse moyenne des trajets avec et sans pluie. À droite, la part des trajets faits sous la pluie, aux heures de pointe et en dehors.

**Ce qu'il montre.**
- **Sous la pluie, on roule moins vite** : 8,9 km/h au lieu de 10,0, soit 11 % de moins (*p* < 0,001). Les trajets durent environ 2 minutes de plus.
- **La pluie décourage surtout les trajets hors pointe** : 27,3 % des trajets aux heures de pointe ont lieu sous la pluie, contre 20,1 % en dehors (*p* = 0,03).
- Cette comparaison ne dépend pas de la fréquence de la pluie, puisqu'il pleut pour tout le monde en même temps. Elle suppose seulement qu'il ne pleut pas plus souvent aux heures de pointe.

### L'emplacement : presque aucun effet

![Trajets par station selon le type de quartier](outputs/figures/q2_quartier.png)

**Comment lire ce graphique.** Nombre moyen de trajets **par station** et par créneau, selon le quartier de la station de départ. On divise par le nombre de stations, car les quartiers n'en ont pas autant (51 stations « bureaux » contre 21 « gare »).

**Ce qu'il montre.**
- Les quatre quartiers sont très proches : entre 0,033 et 0,040 trajet par station et par créneau.
- Tous les quartiers ont aussi **la même journée type**, avec les mêmes pics à 7 h - 9 h et à 16 h - 18 h.

### Le poids de chaque facteur

![Poids de chaque groupe de facteurs](outputs/figures/q2_poids_facteurs.png)

**Comment lire ce graphique.** À gauche, la part des variations de l'usage expliquée par chaque groupe de facteurs, mesurée par une régression linéaire. Plus la barre est longue, plus le facteur explique l'usage. À droite, l'erreur moyenne du modèle à chaque heure : plus les points sont proches de 0, mieux le modèle colle à la réalité.

**Ce qu'il montre.**
- **L'emplacement n'explique rien** : sa barre est à 0.
- **Le jour et l'heure expliquent 11 %** des variations.
- **La pluie apparaît à 13 %**, mais ce chiffre n'est pas interprétable sans date, pour la même raison que plus haut : il mélange l'effet de la pluie et la fréquence de la pluie.
- À droite, le modèle se trompe plus le week-end (courbe orange) qu'en semaine (courbe bleue). Il applique en effet le même profil horaire tous les jours, et il surestime le pic de 8 h le week-end.

**Classement des facteurs.** On compare, pour chaque facteur, la valeur la plus haute et la valeur la plus basse : l'heure fait varier l'usage de 1 à 9,3, la température de 1 à 5,3, la pluie de 1 à 3,2, semaine ou week-end de 1 à 1,6, et le quartier de 1 à 1,2.

**Limite.** Les rapports de la météo supposent que chaque condition (pluie, chaque tranche de température) est aussi fréquente que les autres. Ce n'est pas vérifiable sans relevé météo daté.

**Décision.** Organiser le rééquilibrage d'abord selon **l'heure** et **la semaine ou le week-end**, avec les mêmes horaires pour tous les quartiers. Ne pas conclure sur la météo sans relevé daté.

---

## Q3 — Combien de trajets partiront de chaque station demain à 8 h ?

> **Réponse courte.** Environ **0,32 départ par station** à 8 h, soit **44 départs** sur les 140 stations pour la semaine, et **11 pour le week-end**, sur la période couverte par l'historique. La prévision est utilisable pour le total et par quartier, **pas pour une station prise seule**.

**Méthode : k plus proches voisins (k-NN) en régression.** Pour prévoir une station, on cherche les situations les plus proches dans l'historique (même quartier, capacité proche, même heure, semaine ou week-end) et on fait la moyenne de leurs départs. Le nombre de voisins retenu est k = 40, choisi en testant chaque station sans elle-même. On utilise les départs de 7 h à 9 h (163 trajets) au lieu de 8 h seul (61 trajets), car les heures voisines ont le même profil et ça triple les exemples.

![Prévision de départs par station à 8 h](outputs/figures/q3_previsions_8h.png)

**Comment lire ce graphique.** Pour chaque type de quartier, le nombre de départs prévus par station à 8 h. En bleu les jours de semaine, en gris le week-end. La ligne rouge pointillée donne la moyenne de toutes les stations en semaine.

**Ce qu'il montre.**
- Les stations **résidentielles** ont la prévision la plus haute (environ 0,38 départ), les stations de **gare** la plus basse (environ 0,26).
- Le week-end, la prévision est beaucoup plus basse dans tous les quartiers.
- ⚠️ La barre « semaine » cumule 5 jours et la barre « week-end » seulement 2. L'écart entre les deux vient donc en partie du nombre de jours.

**Vérification.** On compare l'erreur du k-NN à des règles simples :

| Méthode | Erreur moyenne (plus c'est bas, mieux c'est) |
|---|---|
| Répondre toujours 0 | 0,496 |
| Moyenne de toutes les stations | 0,447 |
| **k-NN** | **0,431** |
| Moyenne par période (semaine ou week-end) | **0,427** |

Le k-NN fait mieux que les deux premières règles, mais **pas mieux que la simple moyenne par période** : son erreur est 1,1 % plus élevée.

**Limites.**
- Les chiffres sont dans l'unité de l'historique. Si l'historique couvre plusieurs semaines, il faut les diviser par le nombre de semaines pour obtenir une prévision pour un seul jour.
- Le k-NN lisse les prévisions : il prévoit 44 départs en semaine pour 50 observés.

**Décision.** Utiliser la prévision pour dimensionner les camionnettes **sur l'ensemble du réseau et par quartier**, pas station par station. Seul l'écart entre semaine et week-end est net.

---

## Q4 — La prévision tient-elle les jours particuliers ?

> **Réponse courte.** On ne peut pas démontrer qu'elle s'écroule. Ni la pluie, ni le froid, ni la chaleur, ni le week-end ne changent nettement les trajets du matin sur lesquels repose la prévision.

**Méthode.** Si une condition ne changeait rien au matin, sa part parmi les trajets de 7 h - 9 h serait la même que sur l'ensemble des trajets. On calcule donc le nombre de trajets du matin **attendu** pour chaque condition, et on le compare au nombre **observé**. On calcule aussi la marge que peut créer le hasard seul. On ne parle d'écart net que si l'écart dépasse 2 marges.

![Trajets du matin par condition : observé contre attendu](outputs/figures/q4_robustesse_prevision.png)

**Comment lire ce graphique.** Pour chaque condition, la barre grise donne le nombre de trajets du matin attendu, et le trait noir la zone que peut expliquer le hasard. La barre bleue donne le nombre observé. Si la barre bleue reste dans la zone du trait noir, l'écart peut venir du hasard.

**Ce qu'il montre.** Pour les quatre conditions, l'observé reste **dans la zone du hasard** :

| Condition | Observé | Attendu |
|---|---|---|
| Pluie | 43 | 38,6 |
| Froid (< 5 °C) | 19 | 15,2 |
| Chaleur (> 25 °C) | 8 | 8,7 |
| Week-end | 36 | 32,7 |

Le plus grand écart vaut 1 marge, sous le seuil de 2.

**Limites.**
- Ne pas démontrer d'effet ne veut pas dire qu'il n'y en a pas.
- Il y a très peu de trajets par chaleur (8 le matin) : le test ne repérerait qu'un très gros écart.
- Sans date, on compare des parts de trajets, pas des jours de pluie à des jours secs.

**Décision.** La prévision peut être utilisée telle quelle ces jours-là, avec cette prudence. Le week-end est déjà traité à part dans la prévision.

---

## Q5 — Au bout de combien de temps, et à quels signes, repérer un abonné qui ne renouvellera pas ?

> **Réponse courte.** **22 %** des abonnés annuels ne renouvellent pas. Le risque est plus élevé **avant environ 32 mois d'ancienneté** (24 % contre 10 % ensuite). Les trois signes sont : **peu de trajets**, **des incidents signalés**, et **une ancienneté faible**.

**Méthode.**
- **Analyse par tranches** : on calcule le taux de départ par tranche d'ancienneté, de trajets et d'incidents.
- **K-Means** : il regroupe les abonnés en profils qui se ressemblent.
- **k-NN** : il estime le risque de chaque abonné à partir de ses 49 voisins les plus proches.
- **Régression linéaire** : elle mesure le poids de chaque signe.

### Les signes

![Signaux de non-renouvellement](outputs/figures/q5_signaux.png)

**Comment lire ce graphique.** Les trois premiers graphiques donnent le pourcentage d'abonnés qui ne renouvellent pas, par tranche. Le trait noir sur chaque barre montre l'incertitude. La ligne pointillée marque la moyenne, 22 %. Le quatrième graphique montre le poids de chaque signe : une barre rouge augmente le risque de départ, une barre verte le diminue.

**Ce qu'il montre.**
- **L'ancienneté** : les abonnés de 33 mois et plus partent nettement moins (10 %) que les autres (de 23 à 27 %).
- **Les trajets** : les abonnés qui font 15 trajets ou plus par mois partent beaucoup moins (9 %) que ceux qui en font 1 à 4 (29 %).
- **Les incidents** : à partir de 2 incidents signalés, près d'un abonné sur deux ne renouvelle pas (48 %, sur 27 abonnés).
- **Le poids de chaque signe** : plus de trajets fait baisser le risque d'environ 6 points, plus d'incidents le fait monter d'environ 6 points, plus d'ancienneté le fait baisser d'environ 4 points.

### Les profils d'abonnés

![Modèles KNN et K-Means](outputs/figures/q5_knn_kmeans.png)

**Comment lire ce graphique.**
- **À gauche** : la qualité du k-NN selon le nombre de voisins. Plus la courbe est haute, mieux le modèle classe les abonnés ; la ligne à 0,50 correspond au hasard.
- **Au milieu** : le choix du nombre de profils pour le K-Means. On garde celui où la silhouette, la courbe bleue, est la plus haute ; elle mesure si les profils sont bien séparés.
- **À droite** : le taux de départ de chaque profil.

**Ce qu'il montre.**
- Le k-NN est meilleur que le hasard, avec un score de 0,63, mais sans être précis.
- Il y a 4 profils d'abonnés :

| Profil | Abonnés | Taux de départ |
|---|---|---|
| Récents, avec incidents | 96 | 34 % |
| Récents, sans incident | 143 | environ 22 % |
| Anciens | 65 | environ 12 % |
| Gros rouleurs | 56 | 9 % |

**Limites.**
- Le modèle **classe** les abonnés par risque, mais ne prédit pas qui va partir. Il repère 51 partants sur 78, au prix de 122 fausses alertes.
- Le seuil de 32 mois repose sur 7 départs seulement après ce seuil.

**Décision.** Surveiller les abonnés qui roulent peu ou qui ont signalé 2 incidents ou plus, surtout avant 32 mois d'ancienneté. Le profil « récents, avec incidents » est prioritaire. Les contacter avant l'échéance de renouvellement.

---

## Q6 — Combien d'abonnés solliciter pour en retenir la moitié, et à partir de quel coût ça ne vaut plus le coup ?

> **Réponse courte.** En contactant d'abord les plus à risque, il suffit de solliciter **32 % des abonnés annuels** (116 sur 360) pour toucher **la moitié des partants** (39 sur 78). Avec un abonnement supposé à 100 €, l'opération reste rentable **tant qu'un contact coûte moins de 34 €**, si chaque partant contacté est retenu.

**Méthode : courbe de gain.** On classe les abonnés du plus au moins risqué, grâce au k-NN de Q5, et on regarde combien de partants on touche en contactant les premiers de la liste.

![Courbe de gain et seuil de rentabilité](outputs/figures/q6_courbe_gain.png)

**Comment lire ce graphique.**
- **À gauche** : en bas, la part des abonnés contactés ; à gauche, la part des partants touchés. La courbe bleue correspond à un contact par ordre de risque, la ligne grise à un contact au hasard. Plus la courbe bleue est au-dessus de la grise, plus le ciblage est utile. Les points de couleur indiquent combien il faut contacter selon le taux de succès de l'action.
- **À droite** : le coût maximal d'un contact pour rester rentable, selon le prix de l'abonnement.

**Ce qu'il montre.**
- La courbe bleue est au-dessus de la ligne grise : **le ciblage est environ 1,6 fois plus efficace que le hasard**.
- Tout dépend du **taux de succès** de l'action :

| Taux de succès | Part à contacter pour retenir 50 % des partants | Coût maximal par contact |
|---|---|---|
| 100 % | 32 % | 34 € |
| 70 % | 55 % | 20 € |
| 50 % | 99 % | 11 € |
| 30 % | impossible | — |

- Le coût maximal suit le prix de l'abonnement : 17 € pour un abonnement à 50 €, 34 € à 100 €, 50 € à 150 €, 67 € à 200 €.

**Limites.**
- Le prix de 100 € est une hypothèse.
- Le résultat repose sur 78 partants. Refait avec d'autres découpages, la part à contacter varie de 32 % à 37 % : il faut le lire comme « environ un tiers des abonnés ».

**Décision.** Cibler en priorité le tiers des abonnés les plus à risque, si un contact coûte moins de 34 €. **Mesurer le vrai taux de succès sur une première vague** avant d'élargir : c'est lui qui décide si l'objectif « retenir la moitié » est atteignable.

---

## Q7 — Combien de types de stations existe-t-il, et qu'est-ce qui les caractérise ?

> **Réponse courte.** Il y a **3 types de stations**. Un petit groupe de **15 stations, dont 13 gares**, demande en moyenne **12,9 interventions par mois**, contre 3,7 à 4,5 pour les deux autres groupes.

**Méthode : K-Means.** L'algorithme regroupe les stations qui se ressemblent selon trois critères : leur capacité, leur altitude et leur nombre d'interventions par mois. Ces trois critères sont d'abord mis à la même échelle, pour qu'aucun ne pèse plus que les autres. On a testé de 2 à 5 groupes : 3 donne la meilleure séparation (silhouette de 0,31), même si l'écart avec 4 ou 5 groupes est faible.

![Les types de stations](outputs/figures/q7_clusters.png)

**Comment lire ce graphique.** Chaque point est une station, placée selon sa capacité (de gauche à droite) et son nombre d'interventions par mois (de bas en haut). La couleur indique son groupe. La croix marque le centre de chaque groupe.

**Ce qu'il montre.**
- Le **groupe orange** se détache nettement **en haut** : ce sont les stations qui demandent le plus d'interventions.
- Les **groupes vert et bleu** sont en bas et se chevauchent. Ce qui les sépare, c'est surtout la capacité : le groupe bleu est à droite (grandes stations) et le groupe vert à gauche. L'altitude, qui n'apparaît pas sur ce graphique, les sépare aussi.

| Groupe | Stations | Capacité moyenne | Altitude moyenne | Interventions par mois | Quartier dominant |
|---|---|---|---|---|---|
| Stations saturées (orange) | 15 | 17 places | 62 m | **12,9** | 13 gares sur 15 |
| Grandes stations en plaine (bleu) | 71 | **26 places** | 41 m | 4,5 | mélangé |
| Stations en altitude (vert) | 54 | 18 places | **71 m** | 3,7 | mélangé |

**Limite.** La séparation entre les groupes bleu et vert est modeste : ils se chevauchent sur le graphique.

---

## Q8 — Quelle politique de rééquilibrage pour chaque type ?

> **Réponse courte.** Une politique par type : **priorité haute dès 7 h** pour les 15 stations saturées, **régulation standard en journée** pour les 71 grandes stations, et **passage seulement en cas d'alerte** pour les 54 stations en altitude. Ainsi, **125 stations sur 140 n'ont plus de passage systématique à 7 h**.

**Méthode.** On reprend les 3 groupes de Q7 et on attribue une règle à chacun d'après son profil :

- le groupe qui demande le plus d'interventions reçoit la priorité haute dès 7 h ;
- parmi les deux autres, celui qui a la plus grande capacité reçoit une régulation standard ;
- le dernier n'est visité que sur alerte.

La règle est calculée à partir des moyennes de chaque groupe : elle reste juste même si les numéros des groupes changent.

![Interventions mensuelles moyennes par type](outputs/figures/q8_interventions.png)

**Comment lire ce graphique.** Chaque barre donne le nombre moyen d'interventions par mois d'un type de station. Sa couleur indique la politique attribuée. Le trait noir montre l'incertitude.

**Ce qu'il montre.** Le groupe 2 (stations saturées, en vert) demande **environ trois fois plus d'interventions** que les deux autres. C'est là que l'effort se concentre.

![Départs et arrivées le matin par type](outputs/figures/q8_flux_matin.png)

**Comment lire ce graphique.** Pour chaque type, le nombre moyen de départs (en bleu) et d'arrivées (en orange) par station entre 6 h et 9 h. Si la barre bleue dépasse l'orange, la station perd des vélos le matin.

**Ce qu'il montre.**
- **Les stations saturées perdent des vélos le matin** : environ 1,5 départ pour 0,7 arrivée par station.
- Les deux autres types sont presque à l'équilibre.

| Type | Politique | Stations | Interventions par mois | Solde du matin |
|---|---|---|---|---|
| Stations saturées (gares) | Priorité haute dès 7 h | 15 | 12,9 | −0,7 |
| Grandes stations en plaine | Régulation standard en journée | 71 | 4,5 | +0,2 |
| Stations en altitude | Passage sur seuil (pas à 7 h) | 54 | 3,7 | −0,1 |

**Limite.** Les volumes du matin sont faibles (environ 1 à 1,5 trajet par station sur tout l'historique) : l'écart des stations saturées est net, mais il repose sur peu de trajets.

**Décision.** Concentrer le rééquilibrage de 7 h sur les **15 stations saturées**, faire une régulation standard en journée pour les grandes stations, et un simple passage sur alerte pour les stations en altitude.

---

## Q9 — Où faut-il ouvrir des stations, et y a-t-il des zones que le réseau ignore ?

> **Réponse courte.** **Les données ne justifient pas d'ouvrir une station.** Aucune zone éloignée des stations n'est traversée par plus de trajets qu'une zone déjà desservie.

**Ce que les données permettent.** Les trajets ne contiennent que des stations de départ et d'arrivée : on ne voit jamais où quelqu'un voulait aller sans station. On a aussi vérifié la piste « distance parcourue contre distance entre stations » : l'écart médian est de 0,07 %. La distance est donc calculée en ligne droite entre les stations, et elle ne révèle aucun détour.

**Méthode.**
- **DBSCAN** : il repère les zones où les stations sont regroupées. On en trouve 3, plus 14 stations isolées.
- **Trafic des « trous »** : on trace chaque trajet en ligne droite et on compte combien de trajets passent près de chaque point situé à plus de 1 km de toute station.

![Carte des départs, des arrivées et des trous du maillage](outputs/figures/q9_carte.png)

**Comment lire ce graphique.**
- **À gauche** : chaque rond est une station. Sa taille donne son nombre de trajets, sa couleur son solde (bleu : elle reçoit plus de vélos qu'elle n'en perd ; rouge : l'inverse). Les traits gris sont les trajets.
- **À droite** : les carrés sont les zones situées à plus de 1 km de toute station. Plus un carré est rouge, plus il est traversé par des trajets. Les étoiles vertes sont les meilleurs sites possibles (C1 à C4).

**Ce qu'il montre.**
- Les stations forment **trois zones** (zone 0 en bas à gauche, zone 1 au centre, zone 2 à droite), reliées par de nombreux trajets.
- Presque tous les trous sont **jaune pâle** : très peu de trajets les traversent.
- Seul le site **C1** est traversé par une quarantaine de trajets (43). Mais un point déjà desservi l'est en moyenne par 42 trajets. Pour qu'un site se démarque, il faudrait dépasser 98 trajets, le niveau des 10 % de zones desservies les plus traversées.

**Ce que montre la capacité des stations.**
- La capacité ne suit pas la demande : la corrélation entre capacité et nombre de trajets n'est que de +0,06.
- Les stations isolées ne sont pas plus sollicitées que les autres : 0,43 trajet par place, contre 0,46 pour le réseau.
- Les stations les plus sollicitées par place (ST284, ST298, ST300) sont de petites stations.

**Limite.** Un trajet tracé en ligne droite qui passe près d'un point ne prouve pas que des usagers veulent s'y arrêter.

**Décision.** **Ne pas ouvrir de station** sur la base de ces données. Piste : vérifier sur place si les petites stations les plus sollicitées (ST284, ST298, ST300) doivent être agrandies.

---

## Le plan en bref

| Sujet | Ce que disent les données | Décision |
|---|---|---|
| **Stations à ouvrir** | Aucune zone ignorée par le réseau (Q9) | Ne pas ouvrir ; vérifier sur place l'agrandissement des petites stations les plus sollicitées |
| **Quand rééquilibrer** | Les problèmes reviennent aux mêmes heures, pas aux mêmes stations (Q1) ; l'heure est le premier facteur d'usage (Q2) | Tournées à **7 h - 9 h et 16 h - 18 h**, mêmes horaires dans tous les quartiers, volumes plus faibles le week-end |
| **Où rééquilibrer en priorité** | 15 stations, surtout des gares, demandent 3 fois plus d'interventions (Q7) | Priorité haute à 7 h pour ces 15 stations ; pas de passage systématique à 7 h pour les 125 autres (Q8) |
| **Dimensionner les camionnettes** | Prévision utilisable pour le total et par quartier, pas par station (Q3) ; aucun écart démontré les jours de pluie, de froid ou de chaleur (Q4) | Dimensionner sur le total du réseau, séparément en semaine et le week-end |
| **Abonnés** | 22 % ne renouvellent pas ; les signes sont peu de trajets, des incidents et une ancienneté faible (Q5) | Contacter le tiers le plus à risque si un contact coûte moins de 34 €, et mesurer le taux de succès sur une première vague (Q6) |
| **Objectif de disponibilité** | Les trajets n'ont pas de date, et on ne connaît pas le nombre de vélos présents dans chaque station | Non chiffrable avec ces données |

---

## Reproduire les résultats

**Installation**, depuis la racine du projet :

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Lancer toute l'analyse** :

```bash
python run_analysis.py               # les 9 questions
python run_analysis.py --question 3  # une seule question
```

Le script charge les données nettoyées, lance chaque module `src/qN_….py`, vérifie qu'il renvoie bien ses 7 rubriques (question, chiffre clé, méthode, vérification, décision, gain, figures) et que ses figures existent. Il régénère aussi tous les graphiques de `outputs/figures/`.

**Organisation du projet** :

| Dossier | Contenu |
|---|---|
| `data/raw/` | les trois fichiers bruts |
| `src/data_loader.py` | le nettoyage des données |
| `src/features.py` | les calculs partagés (départs, arrivées et solde par station et par heure) |
| `src/q1_…py` à `src/q9_…py` | un module par question |
| `notebooks/` | les explorations préalables (dont `A_q2_exploration.ipynb` pour Q2) |
| `outputs/figures/` | les graphiques |
| `outputs/tables/` | les tableaux de résultats |
| `docs/journal_donnees.md` | le journal des anomalies des données |
