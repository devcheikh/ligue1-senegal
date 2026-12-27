# Ligue 1 sénégalaise 2026-2027 : tableau de bord

Suivi du championnat journée par journée : classement, course au titre, fiche par équipe,
points à domicile et à l'extérieur, simulation de la fin de saison.

La page est dans `index.html` : un seul fichier, sans serveur ni base de données.

![Points par match à domicile et à l'extérieur](domicile_exterieur.png)

## Ce que montrent les 11 premières journées

- 88 matchs : 28 victoires à domicile, 35 nuls, 25 victoires à l'extérieur.
- Recevoir rapporte 1,35 point par match, se déplacer 1,25 : l'écart est faible.
- L'ASC HLM et l'AJEL prennent 2,2 points par match à l'extérieur, contre 1 ou moins chez eux.

Onze journées restent un petit échantillon : ces constats peuvent changer.

## Fonctionnement

| Fichier | Rôle |
|---|---|
| `analyse.py` | Contrôle les données, calcule le classement, simule la fin de saison |
| `tableau_de_bord.py` et `modele.html` | Créent la page web |
| `graphique.py` | Crée l'image (Pillow et polices Windows nécessaires) |
| `test_analyse.py` | Tests automatiques |

**Contrôle des données.** Le script refuse les matchs en double, une équipe qui joue deux fois
dans une journée, les scores et les dates invalides. Il signale les noms de clubs trop proches.

**Simulation.** Les matchs restants sont joués 10 000 fois. Les buts suivent une loi de Poisson,
selon l'attaque et la défense de chaque équipe, ramenées vers la moyenne du championnat car
l'échantillon est petit. Blessures, transferts et pénalités ne sont pas pris en compte.

## Essayer

Python 3 suffit. `data/exemple.csv` contient des matchs **inventés** :

```
python analyse.py data/exemple.csv --sortie rapport_exemple.md
python -m unittest
```

Pour créer la page avec vos données, remplissez `data/matchs.csv` avec les mêmes colonnes,
puis lancez `python tableau_de_bord.py`.

## Sources

Résultats : [RSSSF](https://rsssf.org/tabless/sene2027.html) (Karel Stokkermans) pour les journées 1 à 5,
[Futbol24](https://www.futbol24.com/national/senegal/ligue-1/results) pour les suivantes.
Les données de matchs ne sont pas redistribuées ici. Les calculs sont personnels.
