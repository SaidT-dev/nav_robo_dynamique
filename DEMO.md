# Démonstration orale — 10 minutes

Objectif : montrer N1, N2, N3, la stratégie B+A (N4), puis comparer les algorithmes, sans dépendre
d'une manipulation improvisée. Tous les scénarios sont dans `scenarios/`.

## Préparation (avant l'oral)

1. Se placer dans le projet : `cd /home/lamine/Documents/Projects/nav_robot_dynamique`.
2. Lancer une fois `python3 tests/run_all.py` : tout doit être vert.
3. Lancer `python3 main.py` et vérifier que la fenêtre tient sur l'écran.
4. Garder ouverts : ce fichier, `audit/RESULTATS.md`, un terminal.
5. Fermer les autres applications pour éviter les ralentissements.
6. Vérifier que les quatre fichiers de `scenarios/` sont présents.

## Minutage

| Temps | Étape | Priorité |
|---|---|---|
| 0:00–1:00 | Présentation et lancement | obligatoire |
| 1:00–3:00 | N1 : mur fixe | obligatoire |
| 3:00–5:30 | N2 : obstacles aléatoires | obligatoire |
| 5:30–7:30 | N3 : timeout puis 100 ms | obligatoire |
| 7:30–8:45 | N4 : stratégie hybride B+A | obligatoire |
| 8:45–9:30 | Comparaison A*, BFS, Dijkstra, Greedy | souhaitée |
| 9:30–10:00 | Tests et conclusion | obligatoire |

## 0:00–1:00 — Présentation et lancement

**Action** : `python3 main.py`. Montrer la grille 100×100, le robot `●`, le
drapeau de départ `▶`, l'arrivée `◎`, le panneau de droite.

**Ce que le jury doit voir** : une grille de 10 000 cases, quatre directions,
les contrôles de mode, le choix d'algorithme, les curseurs vitesse et limite
de calcul, les boutons « Charger… » et « Sauvegarder… ».

**Plan B** : si la fenêtre ne s'ouvre pas, lancer
`python3 -c "import main"` pour distinguer une erreur d'import d'un problème
d'affichage, puis `python3 main.py` avec un terminal visible. Si Tk manque,
montrer `python3 tests/run_all.py` et les mesures de `audit/RESULTATS.md`.

## 1:00–3:00 — N1 : chemin valide avec un mur fixe

**Action** : « Charger… » → `scenarios/n1_mur_fixe.json`. Cliquer
« Calculer l'itinéraire (A*) ». Puis « Lancer l'Animation ».

**Ce que le jury doit voir** : un mur vertical sur la colonne 50, de la
ligne 0 à 79. La ligne orange part du robot, descend sous le mur, remonte vers
l'arrivée. Le robot suit la ligne. Les métriques affichent le temps de
calcul, la latence, les nœuds explorés, la longueur en cases et la distance
géométrique.

**Plan B** : si le chemin ne s'affiche pas, vérifier que le scénario est bien
chargé (départ `(2,2)`, arrivée `(97,97)`) et recliquer sur « Calculer ».
Si l'animation est trop lente, baisser la vitesse ; si elle est trop rapide,
la relancer. En dernier recours, montrer le même résultat avec
`python3 benchmark.py --sizes 100x100 --densities 0.1 --grids 1`, qui ne
dépend pas de Tk.

## 3:00–5:30 — N2 : obstacles qui apparaissent et disparaissent

**Action** : « Charger… » → `scenarios/n2_aleatoire_graine.json`. La case
« Obstacles aléatoires » est déjà cochée, la graine vaut `20261114`.
« Calculer », puis « Lancer l'Animation ».

**Ce que le jury doit voir** : un champ d'environ 10 % d'obstacles, une ligne
initiale valide, puis des cases qui changent toutes les 300 ms. Si un obstacle
tombe sur le chemin, la ligne est recalculée et reste valide ; si une case
libérée peut raccourcir le trajet, un recalcul ciblé a lieu. La graine rend
la suite reproductible.

**Plan B** : si le mouvement des obstacles rend la démonstration confuse,
décocher « Obstacles aléatoires » : le chemin et les obstacles déjà présents
restent affichés. Pour rejouer exactement la même suite, remettre la graine
`20261114` et cliquer sur `↺`. Si aucun recalcul n'est visible pendant la
fenêtre observée, attendre quelques ticks ou relancer le scénario ; le
comportement est prouvé par `tests/test_aleatoire.py`.

## 5:30–7:30 — N3 : temps borné, puis comparaison de limites

**Action** : « Charger… » → `scenarios/n3_dense_limite_courte.json`
(100×100, 30 % d'obstacles, limite 0 ms). Cliquer « Calculer » : le message
« Temps de calcul dépassé » apparaît et un chemin partiel peut être tracé.
Puis pousser le curseur « Limite de calcul (ms) » à 100 et recliquer
« Calculer ».

**Ce que le jury doit voir** : à 0 ms, la recherche s'arrête volontairement
tôt (le contrôle a lieu tous les 256 nœuds) ; le temps reste faible et le
message est explicite. À 100 ms, le chemin complet apparaît, avec le temps de
calcul et les nœuds explorés. Le curseur est relu à chaque calcul.

**Plan B** : si 100 ms ne suffit pas sur la machine de démonstration, monter
à 300 ou 1000 ms : la borne est paramétrable. Si le chemin partiel n'est pas
visible à 0 ms, c'est normal sur certaines grilles : insister sur le message
et le temps borné, puis passer directement à 100 ms. Ne jamais bloquer
l'oral sur ce point.

## 7:30–8:45 — N4 : stratégie hybride B+A

**Action** : « Charger… » → `scenarios/n4_hybride.json`. Le scénario est en
100×100, 15 % d'obstacles initiaux (graine `20261203`), obstacles aléatoires
actifs, algorithme `Anytime`, limite 1 ms. Vérifier que la case
« Réparation locale » est cochée. Cliquer « Calculer », puis « Lancer
l'Animation ».

**Ce que le jury doit voir** : Anytime rend un chemin complet en 1 ms
(414 nœuds, longueur 200 mesurés sur cette grille), alors qu'A* à 1 ms
dépasse la limite et ne renvoie qu'un chemin partiel (179 cases). Pendant
l'animation, la métrique « Méthode » affiche « réparation locale »,
« recalcul global » ou « - », et le message d'état indique le nombre de nœuds
de la réparation ou du repli, sans popup. Les obstacles aléatoires continuent
de changer ; un blocage local est réparé si le détour reste dans la marge de
10 %, sinon un recalcul global prend le relais.

**Plan B** : décocher « Réparation locale » pour comparer avec le repli
global systématique ; ou charger `n2_aleatoire_graine.json` si la grille N4
semble trop dense. Si l'affichage de la méthode n'apparaît pas, lancer
`python3 tests/run_all.py` : les tests d'intégration vérifient le câblage.
Consulter `docs/STRATEGIE.md` et `audit/RESULTATS_STRATEGIE.md` pour les
mesures de la simulation complète.

## 8:45–9:30 — Comparaison des algorithmes

**Action** : recharger `n1_mur_fixe.json`. Choisir successivement `A*`,
`BFS`, `Dijkstra`, puis `Greedy`, et cliquer « Calculer » à chaque fois.
Noter longueur et nœuds explorés. Ouvrir `audit/RESULTATS.md` pour les temps
moyens sur 20 grilles.

**Ce que le jury doit voir** : A*, BFS et Dijkstra trouvent la même longueur
optimale ; Greedy est plus rapide mais peut être plus long. A* explore
généralement moins de nœuds que BFS/Dijkstra grâce à l'heuristique de
Manhattan. Le benchmark confirme les ordres de grandeur sur 100×100, 200×200
et 500×500.

**Plan B** : si le direct est trop lent sur 100×100, utiliser le mur N1
(chemin évident) et ne comparer que longueur et nœuds. Si un algorithme
semble bloqué, baisser la limite à 100 ms : le timeout est prévu pour tous.
En dernier recours, projeter le tableau `audit/RESULTATS.md` et expliquer que
les mesures sont reproductibles avec la graine `20261115`.

## 9:30–10:00 — Tests et conclusion

**Action** : dans un terminal, `python3 tests/run_all.py`. Montrer le total
et le code retour 0.

**Ce que le jury doit voir** : tous les fichiers `test_*.py` lancés, le
nombre de tests passés par fichier, le total, et un code retour nul. Les
tests couvrent l'optimalité (oracle BFS), la caractérisation, les nœuds
explorés, le timeout, les obstacles aléatoires, l'état unique du chemin, le
rendu et les scénarios.

**Plan B** : si un test échoue, ne pas le masquer : lire le nom du test et
expliquer la limite observée. Les tests sans Tk restent exécutables même si
l'affichage est indisponible.

## Phrases de secours

- « Le recalcul est déclenché uniquement si le chemin est bloqué ou si une
  case libérée peut réellement le raccourcir. »
- « La limite de 100 ms est une borne souple : l'horloge est vérifiée tous
  les 256 nœuds pour ne pas payer `perf_counter` à chaque expansion. »
- « Manhattan est admissible parce que les déplacements sont orthogonaux et
  de coût 1. »
- « En cas de timeout, on renvoie un chemin partiel vers le nœud le plus
  proche de l'arrivée plutôt que de bloquer l'interface. »
- « Aucun test existant n'est modifié par les scénarios : le format JSON est
  testé sans Tk. »
