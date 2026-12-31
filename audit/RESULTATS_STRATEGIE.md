# Résultats de la stratégie hybride B+A en simulation

- Date : 2026-12-30
- Machine : Linux-7.2.11-100.fc43.x86_64-x86_64-with-glibc2.42
- Processeur : 12th Gen Intel(R) Core(TM) i7-12700H (20 cœurs logiques)
- Python : 3.14.8
- Graine : 20261115
- Taille : 100x100
- Densités : 10 %, 20 %
- Grilles utilisables par cas : 20
- Taille des obstacles : 2
- Cases modifiées par tick : 2
- Pas maximum par simulation : 800
- Budgets testés (ms) : 2, 100
- Configurations : (1) A*, repair=False ; (2) A*, repair=True ; (3) Anytime, repair=True
- Grilles sans chemin exclues : 0 (sur 40 tirages)
- Référence de longueur : plus court chemin BFS initial.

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

Lecture : « Arrivées » compte les simulations où le robot atteint l'arrivée en 800 pas au plus. « Pas moy. » et « Replan. moy. » sont les moyennes par grille sur les 20 grilles. « Part locale » est le rapport réparations locales / replanifications (locale ou globale) ; il vaut « - » sans replanification. Le temps cumulé mesure les appels à `refreshed_path` (réparation et recherche globale comprises), moyenné par grille. « Arrêts aucun chemin » et « Arrêts temps insuffisant » comptent les simulations arrêtées par ces messages. Le ratio est le nombre de pas du trajet divisé par la longueur optimale BFS de la grille initiale, moyenné sur les arrivées ; il vaut « - » sans arrivée.

| Densité | Grilles exclues | Tirages |
|---|---:|---:|
| 10 % | 0 | 20 |
| 20 % | 0 | 20 |
