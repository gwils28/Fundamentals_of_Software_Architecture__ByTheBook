# %% [markdown]
# # Chapitre 16 - Cours 2 : caches, collisions et choix du style
#
# [English version](../../en/16_space_based/16_lecture_2_caches_and_collisions.ipynb)
#
# Le [cours 1](16_lecture_1_removing_the_bottleneck.ipynb) a retiré la base du chemin des requêtes. Les données vivent
# désormais en plusieurs exemplaires. Vingt copies du plan de salle, c'est vingt chances de vendre le même siège deux
# fois. Ce cours mesure ce risque, puis montre comment le réduire et quand renoncer.
#
# Plan :
# 1. Trois façons d'organiser le cache
# 2. La collision : deux ventes qui s'effacent
# 3. Estimer les collisions, puis vérifier
# 4. Le vrai problème : tout le monde veut les mêmes sièges
# 5. Le remède : une unité responsable par siège
# 6. Données, cloud, gouvernance, équipes
# 7. Fiche du style et alternatives
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 16. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import ch16_space_based as c16
from archkit import styles
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, INK, INK2, PRIMARY, SECONDARY
set_style()

# %% [markdown]
# ## 1. Trois façons d'organiser le cache
#
# - **Répliqué** : chaque unité possède toutes les données. Une mise à jour est envoyée aux autres en arrière-plan.
# - **Distribué** : les données vivent dans un cache central, que les unités interrogent par le réseau.
# - **De proximité** (*near cache*) : un cache central, plus un petit extrait local des données les plus demandées.

# %%
fig, axes = plt.subplots(1, 3, figsize=(13, 4.3))
for ax, model in zip(axes, ("replicated", "distributed", "near")):
    d = Diagram(5.6, 5.2, title=t(f"c16_model_{model}"), subtitle=t(f"c16_md_{model}"), ax=ax)
    units, stores = [], []
    for i, x in enumerate((1.25, 4.35)):
        units.append(d.box(x, 4.4, t("c16_u", n=i + 1), w=1.9, h=0.8, kind="primary"))
        if model != "distributed":
            text = t("c16_all_rows") if model == "replicated" else t("c16_some_rows", n=i + 1)
            stores.append(d.box(x, 2.9, text, w=1.9, h=0.8 if model == "replicated" else 0.6, kind="accent"))
            d.arrow(units[i], stores[i])
    if model == "replicated":
        d.arrow(*stores, t("c16_replication"), style="<|-|>", ls="--", color=AMBER, curve=0.55, text_offset=(0, -0.45),
                src="bottom", dst="bottom")
    else:
        central = d.db(2.8, 1.0, t("c16_central"), w=2.4, h=1.3, kind="accent")
        for part in (units if model == "distributed" else stores):
            d.arrow(part, central, src="bottom", dst="top")
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# Soumettons les trois au même trafic : 8 unités, 5 000 lignes dont quelques-unes très demandées, 2 000 opérations par
# seconde dont 5 % d'écritures. Une lecture locale prend 0,05 ms, une lecture par le réseau 1,5 ms, la réplication
# 100 ms. L'extrait local contient 500 lignes ; quand il est plein, on retire la ligne la moins récemment lue. Il
# n'est **pas prévenu** des changements faits par les autres unités.

# %%
models = ["replicated", "distributed", "near"]
runs = [c16.cache_model(m, np.random.default_rng(1)) for m in models]
fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.7))
panels = [([r.latency_ms for r in runs], 2), ([100 * r.stale for r in runs], 0), ([r.rows_per_unit for r in runs], 0)]
for i, (ax, (values, digits)) in enumerate(zip(axes, panels), 1):
    ax.bar(range(3), values, color=[GREEN, BLUE, AMBER], width=0.6)
    for x, v in enumerate(values):
        ax.annotate(fmt(v, digits), (x, v), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=10,
                    color=INK)
    ax.set_xticks(range(3), [t(f"c16_model_{m}") for m in models])
    ax.set_yticks([])
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.margins(y=0.15)
    title(ax, t(f"c16_cm_t{i}"), t(f"c16_cm_s{i}"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Aucun modèle ne gagne les trois images.
#
# - Le cache **répliqué** est trente fois plus rapide, mais 7 % des lectures renvoient une valeur déjà dépassée (les
#   lignes très lues sont aussi les plus modifiées), et chaque unité porte tout en mémoire.
# - Le cache **distribué** dit toujours la dernière valeur, au prix d'un aller-retour réseau. Et s'il tombe, plus
#   personne ne lit rien : c'est un point de défaillance unique, à doubler.
# - Le cache **de proximité** semble un bon milieu, mais ici un tiers des lectures sont périmées : chaque unité a son
#   propre extrait, et ils divergent. La vitesse aussi varie d'une unité à l'autre. Richards et Ford le déconseillent
#   dans ce style. Des messages d'invalidation réduiraient fortement ce chiffre, au prix d'un trafic de plus.
#
# | Critère | Répliqué | Distribué |
# |---|---|---|
# | Priorité | vitesse, résistance aux pannes | cohérence |
# | Taille des données | petite (repère du livre : moins de 100 Mo) | grande (plus de 500 Mo) |
# | Rythme des mises à jour | lent | rapide |
# | Exemples chez Backbeat | programme, tarifs, plans de salle | profils clients, billets restants |
#
# Ce choix se fait **donnée par donnée**, pas une fois pour tout le système. La carte ci-dessous l'automatise, avec
# l'estimation de collisions que nous allons démontrer à la section 3.

# %%
rows, rates = np.logspace(2, 7.5, 300), np.logspace(-2, 3.5, 300)
xx, yy = np.meshgrid(rows, rates)
region = np.where(xx > c16.ROWS_100_MB, 2, np.where(c16.collision_share(yy, 20, xx, 0.1) > c16.MAX_SHARE, 1, 0))
fig, ax = plt.subplots(figsize=(9.5, 5.2))
ax.pcolormesh(rows, rates, region, cmap=ListedColormap([PRIMARY[100], "#F2DAD8", "#DCE6F1"]), shading="nearest",
              rasterized=True)
ax.set_xscale("log")
ax.set_yscale("log")
for name, (size, rate) in c16.DATASETS.items():
    ax.scatter([size], [rate], s=70, color=INK, zorder=4)
    ax.annotate(t(f"c16_d_{name}"), (size, rate), xytext=(8, 7), textcoords="offset points", fontsize=10, color=INK)
for x, y, key, color in ((2500, 0.022, "repl", PRIMARY[800]), (700, 60, "coll", RED), (1.1e6, 0.4, "big", BLUE)):
    ax.text(x, y, t(f"c16_map_{key}"), ha="center", va="center", fontsize=10, fontweight="bold", color=color)
ax.set_xlabel(t("c16_map_x"))
ax.set_ylabel(t("c16_map_y"))
ax.grid(False)
title(ax, t("c16_map_title"), t("c16_map_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Le programme et les tarifs se répliquent sans crainte. Les profils sont trop volumineux. Les deux données
# intéressantes sont en haut : le **compteur** de billets restants (peu de lignes, beaucoup d'écritures) est le pire
# client possible d'un cache répliqué, et l'**état des sièges** est lui aussi du mauvais côté.
#
# ## 2. La collision : deux ventes qui s'effacent
#
# Il reste 200 billets. L'unité A en vend 4. Avant que la nouvelle n'arrive, l'unité B en vend 6.

# %%
d = Diagram(13, 5.0, title=t("c16_col_title"), subtitle=t("c16_col_sub"))
states = c16.last_write_wins(200, 4, 6)
xs = [2.2, 5.0, 7.8, 11.4]
boxes = {0: [], 1: []}
for unit, y in ((0, 3.6), (1, 1.6)):
    d.text(0.7, y, t("c16_u", n="AB"[unit]), fontweight="bold", color=INK)
    for step, (x, pair) in enumerate(zip(xs, states)):
        changed = step > 0 and pair[unit] != states[step - 1][unit]
        kind = "danger" if step == 3 else ("primary" if changed else "neutral")
        boxes[unit].append(d.box(x, y, str(pair[unit]), w=1.3, h=0.9, kind=kind, fontsize=13, bold=True))
    for a, b in zip(boxes[unit], boxes[unit][1:]):
        d.arrow(a, b)
for step, x in enumerate(xs):
    d.text(x, 4.65, t(f"c16_col_{step}"), fontsize=9.5)
d.arrow(boxes[0][1], boxes[1][3], ls="--", color=AMBER, src="bottom", dst="left")
d.arrow(boxes[1][2], boxes[0][3], ls="--", color=AMBER, src="top", dst="left")
d.ax.annotate("", (8.45, 0.65), (4.35, 0.65), arrowprops=dict(arrowstyle="<->", color=AMBER, lw=1.4))
d.text(6.4, 0.3, t("c16_col_note"), color=SECONDARY[800])
d.show()

# %% [markdown]
# Chaque copie remplace la valeur de l'autre : A affiche 194, B affiche 196, et la bonne réponse est 190. Les deux
# ventes ont eu lieu, une seule est comptée de chaque côté. Personne n'a commis d'erreur, aucun message n'est perdu,
# aucune alerte ne sonne : c'est ce qui rend les **collisions** si désagréables.
#
# Avec des sièges, la forme est différente mais la cause est la même : A bloque C12 pour Léa, B bloque C12 pour Omar,
# et l'un des deux restera debout.
#
# ## 3. Estimer les collisions, puis vérifier
#
# Quatre grandeurs suffisent : le nombre total de mises à jour par seconde $U$, le nombre d'unités $N$, le nombre de
# lignes $S$, et la latence de réplication $RL$. Construisons le calcul.
#
# 1. Prenons une mise à jour, faite par l'unité A sur une ligne. Pendant $RL$ secondes, les autres l'ignorent.
# 2. Pendant ce temps, il arrive en moyenne $U \times RL$ autres mises à jour.
# 3. Une part $\frac{N-1}{N}$ d'entre elles tombe sur **une autre** unité que A (sur A, pas de danger).
# 4. Une part $\frac{1}{S}$ d'entre elles vise **la même** ligne, si toutes sont également demandées.
# 5. Cela se produit pour chacune des $U$ mises à jour par seconde. D'où :
#
# $$\text{collisions par seconde} \approx \frac{U^2 \times RL}{S} \times \frac{N-1}{N}$$
#
# Le livre donne une formule voisine, $N \times \frac{U^2}{S} \times RL$ : mêmes effets de $U$, $RL$ et $S$, mais elle
# croît avec $N$ sans limite. Laquelle croire ? Simulons : des mises à jour au hasard, et l'on compte les paires qui
# touchent la même ligne depuis deux unités à moins de $RL$ d'écart.

# %%
U, S, seconds = 400, 5000, 600
units, latencies = [2, 5, 10, 20], [0.02, 0.05, 0.1, 0.2]
settings = [[(n, 0.1) for n in units], [(10, rl) for rl in latencies]]
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.2))
for ax, cases, xs, key in zip(axes, settings, (units, [1000 * rl for rl in latencies]), ("1", "2")):
    counted = [c16.count_collisions(U, n, S, rl, seconds, np.random.default_rng(2)) for n, rl in cases]
    ax.plot(xs, [c16.book_estimate(U, n, S, rl) for n, rl in cases], color=RED, ls=":", label=t("c16_est_book"))
    ax.plot(xs, [c16.collision_estimate(U, n, S, rl) for n, rl in cases], color=GREEN, label=t("c16_est_mine"))
    ax.scatter(xs, counted, color=INK, s=45, zorder=4, label=t("c16_est_sim"))
    ax.set_yscale("log")
    ax.set_xticks(xs)
    ax.set_xlabel(t(f"c16_est_x{key}"))
    title(ax, t(f"c16_est_t{key}"), t("c16_est_s"))
axes[0].legend(loc="upper left")
axes[0].set_ylim(1, 200)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Attention, l'axe vertical est logarithmique : chaque graduation principale multiplie par dix. Les points de la
# simulation suivent notre calcul. La formule du livre est **prudente** : si $U$ est le débit total, elle surestime
# d'un facteur $N^2/(N-1)$, soit environ 11 avec 10 unités. Pourquoi l'écart ? Répartir le même trafic sur plus
# d'unités ne crée pas de nouvelles paires de mises à jour ; cela augmente seulement la chance qu'une paire donnée soit
# séparée, et cette chance plafonne à 1.
#
# Faut-il jeter la formule du livre ? Non. Elle sert de borne haute en avant-projet, et ses enseignements tiennent :
#
# | Si l'on... | ...les collisions | Vrai dans les deux formules ? |
# |---|---|---|
# | double les mises à jour | sont multipliées par 4 | oui |
# | divise la latence de réplication par 10 | sont divisées par 10 | oui |
# | divise le nombre de lignes par 5 | sont multipliées par 5 | oui |
# | passe de 5 à 20 unités | augmentent un peu (calcul) ou par 4 (livre) | non, à mesurer |
#
# Dans la réalité, ajouter des unités allonge aussi la réplication, ce que notre modèle ignore. C'est pourquoi $RL$ se
# **mesure** en production ; 100 ms est une valeur d'attente raisonnable.
#
# ## 4. Le vrai problème : tout le monde veut les mêmes sièges
#
# L'étape 4 du calcul supposait des lignes « également demandées ». Dans une salle, les places de face partent
# d'abord. On remplace alors $S$ par un nombre de lignes **efficace** : si la ligne $i$ reçoit une part $p_i$ des
# demandes, deux demandes visent la même ligne avec probabilité $\sum p_i^2$, donc $S_\text{eff} = 1 / \sum p_i^2$. Avec
# une popularité décroissante (la première ligne est demandée deux fois plus que la deuxième, environ), 5 000 lignes ne
# valent plus que 104 lignes égales : près de cinquante fois plus de collisions que prévu.

# %%
weights = c16.popularity(5000, 0.9)
print(t("c16_eff", rows=fmt(5000, 0), eff=fmt(c16.effective_rows(weights), 0)))
delays = [0.001, 0.01, 0.05, 0.1, 0.15, 0.2]
fig, ax = plt.subplots(figsize=(9, 4.6))
for choice, color in (("best", RED), ("random", AMBER), ("owner", GREEN)):
    y = [np.mean([c16.sell_seats(np.random.default_rng(s), rl, choice=choice) for s in range(8)]) for rl in delays]
    ax.plot([1000 * rl for rl in delays], y, color=color, marker="o", clip_on=False, zorder=3)
    ax.annotate(f"{t('c16_hot_' + choice)} ({fmt(y[3], 0)})", (100, y[3]), color=color, fontsize=9.5,
                xytext=(-8, 8) if choice != "owner" else (-8, -16), textcoords="offset points",
                ha="right" if choice == "best" else "center")
ax.set_xlabel(t("c16_est_x2"))
ax.set_ylim(-280, 2300)
title(ax, t("c16_hot_title"), t("c16_hot_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Ici, on ne compte plus des paires théoriques : on simule une vente. Dix unités, 5 000 sièges, 400 blocages par
# seconde. Chaque client choisit un siège **qui paraît libre** dans l'unité qui le reçoit.
#
# **Lecture.** Entre parenthèses, la valeur pour une réplication de 100 ms. Si les clients prennent n'importe quelle
# place, une trentaine de sièges sont promis deux fois sur 3 000 : 1 %, déjà gênant. S'ils se jettent sur les 100
# meilleures places du moment, plus de **mille** le sont. Rien n'a changé dans la technique ; seul le comportement des
# gens a changé. **Une estimation moyenne ne protège pas d'un point chaud.**
#
# ## 5. Le remède : une unité responsable par siège
#
# La courbe verte vaut zéro, et ce n'est pas un miracle : c'est vrai par construction. On découpe la salle en blocs, et
# chaque bloc a **une seule unité responsable**. Une requête sur un siège du bloc 2 est toujours envoyée à l'unité 2,
# qui traite les demandes l'une après l'autre. Les caches répartis savent faire ce découpage ; on parle de cache
# **partitionné**, une forme de cache distribué où la mémoire centrale est portée par les unités elles-mêmes.

# %%
d = Diagram(12.5, 5.6, title=t("c16_own_title"), subtitle=t("c16_own_sub"))
who = d.person(0.8, 2.8, t("customer"))
router = d.box(3.6, 2.8, t("c16_own_router"), w=2.1, h=1.1, kind="plum")
d.arrow(who, router)
for i, y in enumerate((4.7, 2.8, 0.9), 1):
    blocks = [t("c16_block", n=k) for k in (i, i % 3 + 1)]
    unit = d.box(7.6, y, t("c16_own_unit", n=i, main=blocks[0]), w=2.9, h=1.0, kind="primary")
    copy = d.box(11.0, y, t("c16_own_copy", main=blocks[1]), w=2.6, h=0.7, kind="ghost", fontsize=9)
    d.arrow(router, unit, blocks[0], src="right", dst="left", text_offset=(0, 0.08))
    d.arrow(copy, unit, style="-", ls=":")
d.show()

# %% [markdown]
# Que perd-on ?
#
# | | Répliqué partout | Une responsable par bloc |
# |---|---|---|
# | Sièges promis deux fois | possibles, et nombreux sur un point chaud | aucun, tant qu'il n'y a qu'une responsable |
# | Trajet d'une requête | n'importe quelle unité répond | parfois un saut de plus |
# | Équilibre de la charge | parfait | le bloc de face surcharge son unité |
# | Panne d'une unité | invisible | court arrêt du bloc, le temps que la copie prenne le relais |
# | Coupure réseau entre unités | tout continue, en divergeant | il faut savoir qui est responsable, ou s'arrêter |
#
# Deux autres remèdes existent. **Accepter puis corriger** : détecter la collision après coup et proposer un autre
# siège (correct pour un placement libre, désastreux pour un anniversaire). **Vérifier avant d'écrire** : un numéro de
# version refuse la seconde écriture, comme dans l'exercice B5. La décision de Backbeat : l'état des sièges est
# partitionné par bloc, le programme et les tarifs sont répliqués.
#
# > **À retenir.** « Quel cache ? » est d'abord une question métier : *que coûte une réponse fausse ?* Un prix en
# > retard de 100 ms ne coûte rien. Un siège vendu deux fois coûte un spectateur furieux.
#
# ## 6. Données, cloud, gouvernance, équipes
#
# **Topologie des données.** Puisque les unités ne touchent jamais la base, on la choisit pour ses autres usages. Une
# base unique simplifie les rapports, mais tous les écrivains s'y bousculent. Une base par domaine rattrape son retard
# plus vite. On peut changer de type de base sans toucher aux unités : seuls lecteurs et écrivains le savent.
#
# **Cloud.** Le style aime les machines louées à l'heure. Il permet aussi un mélange rare : le calcul dans le cloud,
# les données physiques chez soi.

# %%
d = Diagram(12.5, 4.6, title=t("c16_hyb_title"), subtitle=t("c16_hyb_sub"))
d.zone(4.35, 2.3, 4.9, 3.9, t("c16_hyb_cloud"), kind="primary")
d.zone(10.05, 2.3, 4.5, 3.9, t("c16_hyb_home"), kind="blue")
who = d.person(0.8, 2.3, t("customer"))
units = d.box(4.7, 2.3, t("c16_hyb_units"), w=2.7, h=1.2, kind="primary")
queue = d.queue(7.3, 2.3, t("c16_pump"), w=1.2, slots=3)
writer = d.box(9.0, 2.3, t("c16_writer"), w=1.3)
base = d.db(11.25, 2.3, t("c16_a_db"), w=1.4)
report = d.box(11.25, 0.8, t("c16_hyb_report"), w=1.5, h=0.6)
d.arrow(who, units)
d.arrow(units, queue, ls="--", color=AMBER)
d.arrow(queue, writer, ls="--", color=AMBER)
d.arrow(writer, base)
d.arrow(report, base)
d.show()

# %% [markdown]
# **Risques courants.**
#
# - *Lire trop souvent la base* : si le lecteur travaille tout le temps, on paie la complexité du style sans son gain.
# - *Une pompe qui déborde ou qui perd des messages* : le spectateur a sa réponse, la base ne saura jamais.
# - *Trop de données en mémoire* : 85 Mo ne sont rien, mais 85 Mo × 30 unités font déjà 2,5 Go.
# - *Les collisions*, étudiées plus haut.
#
# **Gouvernance.** Chacun de ces risques se mesure, donc se surveille par une **fonction d'aptitude** (chapitre 6).
# Pour le retard de la base, l'unité note l'heure de la mise à jour avec un identifiant, l'écrivain note l'heure de
# l'écriture avec le même identifiant, et l'on soustrait. Appliquons-la à la pompe à 2 écrivains du cours 1.

# %%
flow = c16.pump(2)
rng = np.random.default_rng(5)
when = np.sort(rng.choice(flow.times, size=1500, p=flow.demand / flow.demand.sum()))
cache_log = {i: now for i, now in enumerate(when)}
db_log = {i: now + np.interp(now, flow.times, flow.wait) + rng.exponential(0.5) for i, now in cache_log.items()}
del db_log[700]                                                # one message disappears
sync = np.array(list(c16.sync_times(cache_log, db_log).values()))
late = sync > c16.LIMITS["sync_s"]
fig, ax = plt.subplots(figsize=(9.5, 3.9))
x = (when - c16.OPENS_AT) / 60
ax.scatter(x[~late], sync[~late], s=12, color=GREEN)
ax.scatter(x[late], sync[late], s=12, color=RED)
ax.axhline(c16.LIMITS["sync_s"], color=INK2, ls="--", lw=1.2)
ax.text(-9.8, c16.LIMITS["sync_s"] + 4, t("c16_gov_limit"), fontsize=9.5, color=INK2)
ax.set_xlabel(t("c16_minutes"))
ax.set_ylabel(t("c16_gov_y"))
title(ax, t("c16_gov_title"), t("c16_gov_sub"))
fig.tight_layout()
plt.show()
print(t("c16_gov_bad", share=fmt(late.mean(), 0, pct=True), lost=int(np.isinf(sync).sum())))
for name, measure, value, limit in c16.grid_violations(c16.MEASURES):
    print(t("c16_v_row", name=t(f"c16_f_{name}"), measure=t(f"c16_v_{measure}"), value=fmt(value, 0),
            limit=fmt(limit, 0)))

# %% [markdown]
# La fonction dit deux choses que le tableau de bord habituel (« tout est vert, 0 erreur ») ne dit pas : la base a pris
# plus de 30 secondes de retard pour la plupart des mises à jour, et l'une d'elles n'est **jamais** arrivée. Les
# alertes suivantes viennent d'un relevé d'une minute, inventé : elles désignent la mémoire du Catalogue (raisonnable
# par unité, trop grosse au total), la pompe des Commandes, et un module Historique qui lit la base sans arrêt. Ce
# dernier n'a **rien à faire dans la grille** : ses données sont trop volumineuses et rarement demandées.
#
# **Équipes.** Une nouveauté du domaine Placement touche l'unité, le contrat de la pompe, l'écrivain, le lecteur et la
# base. Une équipe alignée sur le métier peut s'y noyer. On confie souvent la grille, les pompes et les collisions à
# une équipe de **sous-système complexe** ou de **plateforme**, et le code métier des unités aux équipes du domaine.
#
# ## 7. Fiche du style et alternatives

# %%
styles.scorecard("space_based", compare="service_based")

# %% [markdown]
# **Lire la fiche.** Le cercle bleu montre le point de départ de Backbeat, le style basé sur des services
# (chapitre 14).
#
# - **Réactivité, scalabilité, élasticité : 5.** C'est la raison d'être du style : pas de base à attendre, des unités
#   que l'on ajoute.
# - **Simplicité : 1.** Comptez les pièces de la figure de topologie : une dizaine pour bloquer un siège.
# - **Testabilité : 1.** Le code se teste bien ; c'est la **charge** qui ne se reproduit pas. Les collisions
#   n'apparaissent qu'avec du volume, donc souvent en production.
# - **Tolérance aux pannes : 2.** La note surprend, car la grille survit à la perte d'une unité. Mais les pièces
#   communes sont nombreuses, et une donnée encore en mémoire peut disparaître.
# - **Partitionnement technique** : un même domaine est éclaté entre unité, pompe, écrivain, lecteur, base.
# - **Quanta : 1 ou plus.** La base, jointe par des messages, ne compte pas. Les unités qui s'appellent de façon
#   synchrone forment un même quantum.
#
# **Quand l'utiliser ?** Des pics violents et imprévisibles, des milliers d'utilisateurs simultanés, peu de données
# actives : billetterie de concerts, enchères en ligne (une unité par vente), jeux, paris.
#
# **Quand l'éviter ?** Une charge régulière, de gros volumes de données actives, un besoin de rapports à la seconde,
# une petite équipe, ou une exigence de cohérence stricte sur des données que tout le monde modifie.
#
# | Alternative | Ce qu'elle apporte | Sa limite |
# |---|---|---|
# | Cache de lecture devant la base | simple, soulage les consultations | les écritures passent toujours par la base |
# | **Salle d'attente virtuelle** | lisse le pic avant qu'il n'entre, presque aucun changement interne | le client attend, mais il sait combien |
# | Base partitionnée par événement | cohérence forte, une seule vérité | un concert très demandé reste un point chaud |
# | File puis traitement (chapitre 15) | absorbe le pic, rien n'est perdu | la réponse « vous avez le siège » arrive plus tard |
#
# La décision de Backbeat est **mixte** : la grille ne sert qu'au blocage des sièges, seulement pendant les grandes
# ouvertures ; le reste du système garde ses services et ses événements. Un style peut n'occuper qu'une partie d'un
# système.
#
# **Perspectives.** Certaines bases répartissent les écritures sur plusieurs machines, d'autres vivent en
# mémoire : elles repoussent la limite de la section 1. Elles ne l'abolissent pas : dès que deux machines doivent être
# d'accord sur un siège, il faut du temps. Une autre piste consiste à utiliser des **structures de données qui
# fusionnent** sans conflit (*CRDT*) : elles règlent très bien un compteur de vues, mais pas « un seul gagnant pour
# C12 ».
#
# > **À retenir.**
# > - Répliqué pour la vitesse, distribué pour la cohérence, et le choix se fait donnée par donnée.
# > - Collisions : $U^2 \times RL / S$, corrigé par $(N-1)/N$. Le carré et le point chaud font les dégâts.
# > - Quand une erreur coûte cher, une seule unité doit être responsable de la donnée.
# > - Ce style est un spécialiste : excellent contre les pics extrêmes, trop compliqué pour tout le reste.
#
# **Suite :** [exercices](16_exercises.ipynb), puis [chapitre 17, la SOA orchestrée](../17_orchestrated_soa/README.md).
