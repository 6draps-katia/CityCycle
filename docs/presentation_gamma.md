# CityCycle — Support de présentation (Gamma / Prezi)

> **Mode d'emploi.** Chaque bloc séparé par `---` correspond à une diapositive. Colle le texte dans Gamma (« Coller du texte ») ou suis-le diapositive par diapositive dans Prezi.
> Chaque diapositive contient :
> - **le titre** ;
> - **le message clé**, la phrase à retenir ;
> - **les points** à afficher ;
> - **le visuel** à insérer, pris dans `outputs/figures/` ;
> - **les notes de l'orateur**, ce qu'on dit à l'oral.
>
> **Règle suivie :** tous les chiffres viennent des analyses du projet. Les seuls montants en euros reposent sur l'hypothèse d'un abonnement annuel à 100 €, qui est signalée à chaque fois. Aucun autre coût n'a été inventé : ceux qui manquent sont listés dans la diapositive « Ce dont nous avons besoin ».

---

## 1. Rééquilibrer moins, mais mieux : le plan pour garder la délégation

**Message clé :** avec les données existantes, on peut concentrer l'effort là où il rapporte, protéger le chiffre d'affaires des abonnements, et éviter les investissements inutiles.

**Points :**
- 140 stations, 697 trajets analysés, 360 abonnés annuels
- 9 questions de la direction, 9 réponses chiffrées
- Un plan d'action en 4 leviers

**Visuel :** aucun, ou une photo de vélos en libre-service.

**Notes de l'orateur :** « La collectivité nous a prévenus : si la disponibilité ne remonte pas, la délégation ne sera pas renouvelée. Ce contrat est notre chiffre d'affaires. Aujourd'hui, le rééquilibrage se fait au jugé. Nous avons regardé ce que disent réellement les données, et nous vous proposons un plan simple, chiffré, qui commence dès demain. »

---

## 2. L'enjeu : un contrat à sauver et des ressources mal placées

**Message clé :** le problème n'est pas de faire plus d'interventions, c'est de les faire au bon endroit et au bon moment.

**Points :**
- Le renouvellement de la délégation dépend du taux de disponibilité des vélos.
- Le rééquilibrage se fait « au feeling » depuis trois ans, et toutes les stations sont traitées de la même façon.
- 22 % des abonnés annuels ne renouvellent pas leur abonnement.

**Visuel :** aucun, ou trois icônes : contrat, camionnette, abonné.

**Notes de l'orateur :** « Trois fuites de valeur : des camionnettes qui tournent sans priorité, des abonnés qui partent sans qu'on les retienne, et la tentation d'investir dans de nouvelles stations sans preuve. Nous allons les traiter une par une. »

---

## 3. Les 4 leviers de valeur

**Message clé :** quatre décisions, chacune appuyée par les données.

| Levier | Décision | Valeur |
|---|---|---|
| 1. Le bon moment | Tournées concentrées à 7 h - 9 h et 16 h - 18 h | 60 % des problèmes couverts en 6 heures |
| 2. Le bon endroit | Priorité à 15 stations critiques | 27 % des interventions sur 11 % des stations |
| 3. Les bons abonnés | Relancer le tiers le plus à risque | Toucher la moitié des partants en contactant 32 % des abonnés |
| 4. Le bon investissement | Ne pas ouvrir de station | Aucune dépense non justifiée |

**Visuel :** ce tableau, ou 4 tuiles.

**Notes de l'orateur :** « Voici le résumé du plan. Je vous détaille chaque levier, avec la preuve tirée des données. »

---

## 4. Levier 1 : intervenir au bon moment

**Message clé :** les problèmes reviennent aux mêmes heures, pas aux mêmes stations. On organise donc les tournées par créneau horaire.

**Points :**
- **60 % des cas à problème** apparaissent aux heures de pointe, soit 6 heures sur les 19 heures d'activité (5 h - 23 h).
- Le pic est à **16 h**.
- D'un groupe de jours à l'autre, **aucun** couple station-heure à problème ne revient : une liste fixe de stations ne servirait à rien.
- La nuit et après 19 h, il n'y a presque aucun problème.

**Visuel :** `outputs/figures/q1_problemes_par_heure.png`

**Notes de l'orateur :** « Ce graphique compte, heure par heure, les stations qui se vident ou se remplissent trop. On voit deux pics : le matin et surtout vers 16 h. En dehors, presque rien. Concentrer les équipes sur ces créneaux, c'est traiter 60 % des problèmes en un tiers des heures d'activité. »

---

## 5. Pourquoi l'heure, et pas la météo

**Message clé :** l'heure est le premier facteur d'usage. Le planning des tournées peut donc être fixé à l'avance.

**Points :**
- L'heure fait varier l'usage **de 1 à 9,3**.
- Un jour de semaine compte **1,6 fois plus** de trajets qu'un jour de week-end, avec la même forme de journée.
- Le quartier ne change presque rien (de 1 à 1,2) : les mêmes horaires conviennent partout.
- La météo pèse aussi : on roule 11 % moins vite sous la pluie. Mais sans relevé daté, son poids exact n'est pas mesurable.

**Visuel :** `outputs/figures/q2_profil_horaire.png`

**Notes de l'orateur :** « On nous dit que la météo explique tout. Les données disent autre chose : la courbe de la journée a toujours la même forme, avec deux pics, en semaine comme le week-end. Le week-end est simplement plus bas. C'est une bonne nouvelle : un planning prévisible, c'est un planning qu'on peut optimiser. »

---

## 6. Levier 2 : intervenir au bon endroit

**Message clé :** 15 stations, presque toutes des gares, absorbent plus d'un quart des interventions. C'est là qu'on met la priorité.

**Points :**
- On distingue **3 types de stations** :
  - **15 stations saturées**, dont 13 gares : 12,9 interventions par mois ;
  - **71 grandes stations** en plaine : 4,5 interventions par mois ;
  - **54 stations en altitude** : 3,7 interventions par mois.
- Les 15 stations saturées, soit **11 % du réseau**, concentrent **27 % des interventions** (194 sur 712 par mois).
- Ces stations **perdent des vélos le matin** : 1,5 départ pour 0,7 arrivée par station.

**Visuel :** `outputs/figures/q8_interventions.png`, ou `outputs/figures/q7_clusters.png`

**Notes de l'orateur :** « Les 140 stations ne se ressemblent pas. Un algorithme de regroupement en distingue trois types. Un petit groupe de 15 stations, presque toutes des gares, demande trois fois plus d'interventions que les autres, et se vide le matin. C'est là que la camionnette de 7 h doit aller en premier. »

---

## 7. La nouvelle politique de rééquilibrage

**Message clé :** une règle par type de station. **125 stations sur 140 n'ont plus de passage systématique à 7 h.**

| Type | Stations | Politique |
|---|---|---|
| Stations saturées (gares) | 15 | Priorité haute dès 7 h |
| Grandes stations en plaine | 71 | Régulation standard en journée |
| Stations en altitude | 54 | Passage seulement sur alerte |

**Visuel :** ce tableau, et `outputs/figures/q8_flux_matin.png` en appui.

**Notes de l'orateur :** « Aujourd'hui, tout le monde est traité pareil. Demain, la tournée de 7 h se concentre sur 15 stations au lieu de 140. Les autres sont suivies en journée ou sur alerte. C'est le même effort, mais placé là où il compte. »

---

## 8. Dimensionner les camionnettes

**Message clé :** on sait estimer les départs de 8 h pour l'ensemble du réseau et par quartier. On peut donc dimensionner la flotte, pas station par station, mais globalement.

**Points :**
- Environ **44 départs à 8 h** en semaine sur tout le réseau, et **11** le week-end, sur la période de l'historique.
- Les stations résidentielles sont les plus actives à 8 h, celles des gares les moins actives.
- Aucun écart n'a pu être démontré les jours de pluie, de froid ou de chaleur : la prévision reste utilisable ces jours-là.

**Visuel :** `outputs/figures/q3_previsions_8h.png`

**Notes de l'orateur :** « Pour dimensionner les camionnettes, il faut savoir combien de vélos partent à 8 h. La prévision est utilisable pour le réseau et par quartier, pas pour une station prise seule. Nous avons vérifié qu'elle ne s'écroule pas les jours de pluie ou de froid. Une précision honnête : une simple moyenne semaine / week-end fait aussi bien que notre modèle, ce qui veut dire que l'outil peut rester très simple. »

---

## 9. Levier 3 : protéger le chiffre d'affaires des abonnements

**Message clé :** on sait repérer les abonnés qui risquent de partir, avant qu'ils partent.

**Points :**
- **22 %** des abonnés annuels ne renouvellent pas, soit 78 abonnés sur 360.
- **Trois signes d'alerte :**
  - **peu de trajets** : 29 % de départs chez ceux qui font 1 à 4 trajets par mois, contre 9 % au-delà de 15 ;
  - **des incidents signalés** : 48 % de départs à partir de 2 incidents ;
  - **une ancienneté faible** : 24 % de départs avant 32 mois, contre 10 % après.
- **Le profil le plus fragile** est celui des abonnés récents qui ont signalé des incidents : 34 % de départs.

**Visuel :** `outputs/figures/q5_signaux.png`

**Notes de l'orateur :** « Un abonné qui part, c'est un revenu récurrent perdu. Les données montrent trois signaux clairs. Le plus fort : un abonné qui signale deux incidents a presque une chance sur deux de ne pas renouveler. Chaque incident mal traité coûte un abonnement. »

---

## 10. Combien ça rapporte de retenir les abonnés

**Message clé :** en ciblant d'abord les plus à risque, on touche la moitié des partants en contactant un tiers des abonnés.

**Points :**
- Contacter les **116 abonnés les plus à risque** (32 %) permet de toucher **39 partants sur 78**.
- Le ciblage est **1,6 fois plus efficace** qu'un contact au hasard.
- **Avec un abonnement supposé à 100 € par an :**
  - les 78 départs représentent **7 800 € de revenus annuels** ;
  - retenir la moitié des partants protège **3 900 € par an** ;
  - l'opération reste rentable **tant qu'un contact coûte moins de 34 €**.
- **Tout dépend du taux de succès** de l'action :

| Taux de succès | Part à contacter | Coût maximal par contact |
|---|---|---|
| 100 % | 32 % | 34 € |
| 70 % | 55 % | 20 € |
| 50 % | 99 % | 11 € |
| 30 % | objectif impossible | — |

**Visuel :** `outputs/figures/q6_courbe_gain.png`

**Notes de l'orateur :** « La courbe bleue montre l'intérêt du ciblage : en appelant d'abord les abonnés les plus à risque, on touche la moitié des partants en contactant un tiers des abonnés. Le seuil de rentabilité est simple : 34 € par contact au maximum, pour un abonnement à 100 €. Notre recommandation : lancer une première vague, mesurer le vrai taux de succès, puis élargir. »

---

## 11. Levier 4 : ne pas investir sans preuve

**Message clé :** les données ne justifient pas d'ouvrir une nouvelle station. C'est un investissement évité.

**Points :**
- On a cherché les zones situées à plus de 1 km de toute station et traversées par des trajets.
- **Le meilleur site** est traversé par 43 trajets, autant qu'une zone déjà desservie (42 en moyenne). Pour se démarquer, il faudrait dépasser 98.
- **La capacité ne suit pas la demande** : la corrélation entre la taille d'une station et son usage n'est que de +0,06.
- **Piste moins coûteuse qu'une ouverture :** vérifier sur place si les petites stations les plus sollicitées (ST284, ST298, ST300) doivent être agrandies.

**Visuel :** `outputs/figures/q9_carte.png`

**Notes de l'orateur :** « Ouvrir une station coûte cher. Avant de le faire, on a cherché les zones que le réseau ignore. Sur la carte de droite, presque tout est jaune pâle : aucune zone n'est plus traversée qu'un quartier déjà desservi. Plutôt que d'ouvrir, nous proposons de vérifier si quelques petites stations très sollicitées méritent d'être agrandies. »

---

## 12. Le plan d'action

**Message clé :** quatre décisions applicables dès maintenant, sans investissement lourd.

| Quand | Action |
|---|---|
| Dès maintenant | Tournées concentrées à 7 h - 9 h et 16 h - 18 h, mêmes horaires dans tous les quartiers |
| Dès maintenant | Priorité de 7 h sur les 15 stations saturées ; passage sur alerte pour les 54 stations en altitude |
| Premier mois | Première vague de relance des abonnés les plus à risque, avec mesure du taux de succès |
| Premier mois | Traitement prioritaire des abonnés qui ont signalé 2 incidents ou plus |
| Plus tard | Vérification sur place des petites stations les plus sollicitées, avant tout agrandissement |

**Visuel :** une frise chronologique.

**Notes de l'orateur :** « Rien dans ce plan ne demande d'investissement lourd. Il s'agit de réorganiser ce qui existe : les horaires des tournées, l'ordre des stations, et les relances des abonnés. »

---

## 13. Ce dont nous avons besoin pour chiffrer le gain complet

**Message clé :** quatre données de Citycycle permettraient de transformer ce plan en gain financier complet.

**Points :**
- **Le coût d'une intervention de rééquilibrage**, pour chiffrer l'économie de la nouvelle politique.
- **Le vrai prix des abonnements**, pour remplacer l'hypothèse de 100 €.
- **Des trajets datés et un relevé météo**, pour mesurer l'effet réel de la météo.
- **Le nombre de vélos présents dans chaque station**, pour fixer un objectif de disponibilité chiffré.

**Visuel :** aucun, ou 4 icônes.

**Notes de l'orateur :** « Nous avons été rigoureux : nous n'avons inventé aucun coût. Avec ces quatre informations, nous pourrons chiffrer en euros l'économie réalisée et fixer un objectif de disponibilité précis pour la collectivité. »

---

## 14. Ce qu'il faut retenir

**Message clé :** moins d'interventions au hasard, plus d'abonnés retenus, aucun investissement inutile.

**Points :**
- **Le bon moment :** 60 % des problèmes traités en concentrant les tournées sur 6 heures.
- **Le bon endroit :** priorité à 15 stations qui pèsent 27 % des interventions.
- **Les bons abonnés :** la moitié des partants touchée en contactant un tiers des abonnés, rentable sous 34 € par contact.
- **Le bon investissement :** pas de nouvelle station sans preuve.

**Notes de l'orateur :** « Notre conviction : la délégation se garde en plaçant mieux nos ressources, pas en en ajoutant. Merci. »
