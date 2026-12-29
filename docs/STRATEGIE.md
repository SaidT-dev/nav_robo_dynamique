# Stratégie hybride B+A — comprendre et défendre le travail

Ce document explique la stratégie retenue pour le projet : **B** = recherche
initiale anytime, **A** = replanification par réparation locale avec repli sur
un calcul global. Les chiffres de la section 6 sont repris tels quels des
fichiers `audit/RESULTATS*.md` ; chaque tableau indique son fichier source.

## 1. Le problème de départ et les faiblesses d'un A* seul

Le robot doit rejoindre l'arrivée sur une grille 100×100, avec des obstacles
fixes puis des obstacles qui apparaissent et disparaissent pendant le
déplacement. Un calcul A* exact seul a trois faiblesses dans ce cadre :

1. **Temps long quand la grille est dense** : A* exact peut dépasser la limite
   de calcul avant d'avoir trouvé un chemin complet. Il ne rend alors qu'un
   chemin partiel, inutilisable pour piloter le robot jusqu'à l'arrivée.
2. **Recalcul coûteux à chaque blocage** : dès qu'un obstacle tombe sur le
   chemin, relancer un A* global explore toute la grille même si le détour
   utile est court et local.
3. **Pas de compromis explicite entre vitesse et optimalité** : soit on attend
   l'optimum, soit on subit un chemin partiel ; on ne peut pas accepter un
   petit détour pour continuer à avancer tout de suite.

La stratégie B+A répond aux trois points : B fournit vite un chemin complet
avec une borne d'écart à l'optimum, A répare localement les blocages courants
et laisse le calcul global traiter les cas difficiles.

## 2. La stratégie B+A en un schéma et en 5 phrases

```text
                 recherche initiale (B)
  grille  ---->  Anytime : A* pondéré w = 3, 2, 1.5, 1
                 une seule échéance partagée
                        |
                        v
                 chemin complet (borne w x optimal)
                        |
                        v
  obstacle apparaît  ->  réparation locale (A)
  sur le chemin          BFS borné, détour <= (1 + 10 %) x ancien chemin
                        |
                 accepté ? ---- oui ----> chemin réparé, le robot avance
                        |
                        non
                        v
                 repli : recherche globale bornée
                 (algorithme choisi, relance F-034 si timeout sans chemin)
```

1. On lance d'abord une recherche anytime qui essaie vite un chemin complet
   avec un poids fort, puis raffine vers l'optimum si le budget le permet.
2. Quand un obstacle apparaît sur le chemin pendant le déplacement, on tente
   d'abord un petit détour local au lieu de refaire toute la recherche.
3. Le détour n'est accepté que s'il ne dépasse pas 10 % de l'ancien chemin
   restant ; sinon on retombe sur la recherche globale.
4. Les obstacles qui disparaissent restent traités par un recalcul global,
   car une case libérée peut raccourcir le trajet.
5. L'interface affiche la méthode utilisée (réparation locale ou recalcul
   global) et le nombre de nœuds associés, sans popup bloquant.

## 3. B — la recherche initiale anytime

`anytime.py` enchaîne des passes d'A* pondéré `f = g + w × h`, avec
l'heuristique de Manhattan et les poids décroissants
`ANYTIME_WEIGHTS = (3.0, 2.0, 1.5, 1.0)` définis dans `config.py`.

- Une passe de poids `w` garantit une longueur **au plus `w ×` la longueur
  optimale** : c'est la borne `w × optimal`. Le poids 3 donne donc un chemin
  complet vite, le poids 1.5 un chemin plus court, et le poids 1 est l'A*
  exact.
- **Une seule échéance est partagée** par toutes les passes : le budget total
  ne se multiplie pas par le nombre de passes. L'horloge est vérifiée tous les
  `TIMEOUT_CHECK_EVERY = 256` nœuds.
- `run_anytime` retourne comme `run_astar` :
  `(chemin, durée_ms, nœuds_explorés, temps_dépassé)`. Le détail
  `run_anytime_detailed` ajoute `AnytimeDetails(weight, passes)` avec la borne
  du chemin retourné et la liste des passes (poids, longueur, nœuds, durée).
- Si la première passe est coupée avant tout chemin complet, on retourne un
  chemin partiel avec `temps_dépassé = True` (comportement d'A*, relance F-034
  conservée). Si une passe ultérieure est coupée, le meilleur chemin complet
  déjà trouvé est conservé avec `temps_dépassé = False`.
- Les nœuds explorés sont la somme des passes. L'algorithme s'arrête aussi dès
  que la longueur vaut la distance de Manhattan (chemin prouvé optimal).

## 4. A — la réparation locale et ses replis

`simulation.repair_path` répare un chemin complet bloqué par un ou plusieurs
obstacles apparus :

- On prend comme ancre la dernière case libre avant la première case bloquée
  (ou la position du robot si la case suivante est bloquée).
- Un BFS local 4 directions, à coût unitaire, cherche une case libre du chemin
  située après le dernier blocage. Il est borné à
  `REPAIR_MAX_EXPANSIONS = 400` nœuds développés et minimise
  préfixe + détour + suffixe.
- Les cases du préfixe déjà parcouru et la case du robot sont interdites dans
  le BFS, sauf l'ancre, pour éviter un chemin avec cases répétées ou un
  demi-tour.
- **Critère d'acceptation `+10 %`** : le détour est accepté si sa longueur
  totale reste `<= (1 + REPAIR_MARGIN) ×` la longueur de l'ancien chemin
  restant, avec `REPAIR_MARGIN = 0.10` dans `config.py`. Sinon on renvoie
  `None` et on passe au repli.

**Garantie.** Quand un obstacle apparaît, l'ancien chemin optimal est une
borne basse du nouvel optimal (on retire des cases libres : le nouvel optimal
ne peut pas être plus court). Accepter un chemin réparé à `1,10 ×` l'ancien
chemin donne donc une longueur `<= 1,10 ×` le nouvel optimal. Si l'ancien
chemin venait de l'anytime avec une borne `w`, la garantie devient
`1,10 × w ×` optimal.

**Cas de repli sur la recherche globale** : chemin vide ou partiel, arrivée
bloquée, aucun recollement trouvé, budget de 400 expansions atteint, détour
qui exige un retour en arrière dans le préfixe, ou détour dépassant la marge
de 10 %. Les obstacles qui disparaissent ne passent pas par `repair_path` :
`freed_cells_need_replan` (F-033) déclenche un recalcul global.

## 5. Ce que l'on a changé dans chaque fichier

Tableau tiré de `git log` et de `audit/CHANGES.md` (commits des lots 15 à 17) :

| Fichier | Modification | Source (git log / CHANGES.md) |
|---|---|---|
| `config.py` | Ajout de `ANYTIME_WEIGHTS = (3.0, 2.0, 1.5, 1.0)` ; `REPAIR_MARGIN = 0.10`, `REPAIR_MAX_EXPANSIONS = 400` ; constantes de relance F-034, obstacles carrés, géométrie | `df0f5c3`, `c944abc`, `a185658`, `50b3538`, CHANGES LOT 15/16/16 bis |
| `anytime.py` | Nouveau module sans Tk : passes d'A* pondéré, échéance partagée, `run_anytime`, `run_anytime_detailed`, `AnytimeDetails`, `Pass` | `df0f5c3` ; CHANGES F-038 |
| `pathfinding.py` | A* de référence inchangé au LOT 17 ; tas `(f, -g, case)` et `explored_out` des lots précédents | `e2a7842`, `85b697d` ; CHANGES F-030/F-037 |
| `simulation.py` | `repair_path` (BFS local, marge, préfixe interdit, arrêt anticipé), `refreshed_path` avec `repair`/`stats`, `repair_status_message`, `explored` du repli global | `c944abc`, `a185658`, `fbeac45`, `7075af6` ; CHANGES LOT 16, 16 bis, 17 |
| `algorithms.py` | Registre `RUNNERS` avec `Anytime` ; `DEFAULT_ALGORITHM = "Anytime"` au LOT 17, A* reste au menu | `df0f5c3`, `5087b13` ; CHANGES F-038, LOT 17 |
| `ui.py` | Case « Réparation locale » cochée par défaut, `repair=`/`stats=` dans les appels `refreshed_path`, métrique « Méthode », message d'état `repair_status_message`, remise à coché au reset | `d13e9c7` ; CHANGES LOT 17 |
| `scenario.py` | Lecture/validation/écriture JSON, algorithme validé contre `ALGORITHMS` (accepte donc Anytime) | `1d2ee36` ; CHANGES F-026 |
| `scenarios/n4_hybride.json` | Scénario 100×100, 15 % d'obstacles, aléatoire actif, `Anytime`, 1 ms, graine `20261203` | `f4d51a6` ; CHANGES LOT 17 |
| `benchmark.py` | Mesures A*/BFS/Dijkstra/Greedy et option `--limits` A*/Anytime | `58eb41f`, `42c7335` ; CHANGES F-015, LOT 15 |
| `benchmark_replan.py` | Mesures réparation locale / repli global, colonne ratio expansions locales après/400 | `f915e69`, `62df36b` ; CHANGES LOT 16, 16 bis |
| `strategy.py` | Boucle de simulation complète extraite du test de robustesse, sans Tk | `56dc0e0` ; CHANGES LOT 17 |
| `benchmark_strategie.py` | Benchmark CLI de la stratégie complète (3 configurations, budgets 2 et 100 ms) | `56dc0e0` ; CHANGES LOT 17 |
| `tests/` | Tests anytime, réparation, intégration UI, scénario N4, robustesse via `strategy.simulate_loop` | `0892d87`, `df0f5c3`, `d13e9c7`, `f4d51a6`, `56dc0e0` ; CHANGES LOT 15-17 |
| `docs/STRATEGIE.md` | Ce document | CHANGES LOT 17 |

## 6. Résultats chiffrés (repris des fichiers `audit/RESULTATS*.md`)

### 6.1 `audit/RESULTATS.md` — comparaison des algorithmes classiques

Source : `audit/RESULTATS.md` (date 2026-11-15, graine 20261115, 20 grilles
utilisables par cas, 9 grilles exclues sur 189 tirages, limite 10000 ms).
Extrait :

| Taille | Densité | Algorithme | Temps moy. (ms) | Longueur moy. | Nœuds moy. | Timeouts |
|---|---:|---|---:|---:|---:|---:|
| 100x100 | 10 % | A* | 1.909 | 198.0 | 571.5 | 0 |
| 100x100 | 10 % | BFS | 14.331 | 198.0 | 8999.8 | 0 |
| 100x100 | 10 % | Dijkstra | 24.874 | 198.0 | 8999.8 | 0 |
| 100x100 | 10 % | Greedy | 0.592 | 215.5 | 223.9 | 0 |
| 100x100 | 20 % | A* | 3.066 | 198.1 | 944.6 | 0 |
| 100x100 | 20 % | Greedy | 0.674 | 232.6 | 271.1 | 0 |

### 6.2 `audit/RESULTATS_ANYTIME.md` — A* contre Anytime par budget

Source : `audit/RESULTATS_ANYTIME.md` (date 2026-12-29, graine 20261115,
20 grilles utilisables par cas, 7 grilles exclues sur 127 tirages). Extrait :

| Taille | Densité | Budget (ms) | Algorithme | Complètes | Part complètes | Ratio moy. | Ratio max | Temps moy. (ms) | Passes terminées (moy.) |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 100x100 | 10 % | 1 | A* | 8/20 | 40.0 % | 1.000 | 1.000 | 1.565 | 0.40 |
| 100x100 | 10 % | 1 | Anytime | 20/20 | 100.0 % | 1.079 | 1.131 | 1.610 | 1.95 |
| 100x100 | 20 % | 1 | A* | 2/20 | 10.0 % | 1.000 | 1.000 | 1.615 | 0.10 |
| 100x100 | 20 % | 1 | Anytime | 20/20 | 100.0 % | 1.135 | 1.202 | 1.565 | 1.20 |
| 100x100 | 20 % | 20 | A* | 20/20 | 100.0 % | 1.000 | 1.000 | 3.013 | 1.00 |
| 100x100 | 20 % | 20 | Anytime | 20/20 | 100.0 % | 1.000 | 1.000 | 6.097 | 4.00 |
| 100x100 | 20 % | 100 | A* | 20/20 | 100.0 % | 1.000 | 1.000 | 3.002 | 1.00 |
| 100x100 | 20 % | 100 | Anytime | 20/20 | 100.0 % | 1.000 | 1.000 | 6.098 | 4.00 |
| 200x200 | 20 % | 2 | A* | 0/20 | 0.0 % | 0.000 | 0.000 | 2.609 | 0.00 |
| 200x200 | 20 % | 2 | Anytime | 20/20 | 100.0 % | 1.163 | 1.241 | 2.623 | 1.00 |

### 6.3 `audit/RESULTATS_REPARATION.md` — réparation locale contre repli global

Source : `audit/RESULTATS_REPARATION.md` (date 2026-12-30, graine 20261115,
20 grilles utilisables par cas, 52 grilles exclues sur 652 tirages, limite
A* global 10000 ms). Extrait :

| Taille | Densité | Obst. | Grilles | Réparées locales | Repli global | Expans. locales | Ratio exp. locales (après/400) | Expans. repli global | Expans. A* global | Temps repair=True (ms) | Temps repair=False (ms) | Ratio long. moy. | Ratio long. max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 100x100 | 10 % | 1 | 20 | 18/20 | 2 | 400.0 | 1.000 | 884.5 | 665.0 | 0.843 | 2.291 | 1.008 | 1.020 |
| 100x100 | 30 % | 3 | 20 | 10/20 | 10 | 393.1 | 0.983 | 1966.6 | 1647.2 | 3.579 | 5.214 | 1.007 | 1.060 |
| 200x200 | 10 % | 1 | 20 | 20/20 | 0 | 385.9 | 0.965 | - | 1980.3 | 0.651 | 7.479 | 1.004 | 1.005 |
| 200x200 | 30 % | 5 | 20 | 9/20 | 11 | 400.0 | 1.000 | 6842.6 | 6443.6 | 13.602 | 22.777 | 1.010 | 1.050 |

### 6.4 `audit/RESULTATS_STRATEGIE.md` — simulation complète B+A

Source : `audit/RESULTATS_STRATEGIE.md` (date 2026-12-30, graine 20261115,
100×100, 20 grilles par cas, obstacles de taille 2, 2 cases par tick, 800 pas
maximum, 0 grille exclue sur 40 tirages, budgets 2 et 100 ms). Tableau
complet des 12 lignes :

| Densité | Budget (ms) | Configuration | Arrivées | Pas moy. | Replan. moy. | Part locale | Temps calcul cumulé moy. (ms) | Arrêts aucun chemin | Arrêts temps insuffisant | Ratio long. parcourue / optimale initiale |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 % | 2 | A*, repair=False | 20/20 | 194.7 | 9.4 | 0.000 | 18.879 | 0 | 0 | 1.024 |
| 10 % | 2 | A*, repair=True | 20/20 | 203.9 | 9.8 | 0.836 | 8.988 | 0 | 0 | 1.073 |
| 10 % | 2 | Anytime, repair=True | 20/20 | 209.6 | 10.1 | 0.846 | 9.949 | 0 | 0 | 1.103 |
| 10 % | 100 | A*, repair=False | 20/20 | 194.0 | 9.4 | 0.000 | 33.431 | 0 | 0 | 1.021 |
| 10 % | 100 | A*, repair=True | 20/20 | 204.4 | 9.7 | 0.861 | 9.802 | 0 | 0 | 1.075 |
| 10 % | 100 | Anytime, repair=True | 20/20 | 204.4 | 9.7 | 0.861 | 13.254 | 0 | 0 | 1.075 |
| 20 % | 2 | A*, repair=False | 20/20 | 193.1 | 8.2 | 0.000 | 16.861 | 0 | 0 | 1.016 |
| 20 % | 2 | A*, repair=True | 20/20 | 196.0 | 8.7 | 0.509 | 13.364 | 0 | 0 | 1.032 |
| 20 % | 2 | Anytime, repair=True | 20/20 | 213.8 | 10.3 | 0.772 | 11.964 | 0 | 0 | 1.125 |
| 20 % | 100 | A*, repair=False | 19/20 | 185.7 | 7.6 | 0.000 | 17.910 | 1 | 0 | 1.013 |
| 20 % | 100 | A*, repair=True | 19/20 | 190.2 | 7.5 | 0.755 | 10.111 | 1 | 0 | 1.038 |
| 20 % | 100 | Anytime, repair=True | 19/20 | 190.2 | 7.5 | 0.755 | 14.397 | 1 | 0 | 1.038 |

## 7. Limites mesurées

- **La réparation locale perd des cas à forte densité** :
  `audit/RESULTATS_REPARATION.md` donne 10/20 réparations locales et 10 replis
  globaux pour 100×100 à 30 % avec obstacle 3, et 9/20 locales contre 11
  replis pour 200×200 à 30 % avec obstacle 5.
- **L'arrêt anticipé a peu d'effet sur les grands chemins** :
  `audit/RESULTATS_REPARATION.md` montre un ratio expansions locales
  après/400 de 1.000 (400,0 expansions) pour 100×100 à 10 % obstacle 1, 0.920
  (368,1) pour l'obstacle 2, et 0.965 (385,9) pour 200×200 à 10 % obstacle 1 :
  beaucoup de cas restent proches du plafond de 400.
- **L'anytime n'apporte rien quand le budget est confortable** :
  `audit/RESULTATS_ANYTIME.md` donne à 100×100 et 10 % : à 20 ms, A* finit en
  1.861 ms avec ratio 1.000 et Anytime en 4.457 ms avec ratio 1.000 ; à 100 ms,
  1.858 ms contre 4.458 ms, toujours ratio 1.000. Même constat à 20 % : 3.013 ms
  contre 6.097 ms à 20 ms, 3.002 ms contre 6.098 ms à 100 ms, ratio 1.000.
- **Une seule machine** : les quatre fichiers de résultats ont été produits sur
  `Linux-7.2.11-100.fc43.x86_64-x86_64-with-glibc2.42`, processeur
  `12th Gen Intel(R) Core(TM) i7-12700H (20 cœurs logiques)`, Python 3.14.8 ;
  les temps ne sont pas comparés sur une autre machine.
- **Grilles sans chemin exclues** : 9 sur 189 tirages dans
  `audit/RESULTATS.md`, 7 sur 127 dans `audit/RESULTATS_ANYTIME.md`, 52 sur 652
  dans `audit/RESULTATS_REPARATION.md`, 0 sur 40 dans
  `audit/RESULTATS_STRATEGIE.md`.
- **La réparation ne sert pas pour les obstacles qui disparaissent** : c'est
  une limite de conception, visible dans le code (`freed_cells_need_replan`,
  F-033) ; une case libérée peut raccourcir le chemin et impose un recalcul
  global, pas un détour local.

## 8. 15 questions d'oral et 3 modifications en direct

### Questions probables (réponse en 2 à 3 phrases)

1. **Pourquoi une stratégie hybride plutôt qu'un seul algorithme ?** Un A*
   seul peut manquer de temps pour finir sur une grande grille et recalcule
   toute la grille à chaque blocage. B+A rend vite un chemin complet avec
   Anytime, puis répare localement les blocages courants avec repli global si
   le détour est trop long.
2. **Pourquoi Anytime est-il l'algorithme par défaut au LOT 17 ?** Les mesures
   `audit/RESULTATS_ANYTIME.md` montrent qu'aux petits budgets Anytime rend
   beaucoup plus de chemins complets qu'A* (par exemple 100×100 à 20 % et 1 ms :
   20/20 contre 2/20). A* reste au menu comme référence d'optimalité.
3. **Que garantit le poids `w` d'une passe anytime ?** Avec l'heuristique de
   Manhattan admissible et un coût de pas unitaire, une passe de poids `w`
   rend une longueur au plus `w ×` la longueur optimale. Le poids 1 correspond
   à l'A* exact.
4. **Pourquoi des poids décroissants 3, 2, 1.5, 1 ?** Le poids 3 trouve vite un
   chemin complet utilisable pour lancer le robot, puis les passes plus
   précises améliorent la longueur si le budget reste disponible. On termine
   par `w = 1` pour obtenir l'optimum quand le temps le permet.
5. **Pourquoi une seule échéance partagée ?** Parce que le budget total doit
   rester borné par `time_limit_ms` : on ne veut pas multiplier le temps par le
   nombre de passes. L'horloge est lue tous les 256 nœuds pour limiter son
   coût.
6. **Que se passe-t-il si une passe est interrompue ?** Si la première passe
   est coupée avant tout chemin complet, on renvoie un chemin partiel avec
   `temps_dépassé = True`, comme A*, pour déclencher la relance F-034. Si une
   passe ultérieure est coupée, on garde le meilleur chemin complet déjà trouvé
   avec `temps_dépassé = False`.
7. **Pourquoi réparer localement au lieu de relancer A* ?** Un petit détour
   coûte au plus 400 expansions dans un BFS local, au lieu d'explorer toute la
   grille. Cela réduit le temps de calcul cumulé, comme le montrent les
   résultats de `audit/RESULTATS_STRATEGIE.md`.
8. **Pourquoi accepter un détour jusqu'à +10 % ?** La marge de 10 % laisse
   passer les petits contournements locaux sans accepter un détour beaucoup
   plus long. Au-delà, le repli sur la recherche globale retrouve un chemin de
   meilleure qualité.
9. **Quelle est la garantie de la marge de 10 % ?** Quand un obstacle
   apparaît, l'ancien chemin optimal est une borne basse du nouvel optimal.
   Accepter à `1,10 ×` l'ancien chemin garantit donc `1,10 ×` le nouvel
   optimal ; si l'ancien venait de l'anytime avec une borne `w`, la garantie
   devient `1,10 × w ×` optimal.
10. **Quels cas déclenchent le repli global ?** Un chemin vide ou partiel, une
    arrivée bloquée, aucun recollement, le plafond de 400 expansions, un
    détour qui exige un retour dans le préfixe, ou un détour au-delà de la
    marge.
11. **Pourquoi interdire le préfixe et la case du robot dans le BFS local ?**
    Sinon le détour peut repasser par une case déjà parcourue ou faire
    demi-tour, ce qui produit un chemin avec cases répétées. Le BFS interdit ces
    cases sauf l'ancre ; si revenir en arrière est nécessaire, on laisse A*
    global replanifier.
12. **Pourquoi un BFS limité à 400 expansions ?** La réparation doit rester
    un coût local borné et prévisible. Si le détour demandé est plus grand, il
    n'est plus vraiment local : le repli global est préférable.
13. **Pourquoi les obstacles qui disparaissent ne sont-ils pas réparés ?** Une
    case libérée peut percer un mur et raccourcir le chemin, ce n'est pas un
    simple contournement local. La règle F-033 déclenche donc un recalcul
    global dès qu'une case est libérée et qu'un chemin existe.
14. **Que montre le benchmark de la stratégie complète ?** À 100×100 et 10 %
    avec budget 100 ms, il mesure par exemple 33.431 ms de calcul cumulé moyen
    avec A* sans réparation contre 9.802 ms avec A* et réparation locale, pour
    une part locale de 0.861 et un ratio de longueur de 1.075 contre 1.021.
    Il montre aussi le compromis : on gagne du temps et on accepte des trajets
    un peu plus longs.
15. **Quelles sont les limites de la stratégie ?** La réparation locale perd
    des cas à forte densité, l'arrêt anticipé du BFS a peu d'effet sur les
    grands chemins, et Anytime ne bat pas A* quand le budget est confortable.
    Les résultats viennent d'une seule machine et les grilles sans chemin sont
    exclues et comptées.

### Trois modifications probables en direct

1. **Changer la marge de 10 %** : dans `config.py`, `REPAIR_MARGIN` (par
   exemple 0.10 → 0.0 ou 0.20), puis relancer `tests/test_reparation.py` et
   `benchmark_replan.py` ; une marge plus grande accepte plus de réparations
   locales, une marge nulle n'accepte que les détours de même longueur.
2. **Changer les poids anytime** : dans `config.py`, `ANYTIME_WEIGHTS = (3.0,
   2.0, 1.5, 1.0)` (par exemple `(2.0, 1.0)`), puis relancer
   `tests/test_anytime.py` et `benchmark.py --limits 1,2,5,20,100` ; la borne
   `w × optimal` et le nombre de passes changent.
3. **Changer la limite de temps** : dans `config.py`, `TIME_LIMIT_MS` (100 ms
   par défaut), ou dans l'interface le curseur « Limite de calcul (ms) » ; pour
   la démonstration N4, la valeur est aussi dans `scenarios/n4_hybride.json`
   (`time_limit_ms`). Relancer `tests/test_temps.py` et `main.py` pour voir
   l'effet sur les chemins complets et les messages de dépassement.
