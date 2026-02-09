# %% [markdown]
# # Chapitre 20 - Cours 2 : CQRS et brokers
#
# [English version](../../en/20_architectural_patterns/20_lecture_2_cqrs_and_broker_domain.ipynb)
#
# Le [cours 1](20_lecture_1_reuse_and_communication.ipynb) a séparé le métier de l'exploitation, puis comparé deux façons de diriger un flux.
# Ce cours étudie deux autres séparations : celle des **lectures et des écritures**, puis celle de l'**infrastructure** elle-même, à travers une
# question très concrète : un seul broker, ou plusieurs ?
#
# Plan :
# 1. Lire et écrire sont deux métiers
# 2. CQRS écrit à la main
# 3. Le prix : une cohérence à terme
# 4. Le gain : des charges qui ne se gênent plus
# 5. Un broker unique, ou un par domaine ?
# 6. Où ces patrons se cachent
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 20. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import ch20_patterns as c20
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, suptitle, annotate_bars, GREEN, BLUE, AMBER, RED, BG, PRIMARY
set_style()

# %% [markdown]
# ## 1. Lire et écrire sont deux métiers
#
# À l'ouverture d'un festival, Backbeat compte peut-être 200 consultations pour un achat. Une **écriture** doit être *juste* : ne pas vendre deux
# fois le même siège. Une **lecture** doit être *rapide* et mise en forme pour un écran : « places restantes », « mes billets ». Pourquoi imposer la
# même base, le même modèle et les mêmes réglages aux deux ?
#
# Le patron **CQRS** (*Command-Query Responsibility Segregation*, séparation des responsabilités entre commandes et requêtes) les sépare. Une **commande**
# modifie l'état ; une **requête** le lit. Chacune a sa base, et les changements passent de l'une à l'autre, le plus souvent de façon asynchrone.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.3))
d = Diagram(8, 4.5, title=t("c20_one_db"), ax=axes[0])
app, db = d.box(1.6, 2.4, t("c20_app"), w=2.0, h=1.0, kind="primary"), d.db(6.4, 2.4, t("c20_db"), w=2.0, h=1.4)
d.arrow(app, db, t("c20_rw"), style="<|-|>")
d.check()
d = Diagram(8, 4.5, title=t("c20_two_db"), ax=axes[1])
commands, queries = d.box(1.4, 3.5, t("c20_commands"), w=2.0, h=1.0, kind="primary"), d.box(1.4, 1.1, t("c20_queries"), w=2.0, h=1.0, kind="accent")
write_db, read_db = d.db(6.4, 3.5, t("c20_wdb"), w=2.0, h=1.25, kind="primary"), d.db(6.4, 1.1, t("c20_rdb"), w=2.0, h=1.25, kind="accent")
d.arrow(commands, write_db)
d.arrow(read_db, queries)
d.arrow(write_db, read_db, ls="--")
d.text(5.35, 2.3, t("c20_feed"), fontstyle="italic")
d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# Le mot « commande » prend ici son sens informatique : un ordre de modification. Il ne s'agit pas du service Commandes de Backbeat.
#
# ## 2. CQRS écrit à la main
#
# Deux petites classes suffisent. `WriteModel` vérifie la règle (un siège ne se vend qu'une fois) et note chaque changement dans un **journal**.
# `ReadModel` relit ce journal et tient à jour deux tables prêtes à afficher : les places restantes par concert, les billets par client.

# %%
seats = {"K-311": 420, "K-312": 80}
write, read = c20.WriteModel(seats), c20.ReadModel(seats)
write.buy("Nina", "K-311", 12)
write.buy("Nina", "K-312", 7)
write.buy("Omar", "K-311", 13)
print(t("c20_before", left=read.left, tickets=read.tickets.get("Nina", [])))
read.sync(write.log)
print(t("c20_after", left=read.left, tickets=read.tickets["Nina"]))
rebuilt = c20.ReadModel(seats)
rebuilt.sync(write.log)
print(t("c20_rebuilt", same=t("c20_yes") if rebuilt.left == read.left and rebuilt.tickets == read.tickets else t("c20_no")))

# %% [markdown]
# Trois observations :
#
# - **la première ligne est fausse**, et c'est normal : les ventes sont faites, le modèle de lecture ne le sait pas encore ;
# - lire « mes billets » ne demande plus aucune jointure : la table a la forme de l'écran ;
# - un modèle de lecture est **jetable** : on le reconstruit depuis le journal. On peut en ajouter un pour un nouvel écran sans toucher aux ventes.
#
# ## 3. Le prix : une cohérence à terme
#
# Combien coûte ce retard ? Mettons 420 places en vente, avec 8 clients par seconde. Chacun clique sur un siège que le plan **affiche** comme libre.
# Le plan, lui, est mis à jour avec quelques secondes de retard.

# %%
times, real, shown, _ = c20.sale_with_lag(3.0, np.random.default_rng(3))
lags = np.array([0, 0.5, 1, 2, 3, 5, 7, 10])
refused = [np.mean([c20.sale_with_lag(lag, np.random.default_rng(seed))[3] for seed in range(20)]) for lag in lags]
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.3))
axes[0].plot(times, shown, color=AMBER, label=t("c20_shown"))
axes[0].plot(times, real, color=GREEN, label=t("c20_real"))
axes[0].fill_between(times, real, shown, color=RED, alpha=0.25, lw=0)
axes[0].set_xlabel(t("c20_seconds"))
axes[0].set_ylabel(t("c20_seats"))
axes[0].legend(loc="upper right")
axes[1].plot(lags, refused, color=RED, marker="o")
axes[1].set_ylim(0, None)
axes[1].set_xlabel(t("c20_lag"))
axes[1].set_ylabel(t("c20_refused"))
title(axes[0], t("c20_lag_a"), t("c20_lag_a_sub"))
title(axes[1], t("c20_lag_b"), t("c20_lag_b_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, l'écart rouge entre les deux courbes : ce sont des « sièges fantômes », affichés libres et déjà vendus. À droite, la part des clics
# refusés. Avec une seconde de retard, environ un clic sur dix échoue ; avec dix secondes, quatre sur dix.
#
# Le point essentiel : **aucun siège n'est vendu deux fois**. Le modèle d'écriture vérifie toujours. Le retard ne crée pas d'erreur, il crée de la
# *déception*. Est-ce acceptable ? C'est une question pour le métier, pas pour la technique :
#
# - pour « places restantes : environ 80 », dix secondes de retard ne gênent personne ;
# - pour un plan de salle où l'on choisit son siège, une demi-seconde compte.
#
# > **Ce que le modèle ignore.** Les clients se ruent vers les meilleurs sièges, ce qui aggrave les refus. Et beaucoup recommencent après un échec.
#
# ## 4. Le gain : des charges qui ne se gênent plus
#
# Une base unique partage ses connexions entre les curieux et les acheteurs. Supposons 4 connexions, 12 ms par lecture avec jointures, 3 ms sur une table déjà prête,
# et 10 écritures par seconde.

# %%
reads = np.linspace(1, 1300, 1300)
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.5), sharey=True)
for ax, duration, name in zip(axes, (c20.write_time, c20.read_time), ("write", "read")):
    for split, key, color in ((False, "c20_shared", BLUE), (True, "c20_split", GREEN)):
        ms = np.array([1000 * duration(r, 10, split) for r in reads])
        ax.plot(reads, np.where(ms < 80, ms, np.nan), color=color, label=t(key))
    ax.set_ylim(0, 50)
    ax.set_xlabel(t("c20_reads_s"))
    title(ax, t(f"c20_{name}"))
axes[0].set_ylabel(t("c20_ms"))
axes[1].legend(loc="upper center")
suptitle(fig, t("c20_load_title"), t("c20_load_sub"))
fig.tight_layout(rect=(0, 0, 1, 0.88))
plt.show()

# %% [markdown]
# **Lecture.** À gauche, la durée d'une vente. Avec une base unique, elle explose vers 320 lectures par seconde, alors que le nombre d'achats n'a pas bougé. Avec CQRS,
# elle reste à 12 ms. À droite, les lectures : quatre fois plus courtes, elles tiennent jusqu'à environ 1 300 par seconde, et l'on peut ajouter des copies.
#
# Il y a d'autres gains : des modèles de données différents, des droits séparés (l'écran public n'a **aucun** accès à la base des ventes), des sauvegardes et des machines
# adaptées à chaque usage.
#
# | CQRS | |
# |---|---|
# | On gagne | lectures et écritures réglées, protégées et dimensionnées séparément |
# | On paie | un retard, deux modèles à faire évoluer, une synchronisation à surveiller |
# | À choisir si | beaucoup plus de lectures que d'écritures, des écrans très différents du modèle métier, un besoin d'isoler |
# | À éviter si | la charge est modeste et les écrans ressemblent aux tables |
# | Alternatives, de la plus simple à la plus lourde | un index, un cache, une réplique en lecture, une table dédiée dans la même base, puis CQRS complet |
#
# La dernière ligne rappelle la troisième loi : CQRS est une **gamme**. Une simple réplique en lecture en est déjà une forme. À l'autre bout, on associe CQRS à
# l'*event sourcing* : le journal devient la source de vérité. Les deux idées se marient bien, mais **CQRS n'exige pas** l'event sourcing.
#
# ## 5. Un broker unique, ou un par domaine ?
#
# Les patrons touchent aussi l'infrastructure. Dans une architecture à événements (chapitre 15), chaque service publie dans des canaux, hébergés par un **broker**. En
# général, l'émetteur possède le canal : pour s'abonner, il faut savoir où il se trouve. Faut-il un seul broker pour toute l'entreprise, ou un par domaine ?

# %%
fig, axes = plt.subplots(1, 2, figsize=(13.5, 5))
kinds = {"sales": "primary", "delivery": "accent", "finance": "plum"}
groups = {"sales": ("orders", "seating", "catalogue"), "delivery": ("tickets", "notifications"), "finance": ("settlement", "reporting")}
for ax, layout in zip(axes, ("single", "domain")):
    d = Diagram(8.4, 5.2, title=t("c20_single" if layout == "single" else "c20_per_domain"), ax=ax)
    if layout == "single":
        hub = d.box(4.3, 2.6, t("c20_broker"), w=1.5, h=3.2, kind="dark", bold=True)
    for row, (domain, members) in enumerate(groups.items()):
        y = 4.4 - 1.8 * row
        if layout == "domain":
            hub = d.box(4.3, y, t(f"c20_b_{domain}"), w=1.5, h=0.9, kind="dark", bold=True)
        for i, name in enumerate(members):
            x, yy = (1.1, y + (0.42 if len(members) == 3 else 0)) if i == 0 else (7.4, y) if i == 1 else (1.1, y - 0.42)
            box = d.box(x, yy, t("bb_" + name), w=1.75, h=0.62, kind=kinds[domain], fontsize=9)
            target = (hub.x + (-0.75 if x < 4 else 0.75), np.clip(yy, hub.y - hub.h / 2 + 0.2, hub.y + hub.h / 2 - 0.2))
            d.arrow(box, target, style="<|-|>", ls="--")
    if layout == "domain":
        d.arrow((3.6, 3.93), (1.6, 2.94), ls="--")
        d.arrow((3.85, 3.93), (1.75, 1.14), ls="--")
        d.arrow((4.8, 3.93), (6.8, 1.14), ls="--")
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# À gauche, tout le monde connaît une seule adresse. À droite, chaque domaine a la sienne ; mais Billets, Reversements et Rapports réagissent à `order_paid`,
# publié par les Ventes : ils doivent donc se connecter **aussi** au broker des Ventes (flèches obliques).
#
# Que se passe-t-il quand un broker s'arrête ? Regardons les sept canaux de Backbeat, un scénario de panne par ligne.

# %%
scenarios = [(layout, broker) for layout in ("single", "domain") for broker in c20.brokers(layout)]
cut = np.array([[link in c20.links_stopped(layout, broker) for link in c20.LINKS] for layout, broker in scenarios], int)
fig, ax = plt.subplots(figsize=(12.5, 3.9))
ax.pcolormesh(cut, cmap=ListedColormap([PRIMARY[200], RED]), edgecolors=BG, lw=3)
ax.set_xticks(np.arange(7) + 0.5, [f"{t('bb_' + a)}\n> {t('bb_' + b)}" for a, b in c20.LINKS], fontsize=9)
ax.set_yticks(np.arange(4) + 0.5, [t("c20_down", name=t(f"c20_b_{broker}")) for _, broker in scenarios])
ax.invert_yaxis()
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c20_blast_title"), t("c20_blast_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Avec un broker unique, tout s'arrête. Avec un broker par domaine, une panne aux Envois ou aux Finances ne coupe qu'un canal. Mais la dernière ligne invite à la
# modestie : une panne du broker des **Ventes** coupe encore 5 canaux sur 7, parce que presque tout part de Commandes. Le découpage protège les Ventes des autres, pas les autres des
# Ventes. C'est d'ailleurs la protection la plus utile : on continue à vendre.
#
# Et le débit ?

# %%
events = np.linspace(100, 8300, 400)
fig, ax = plt.subplots(figsize=(9, 4.1))
for layout, key, color, x in (("single", "c20_one", BLUE, 4300), ("domain", "c20_three", GREEN, 7650)):
    delay = np.array([c20.broker_delay_ms(e, layout) for e in events])
    ax.plot(events, np.where(delay < 6, delay, np.nan), color=color)
    ax.text(x, 3.4, t(key), color=color, ha="right")
ax.set_ylim(0, 5)
ax.set_xlabel(t("c20_events_s"))
ax.set_ylabel(t("c20_ms"))
title(ax, t("c20_sat_title"), t("c20_sat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Trois brokers absorbent environ 8 300 événements par seconde, contre 5 000 : un gain de 1,7, pas de 3. La raison : les Ventes produisent 60 % du trafic (hypothèse), et leur
# broker sature le premier. Découper par domaine suit le **métier**, pas la charge.
#
# Voici enfin ce que coûte l'isolement. Ajoutons à la comparaison le cas extrême, un broker par service émetteur.

# %%
layouts = ("single", "domain", "service")
measures = {"brokers": lambda lay: len(c20.brokers(lay)), "conn": c20.connections,
            "worst": lambda lay: max(len(c20.links_stopped(lay, b)) for b in c20.brokers(lay))}
fig, ax = plt.subplots(figsize=(9.5, 4.3))
for j, ((name, measure), color) in enumerate(zip(measures.items(), (BLUE, AMBER, RED))):
    bars = ax.bar(np.arange(3) + 0.27 * (j - 1), [measure(lay) for lay in layouts], width=0.24, color=color, label=t(f"c20_d_{name}"))
    annotate_bars(ax, bars, "{:.0f}", fontsize=10)
ax.set_xticks(range(3), [t(f"c20_d_{lay}") for lay in layouts])
ax.set_ylim(0, 14.5)
ax.grid(axis="x", visible=False)
ax.legend(loc="upper left", ncol=3)
title(ax, t("c20_disc_title"), t("c20_disc_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# | | Broker unique | Un broker par domaine |
# |---|---|---|
# | Trouver un canal | **un seul endroit** | il faut savoir quel domaine le possède |
# | Infrastructure | **minimale** | plus de machines, de versions, d'alertes |
# | Surveillance, gouvernance | **centralisée** | à consolider |
# | Panne | totale | **contenue** dans un domaine |
# | Débit | plafonné | **meilleur**, inégal selon les domaines |
# | Frontières métier | ignorées | **respectées** |
#
# Ni l'un ni l'autre n'est une « bonne pratique ». Le livre résume l'arbitrage ainsi : facilité de **découverte** contre **isolement**. Pour Backbeat à l'étape « réseau », un broker unique et redondant suffit.
# À l'étape « festival », avec 60 développeurs, le découpage par domaine devient intéressant, à condition de tenir un **catalogue des événements** qui dit qui publie quoi, et où.
#
# **Alternatives et perspectives.** Un broker unique peut lui-même être un *cluster* de plusieurs machines : la panne d'une machine ne l'arrête plus, mais une mauvaise configuration ou une mise à jour ratée touche toujours tout
# le monde. Certains brokers savent aussi se **fédérer**, c'est-à-dire se transmettre des canaux : chaque service garde une seule adresse, au prix d'un délai et d'un lien de plus à surveiller.
#
# ## 6. Où ces patrons se cachent
#
# Vous avez déjà croisé la plupart de ces patrons sans leur donner de nom. C'est normal : un patron est une solution *courante*. Le reconnaître permet de retrouver d'un coup la liste de ses compromis.
#
# | Patron | La séparation qu'il opère | Déjà vu |
# |---|---|---|
# | Hexagone | règles métier / techniques | couches (ch. 10), micronoyau (ch. 13) |
# | Side-car, maillage | métier / exploitation | microservices (ch. 18) |
# | Orchestration, chorégraphie | connaissance du flux / exécution | événements (ch. 15), SOA (ch. 17) |
# | CQRS | écrire / lire | rapports nocturnes (ch. 12), grille en mémoire (ch. 16) |
# | Broker par domaine | infrastructure d'un domaine / d'un autre | bases par domaine (ch. 14, 15) |
#
# Regardez la deuxième colonne : tous ces patrons répondent à la même question, **que faut-il séparer, et où accepter que cela se touche ?** C'est sans doute la question centrale du métier.
#
# > **À retenir.** CQRS sépare lectures et écritures : on gagne en vitesse et en isolement, on accepte un retard et deux modèles. Un broker par domaine contient les pannes, au prix d'une découverte plus difficile et de plus
# > d'infrastructure. Dans les deux cas, on **mesure** le problème avant d'ajouter le patron, et l'on commence par la version la plus simple.
#
# **Suite :** [exercices](20_exercises.ipynb), puis [chapitre 21, les décisions d'architecture](../21_architectural_decisions/README.md).
