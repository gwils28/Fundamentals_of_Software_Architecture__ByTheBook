# %% [markdown]
# # Chapitre 16 - Exercices
#
# [English version](../../en/16_space_based/16_exercises.ipynb)
#
# La partie A répond aux questions de discussion que le livre pose pour ce chapitre (reformulées ici). La partie B
# propose des exercices originaux sur Backbeat, qui suivent le plan **énoncé, rappels, solution, vérification, à
# retenir**. Cherchez d'abord seul, puis poursuivez la lecture.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A9 | Questions du livre | topologie, caches, collisions, fiche du style |
# | B1 | Refaire le calcul des collisions | deux formules, un ordre de grandeur |
# | B2 | Choisir un cache pour quatre données | décider donnée par donnée |
# | B3 | Préparer l'ouverture | élasticité et préchauffage |
# | B4 | Dimensionner la pompe | retard et perte de données |
# | B5 | Empêcher la double vente par du code | verrou optimiste |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch16_space_based as c16
from archkit.plotting import set_style, title, SEQ, BG, INK, RED, AMBER, GREEN
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. D'où vient le nom « basé sur l'espace » ?**
#
# De l'**espace de tuples** : une mémoire partagée dans laquelle plusieurs processeurs déposent et lisent des données,
# en parallèle, sans se connaître. Rien à voir avec l'astronomie, ni avec l'espace disque.
#
# **A2. Qu'est-ce qui distingue ce style de tous les autres ?**
#
# La **base de données ne participe pas** au traitement d'une requête. Les données utiles vivent en mémoire, dans des
# unités répliquées ; la base est mise à jour plus tard. Tous les autres styles attendent, à un moment ou à un autre,
# une base centrale ou une base de service.
#
# **A3. Quels sont les quatre éléments de l'intergiciel virtualisé ?**
#
# La grille de **messages** (répartir les requêtes), la grille de **données** (synchroniser les caches), la grille de
# **traitement** (enchaîner plusieurs unités, facultative) et le **gestionnaire de déploiement** (allumer et éteindre
# les unités). Pour retenir : *recevoir, partager, enchaîner, adapter*.
#
# **A4. À quoi sert un écrivain de données ?**
#
# Il lit les messages de la pompe et exécute les écritures en base. Il traduit aussi le contrat de la grille vers le
# schéma des tables, ce qui protège les unités d'un changement de base. Il confirme chaque message après l'écriture,
# pour ne rien perdre.
#
# **A5. Quand faut-il passer par le lecteur pour obtenir des données de la base ?**
#
# Dans trois cas : toutes les unités d'un même cache sont tombées ; elles ont toutes été redéployées ensemble ; on
# demande une donnée archivée qui n'est pas dans le cache. Le reste du temps, une nouvelle unité copie le cache d'une
# voisine. Un lecteur souvent sollicité est un signal d'alarme.
#
# **A6. Un petit cache augmente-t-il ou diminue-t-il le risque de collision ?**
#
# Il l'**augmente**. Moins il y a de lignes, plus deux mises à jour prises au hasard ont de chances de viser la même :
# la probabilité vaut $1/S$. Cas extrême : un compteur unique de billets restants, où *toutes* les mises à jour
# simultanées se heurtent.
#
# **A7. Quelle différence entre cache répliqué et cache distribué ? Lequel est habituel ici ?**
#
# Répliqué : chaque unité possède toutes les données et les autres sont prévenues en arrière-plan. C'est rapide et
# robuste, mais les copies divergent un court moment. Distribué : les données sont dans un cache extérieur, interrogé
# par le réseau. C'est cohérent, mais plus lent et sensible à la panne de ce cache. Le modèle **répliqué** est
# l'habitude du style ; le distribué prend le relais pour les données volumineuses ou très modifiées.
#
# **A8. Quelles sont les trois caractéristiques les mieux servies ?**
#
# La **réactivité**, la **scalabilité** et l'**élasticité** (5 sur 5 chacune). Toutes trois ont la même cause : plus
# rien de central à attendre.
#
# **A9. Pourquoi la testabilité est-elle si basse ?**
#
# Parce que le comportement intéressant n'apparaît que sous une charge énorme. Reproduire des dizaines de milliers
# d'utilisateurs, avec leur goût commun pour les mêmes sièges, coûte cher. Beaucoup d'équipes finissent par tester en
# production. On réduit le problème avec des simulations comme celles du cours, qui ne remplacent pas un vrai test.

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - Refaire le calcul des collisions
#
# **Énoncé.** Un système fait 20 mises à jour par seconde au total.
#
# a) Calculez les collisions par heure avec 5 unités, 50 000 lignes et 100 ms de réplication, selon la formule du
# livre puis selon celle du cours.
# b) Que devient le résultat avec 1 ms de réplication ? Avec 2 unités ? Avec 10 000 lignes ?
# c) Dans quel cas les deux formules racontent-elles des histoires différentes ?
#
# **Rappels.** Livre : $N \, U^2 \, RL / S$. Cours : $U^2 \, RL / S \times (N-1)/N$. Une heure compte 3 600 secondes.

# %%
for n, rows, rl in [(5, 50_000, 0.1), (5, 50_000, 0.001), (2, 50_000, 0.1), (5, 10_000, 0.1)]:
    book, mine = (3600 * f(20, n, rows, rl) for f in (c16.book_estimate, c16.collision_estimate))
    print(t("c16_x_row", n=n, s=fmt(rows, 0), rl=fmt(1000 * rl, 0), book=fmt(book, 2), mine=fmt(mine, 2)))

# %% [markdown]
# **Solution.**
#
# a) Livre : $5 \times 400 \times 0{,}1 / 50\,000 = 0{,}004$ par seconde, soit 14,4 par heure. Cours :
# $400 \times 0{,}1 / 50\,000 \times 0{,}8 = 0{,}00064$ par seconde, soit 2,3 par heure. Sur 72 000 mises à jour, les
# deux sont minuscules : la réplication convient.
#
# b) Réplication cent fois plus rapide : cent fois moins de collisions. Dix mille lignes : cinq fois plus. Les deux
# formules sont d'accord.
#
# c) Quand on passe de 5 à 2 unités. Le livre divise par 2,5 ; notre calcul passe de 0,8 à 0,5, soit une division par
# 1,6. L'écart grandit avec beaucoup d'unités.
#
# **Vérification.** La simulation du cours 2 suit la formule du cours, quand le débit total est fixé et les lignes
# également demandées. Si les 20 mises à jour par seconde sont celles **de chaque** unité, le total vaut $20N$ et les
# collisions croissent comme $N(N-1)$ : la formule du livre devient trop optimiste. Avant de calculer, demandez
# toujours « vingt par seconde, mais *où* ? ».
#
# > **À retenir.** Une formule d'architecte sert à trouver l'ordre de grandeur et le levier. Ici, le levier est la
# > latence de réplication, pas le nombre d'unités.
#
# ### Exercice B2 - Choisir un cache pour quatre données
#
# **Énoncé.** Pour chaque donnée, choisissez : cache répliqué, distribué (ou partitionné avec une unité responsable),
# ou pas de cache du tout.
#
# 1. Les photos et biographies des artistes : 8 000 fiches, modifiées une fois par semaine.
# 2. Le panier en cours de chaque spectateur : 40 000 paniers, chacun modifié par une seule personne.
# 3. Le nombre de places debout restantes : une seule ligne par concert, 500 mises à jour par seconde.
# 4. Dix ans d'historique d'achats : 90 millions de lignes, consultées par le service client.
#
# **Rappels.** Trois questions : est-ce gros ? est-ce souvent modifié ? combien coûte une réponse fausse ?

# %% [markdown]
# **Solution.**
#
# | # | Choix | Pourquoi |
# |---|---|---|
# | 1 | Répliqué | petit, presque immobile, une fiche en retard ne gêne personne |
# | 2 | Distribué ou partitionné par spectateur | pas de concurrence entre personnes, mais le même client peut arriver sur deux unités à la suite : il ne doit pas voir son panier disparaître |
# | 3 | Partitionné, une unité responsable | pire cas de collision : une ligne, énormément d'écritures, et vendre trop de places debout est un problème de sécurité |
# | 4 | Pas de cache | énorme et rarement lu ; à garder hors de la grille, dans un service classique |
#
# **Vérification.** Pour la donnée 3, avec 500 mises à jour par seconde, une réplication de 100 ms et 20 unités, notre
# formule donne $500^2 \times 0{,}1 \times 0{,}95 = 23\,750$ paires par seconde : plus de collisions que de ventes. Ce
# n'est plus un risque, c'est une certitude.
#
# > **À retenir.** Une astuce pour la donnée 3 : distribuer des **quotas**. Chaque unité reçoit 200 places à vendre
# > et n'a besoin de parler aux autres qu'en fin de lot. On échange un problème de cohérence contre un peu de gestion.
#
# ### Exercice B3 - Préparer l'ouverture
#
# **Énoncé.** L'ouverture amène 6 000 requêtes par seconde. Une unité en traite 250. Le responsable du budget demande :
# « Pourquoi 35 unités ? Et si on accélérait le démarrage plutôt que de tout allumer avant ? »
#
# a) Combien d'unités faut-il au minimum pour 6 000 requêtes par seconde ?
# b) Tracez l'attente maximale en fonction du nombre d'unités prêtes et du délai de démarrage.
# c) Que répondez-vous au responsable ?
#
# **Rappels.** Le gestionnaire de déploiement continue de réagir pendant l'ouverture : les unités prêtes ne servent
# qu'à tenir jusqu'à l'arrivée des renforts.

# %%
ready, delays = [2, 6, 12, 18, 24, 35], [10, 30, 60, 120]
waits = np.array([[c16.opening("planned", d, n)[0].wait.max() for n in ready] for d in delays])
fig, ax = plt.subplots(figsize=(8.6, 4))
ax.imshow(np.sqrt(waits), cmap=SEQ, aspect="auto")
for i in range(len(delays)):
    for j in range(len(ready)):
        dark = np.sqrt(waits[i, j]) > 0.55 * np.sqrt(waits.max())
        ax.text(j, i, fmt(waits[i, j], 0), ha="center", va="center", fontsize=11, color=BG if dark else INK)
ax.set_xticks(range(len(ready)), ready)
ax.set_yticks(range(len(delays)), delays)
ax.set_xlabel(t("c16_x_warm_x"))
ax.set_ylabel(t("c16_x_warm_y"))
ax.grid(False)
title(ax, t("c16_x_warm_title"), t("c16_x_warm_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) $6\,000 / 250 = 24$ unités, toutes occupées à 100 %. À 70 % d'utilisation, il en faut 35.
#
# b) Voir la figure. À partir de 24 unités prêtes, l'attente est nulle dans ce modèle, quel que soit le délai de
# démarrage. À l'inverse, un démarrage en 10 secondes réduit beaucoup l'attente même avec très peu d'unités.
#
# c) Les deux leviers existent et se combinent : 12 unités prêtes et un démarrage en 10 secondes donnent une attente de
# quelques secondes seulement. Mais 24 unités, c'est **sans marge** : notre modèle ignore le hasard. Dès que les
# arrivées sont irrégulières, une file se forme bien avant 100 % d'utilisation (chapitre 1). Les 11 unités de plus
# achètent cette marge.
#
# **Vérification.** Avec 2 unités prêtes et 60 secondes de délai, on retrouve les 55 secondes environ du cours 1.
#
# > **À retenir.** Accélérer le démarrage profite à tous les pics, même imprévus. Préchauffer ne sert que pour les
# > pics annoncés, mais donne un résultat immédiat. Une billetterie a la chance de connaître l'heure de ses pics.
#
# ### Exercice B4 - Dimensionner la pompe
#
# **Énoncé.** Les rapports lisent la base et tolèrent 30 secondes de retard.
#
# a) Combien d'écrivains faut-il, à 200 mises à jour par seconde chacun ?
# b) Un collègue propose une pompe en mémoire, « bien plus rapide ». Que perd-on si elle tombe pendant l'ouverture ?
#
# **Rappels.** Pendant le pic, 15 % des 6 000 requêtes modifient un siège, soit 900 mises à jour par seconde.

# %%
lags = {w: c16.pump(w).wait.max() for w in range(1, 7)}
enough = min(w for w, lag in lags.items() if lag <= c16.LIMITS["sync_s"])
print(t("c16_x_minwriters", n=enough, lag=fmt(lags[enough], 1)))
fig, ax = plt.subplots(figsize=(8.6, 4))
for writers, color in ((1, RED), (2, AMBER), (enough, GREEN)):
    flow = c16.pump(writers)
    x = (flow.times - c16.OPENS_AT) / 60
    label = t("c16_writers_1") if writers == 1 else t("c16_writers_n", n=writers)
    ax.plot(x, flow.backlog, color=color, label=t("c16_x_peak", name=label, n=fmt(flow.backlog.max(), 0)))
ax.legend(loc="upper left")
ax.set_xlabel(t("c16_minutes"))
ax.set_ylabel(t("c16_x_lost_y"))
title(ax, t("c16_x_lost_title"), t("c16_x_lost_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) Trois écrivains suffisent de justesse (retard maximal 29,4 secondes). C'est remarquable : trois écrivains traitent
# 600 mises à jour par seconde alors que le pic en amène 900. La file **étale** le pic dans le temps. En pratique on en
# prendrait quatre.
#
# b) On perd tout ce qui attend à cet instant : environ 17 700 mises à jour au pire moment avec trois écrivains, et
# plus de 125 000 avec un seul. Ce sont des sièges que la grille croit bloqués et que la base croit libres. Une file
# durable écrit sur disque : elle ajoute un peu de latence, **en arrière-plan**, là où personne n'attend.
#
# **Vérification.** Quand la capacité des écrivains dépasse 900 par seconde (cinq écrivains), la file doit rester vide.
# C'est bien le cas : `lags[5]` vaut 0.
#
# > **À retenir.** Dimensionner une file, c'est choisir un retard acceptable, pas suivre le pic. Et une file qui
# > contient la seule trace d'une vente doit être durable.
#
# ### Exercice B5 - Empêcher la double vente par du code
#
# **Énoncé.** Il reste une place. Les unités A et B lisent « 1 » dans un cache central, puis écrivent « 0 » toutes les
# deux. Le cache est unique et cohérent : pourquoi vend-on quand même deux billets ? Corrigez en utilisant
# `VersionedCache.put_if`, qui n'accepte une écriture que si personne n'a écrit depuis la lecture.
#
# **Rappels.** Un cache distribué supprime le retard de réplication. Il ne supprime pas le temps qui passe entre la
# lecture et l'écriture d'une même unité.

# %%
def sell(cache, checked):
    """Two units read, then both try to write. Returns the accepted purchases."""
    reads = [cache.get("seats") for _ in ("A", "B")]
    accepted = 0
    for value, version in reads:
        current = version if checked else cache.get("seats")[1]      # unchecked: ignore what happened in between
        accepted += cache.put_if("seats", value - 1, current)
    return accepted


print(t("c16_x_naive", sold=sell(c16.VersionedCache(seats=1), checked=False), stock=1))
cache = c16.VersionedCache(seats=1)
ok = sell(cache, checked=True)
print(t("c16_x_cas", ok=ok, ko=2 - ok, left=cache.get("seats")[0]))

# %% [markdown]
# **Solution.** L'erreur vient du schéma *lire, calculer, écrire* : entre la lecture et l'écriture de A, B a pu lire la
# même valeur. Le numéro de version transforme l'écriture en question : « écris 0 **si** rien n'a changé depuis ma
# lecture ». Le premier gagne, le second reçoit un refus, relit la valeur (0) et annonce « complet ».
#
# C'est un **verrou optimiste** : on parie que le conflit est rare et on vérifie à la fin. Le verrou *pessimiste*
# réserve la donnée avant de la lire : personne n'est refusé, mais tout le monde attend.
#
# **Vérification.** Avec `checked=False`, deux ventes pour une place. Avec `checked=True`, une vente et un refus.
#
# > **À retenir.** Un cache cohérent ne rend pas un traitement cohérent. Et l'optimisme a un coût sur un point chaud :
# > si cent clients visent le même siège, quatre-vingt-dix-neuf devront recommencer. Pour eux, une unité responsable
# > (cours 2, section 5) est plus efficace.
#
# **Retour aux cours** [1](16_lecture_1_removing_the_bottleneck.ipynb) et [2](16_lecture_2_caches_and_collisions.ipynb).
