# %% [markdown]
# # Chapitre 16 - Cours 1 : retirer la base du chemin des requêtes
#
# [English version](../../en/16_space_based/16_lecture_1_removing_the_bottleneck.ipynb)
#
# Un grand festival ouvre ses ventes à midi. À 11 h 59, Backbeat reçoit 150 requêtes par seconde ; à 12 h 00, il en
# reçoit 6 000. Toutes veulent la même chose : bloquer un siège. Le style **basé sur l'espace** est né pour ce genre
# de moment. Son idée est radicale : pendant la vente, **personne n'attend la base de données**.
#
# Plan :
# 1. Pourquoi la base sature la dernière, et pour de bon
# 2. L'idée : une mémoire partagée entre des unités de traitement
# 3. Suivre un blocage de siège, pas à pas
# 4. L'intergiciel virtualisé et l'élasticité
# 5. La pompe de données et les écrivains
# 6. Le lecteur et le démarrage à froid
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 16. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch16_space_based as c16
from archkit.diagrams import Diagram, Sequence
from archkit.plotting import set_style, title, finish, GREEN, BLUE, AMBER, RED, INK, INK2, LIGHT
set_style()

# %% [markdown]
# ## 1. Pourquoi la base sature la dernière, et pour de bon
#
# Une requête web traverse trois étages : un serveur web, un serveur d'application, une base de données. Quand la
# charge monte, on ajoute des serveurs là où ça bloque. Suivons les réactions successives de l'équipe. La capacité de
# l'ensemble est celle de l'étage le plus faible, comme le débit d'un tuyau est celui de sa partie la plus étroite :
#
# $$C = \min(C_\text{web},\ C_\text{app},\ C_\text{base})$$

# %%
steps, tiers = list(c16.SCALING_STEPS), ["web", "app", "db"]
fig, axes = plt.subplots(1, 4, figsize=(12.5, 3.5), sharey=True, sharex=True)
for ax, step in zip(axes, steps):
    capacity = c16.tier_capacity(step)
    values = [capacity[tier] / 1000 for tier in tiers]
    limit = c16.bottleneck(step)
    ax.barh(range(3), values, color=[RED if tier == limit else LIGHT for tier in tiers], height=0.6)
    for i, v in enumerate(values):
        ax.text(v + 0.12, i, fmt(v, 1), va="center", fontsize=9.5, color=INK)
    ax.axvline(6, color=INK2, ls="--", lw=1.2)
    ax.set_yticks(range(3), [t(f"c16_tier_{tier}") for tier in tiers])
    ax.set_xlabel(t("c16_krps"))
    ax.set_xlim(0, 8.6)
    ax.grid(False)
    ax.set_title(t(f"c16_step_{step}"), fontsize=10.5)
axes[0].invert_yaxis()
finish(fig, t("c16_steps_title"), t("c16_steps_sub"))
plt.show()

# %% [markdown]
# **Lecture.** Chaque réparation est utile, et chacune révèle l'étage suivant. Doubler la base (dernière image) ne
# suffit toujours pas, et c'est de loin l'étape la plus chère.
#
# Pourquoi ne pas ajouter des bases comme on ajoute des serveurs web ? Parce que deux serveurs web n'ont **rien à se
# dire** : chacun traite ses visiteurs. Deux bases qui acceptent des écritures doivent, elles, être d'accord sur une
# même réponse à « le siège C12 est-il libre ? ». Neil Gunther a proposé une formule simple pour cet effet :
#
# $$X(n) = \frac{n}{1 + \sigma\,(n-1) + \kappa\,n\,(n-1)}$$
#
# où $\sigma$ est la part du travail faite **chacun son tour** (un verrou, une file commune) et $\kappa$ le coût pour
# **se mettre d'accord** deux à deux.

# %%
n = np.arange(1, 25)
fig, ax = plt.subplots(figsize=(8.4, 4.3))
curves = [("free", 0, 0, GREEN), ("cont", 0.05, 0, AMBER), ("coh", 0.05, 0.004, RED)]
for key, contention, coherence, color in curves:
    y = c16.scalability(n, contention, coherence)
    ax.plot(n, y, color=color)
    ax.text(24.4, y[-1], t(f"c16_usl_{key}"), color=color, va="center", fontsize=9.5)
best = n[np.argmax(c16.scalability(n, 0.05, 0.004))]
ax.scatter([best], [c16.scalability(best, 0.05, 0.004)], color=RED, zorder=4)
ax.set_xlim(1, 30)
ax.set_xticks([1, 5, 10, 15, 20, 24])
ax.set_xlabel(t("c16_usl_x"))
ax.set_ylabel(t("c16_usl_y"))
title(ax, t("c16_usl_title"), t("c16_usl_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Avec ces paramètres, le maximum (point rouge) est atteint vers 15 machines : **au-delà, en ajouter ralentit
# l'ensemble**. Des copies en lecture seule ou un partage des données par morceaux aident beaucoup, mais ils ne
# suppriment pas la difficulté : pendant une ouverture, les écritures visent toutes le même concert.
#
# Deux attitudes sont alors possibles. Soit on pousse la base plus loin (cache de lecture, copies, matériel). Soit on
# accepte l'idée que **la base ne doit plus faire partie de la réponse**.
#
# ## 2. L'idée : une mémoire partagée entre des unités de traitement
#
# Le nom du style vient de l'**espace de tuples** (*tuple space*) : plusieurs processeurs travaillent en parallèle et
# communiquent en déposant et en lisant des données dans une mémoire commune, sans se connaître.
#
# > **Intuition.** Imaginez vingt guichetiers. Dans le modèle classique, ils partagent un seul registre au fond de la
# > salle, et une queue se forme devant lui. Dans le modèle basé sur l'espace, chacun a **une copie du registre sur
# > son guichet**, crie à voix haute chaque place vendue pour que les autres la barrent, et glisse un double du reçu
# > dans une boîte. L'archiviste recopie la boîte dans le grand registre quand il le peut.
#
# Tout est dans cette image, y compris le danger : que se passe-t-il si deux guichetiers vendent la même place au
# même instant, avant d'avoir entendu le cri de l'autre ? Ce sera le sujet du cours 2.

# %%
d = Diagram(13.4, 8.1, title=t("c16_topo_title"), subtitle=t("c16_topo_sub"))
d.zone(7.45, 6.75, 11.4, 1.9, t("c16_middleware"), kind="plum")
who = d.person(0.75, 6.5, t("customer"))
grid = d.box(3.4, 6.5, t("c16_messaging"), w=2.7, h=1.0, kind="plum")
d.box(6.2, 6.5, t("c16_deployment"), w=2.3, h=1.0, kind="plum")
d.box(8.75, 6.5, t("c16_processing"), w=2.3, h=1.0, kind="ghost")
d.box(11.5, 6.5, t("c16_datagrid"), w=2.5, h=1.0, kind="plum")
d.arrow(who, grid)
caches = []
for i, x in enumerate([3.0, 6.9, 10.8]):
    d.zone(x, 3.85, 2.9, 2.35, t("c16_unit", n=i + 1), kind="primary", ls="-")
    unit = d.box(x, 4.15, t("c16_logic"), w=2.2, h=0.6, kind="primary")
    d.arrow(grid, (x, 5.05), src="bottom")
    caches.append(d.box(x, 3.15, t("c16_cache"), w=2.2, h=0.6, kind="accent", fontsize=9))
for a, b in zip(caches, caches[1:]):
    d.arrow(a, b, t("c16_replication"), ls="--", style="<|-|>", text_offset=(0, -0.42), color=AMBER)
queue = d.queue(3.0, 1.2, t("c16_pump"), w=2.0)
writer = d.box(6.1, 1.2, t("c16_writer"), w=1.9, kind="neutral")
base = d.db(8.9, 1.2, t("database"), w=1.9)
reader = d.box(11.9, 1.2, t("c16_reader"), w=1.9, kind="neutral")
d.arrow(caches[0], queue, ls="--", color=AMBER)
d.arrow(caches[1], queue, ls="--", color=AMBER)
d.arrow(queue, writer, ls="--", color=AMBER)
d.arrow(writer, base)
d.arrow(reader, base)
d.arrow(reader, caches[2], t("c16_cold_only"), ls="--", text_offset=(1.0, -0.35))
d.show()

# %% [markdown]
# | Pièce | Rôle | Chez Backbeat |
# |---|---|---|
# | **Unité de traitement** | le code métier et un cache en mémoire, répliquée autant de fois que nécessaire | Placement : bloquer, libérer un siège |
# | **Grille de messages** | reçoit les requêtes, choisit une unité disponible | un répartiteur de charge |
# | **Grille de données** | tient les caches synchronisés | un produit de cache réparti |
# | **Grille de traitement** | enchaîne plusieurs types d'unités, si besoin | inutile ici : un blocage tient dans une unité |
# | **Gestionnaire de déploiement** | allume et éteint des unités selon la charge | l'orchestrateur de conteneurs |
# | **Pompe de données** | file qui emporte les mises à jour vers la base | une file durable |
# | **Écrivain**, **lecteur** | seuls à connaître la base ; le lecteur ne sert presque jamais | deux petits services |
#
# Les quatre grilles et gestionnaires du haut forment l'**intergiciel virtualisé**. Aucun produit ne fait tout : on
# assemble un répartiteur, un cache réparti et un orchestrateur. Le livre cite Hazelcast, Apache Ignite et Oracle
# Coherence pour les caches.
#
# ## 3. Suivre un blocage de siège, pas à pas

# %%
actors = [t("c16_a_customer"), t("c16_a_grid"), t("c16_a_unit", n="A"), t("c16_a_unit", n="B"),
          t("c16_a_pump"), t("c16_a_writer"), t("c16_a_db")]
s = Sequence(actors, title=t("c16_seq_title"), subtitle=t("c16_seq_sub"), width=13,
             kinds=["neutral", "plum", "primary", "primary", "accent", "neutral", "blue"])
s.call(0, 1, t("c16_s_hold")).call(1, 2, t("c16_s_hold")).work(2, t("c16_s_check"), kind="primary")
s.reply(2, 0, t("c16_s_ok")).gap(t("c16_s_gap"))
s.send(2, 3, t("c16_s_repl")).send(2, 4, t("c16_s_pump")).send(4, 5, t("c16_s_read"))
s.call(5, 6, t("c16_s_write")).reply(6, 5, t("c16_s_done")).send(5, 4, t("c16_s_ack"))
s.show()

# %% [markdown]
# **Lecture.** Au-dessus de la ligne du milieu, le spectateur attend : deux sauts réseau et une lecture en mémoire. En
# dessous, il n'attend plus. Trois conséquences à retenir :
#
# - la **capacité** ne dépend plus de la base, seulement du nombre d'unités ;
# - la base est **à terme** cohérente avec le cache (*eventual consistency*), jamais à l'instant même ;
# - pendant un court moment, l'unité B **ne sait pas** que C12 est pris.
#
# ## 4. L'intergiciel virtualisé et l'élasticité
#
# Le gestionnaire de déploiement regarde la charge et adapte le nombre d'unités. Comparons trois façons de vivre
# l'ouverture, avec le trafic de l'étape « Festival » : 150 requêtes par seconde, puis un saut à 6 000, puis une
# décroissance lente.
#
# - **Base centrale** : capacité fixe de 1 500 requêtes par seconde.
# - **Grille, unités à la demande** : 2 unités au repos, 250 requêtes par seconde chacune. Le gestionnaire observe le
#   trafic toutes les 15 secondes et vise 70 % d'utilisation ; une unité met 60 secondes à démarrer.
# - **Grille, unités prêtes avant** : 35 unités demandées cinq minutes avant l'ouverture.
#
# Le modèle est « fluide » : il suit des débits moyens, sans hasard, et suppose que personne n'abandonne.

# %%
modes = {"database": BLUE, "reactive": AMBER, "planned": GREEN}
fig, axes = plt.subplots(1, 3, figsize=(13, 4.1))
for mode, color in modes.items():
    flow, units = c16.opening(mode)
    x = (flow.times - c16.OPENS_AT) / 60
    if mode == "database":
        axes[0].fill_between(x, flow.demand / 1000, color=LIGHT, zorder=1)
    axes[0].plot(x, flow.capacity / 1000, color=color)
    axes[1].plot(x, flow.wait, color=color, label=t(f"c16_m_{mode}"))
    if units is not None:
        axes[2].plot(x, units, color=color)
    hours = "-" if units is None else fmt(units.sum() / 3600, 1)
    print(t("c16_open_row", mode=t(f"c16_m_{mode}"), wait=fmt(flow.wait.max(), 0), hours=hours))
for ax, i in zip(axes, (1, 2, 3)):
    title(ax, t(f"c16_open_t{i}"), t(f"c16_open_s{i}"))
    ax.set_xlabel(t("c16_minutes"))
axes[1].legend(loc="upper right")
axes[1].set_ylim(0, 700)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** La grille change l'ordre de grandeur : avec la base centrale, l'attente dépasse **huit minutes** ; avec
# des unités à la demande, elle ne dépasse pas **55 secondes**, puis disparaît. Mais ces 55 secondes sont dures :
# l'élasticité n'est pas instantanée, elle coûte au minimum un démarrage. Pour un pic **annoncé**, on allume les
# unités avant, et l'attente est nulle. Le prix : ici 7,4 unités-heures au lieu de 4,8 sur la demi-heure.
#
# > **À retenir.** L'élasticité répond aux pics imprévus. Pour un pic dont on connaît l'heure, la planification est
# > meilleure que la réaction.
#
# ### Et la grille de traitement ?
#
# Si une demande doit passer par plusieurs types d'unités (bloquer, puis encaisser, puis émettre le billet), il faut
# quelqu'un pour enchaîner. C'est le rôle, facultatif, de la grille de traitement. Aujourd'hui on préfère souvent une
# petite unité « chef d'orchestre » par grand parcours plutôt qu'un moteur central. Chez Backbeat, la grille ne sert
# qu'au blocage : ce qui suit l'achat reste piloté par les événements (chapitre 15).
#
# ## 5. La pompe de données et les écrivains
#
# Une mise à jour faite en mémoire doit finir en base. L'unité qui a reçu la requête en est responsable : elle dépose
# un message dans une **pompe**, c'est-à-dire une file asynchrone. Un **écrivain** le lit et exécute l'écriture. Le
# message ne contient que l'utile : l'action (ajouter, modifier, supprimer), l'identifiant et les valeurs nouvelles.
#
# La pompe absorbe la différence de vitesse entre la mémoire et le disque. Combien d'écrivains faut-il ? Supposons que
# 15 % des requêtes modifient un siège, et qu'un écrivain traite 200 mises à jour par seconde.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.1))
for writers, color in ((1, RED), (2, AMBER), (4, GREEN)):
    flow = c16.pump(writers)
    x = (flow.times - c16.OPENS_AT) / 60
    label = t("c16_writers_1") if writers == 1 else t("c16_writers_n", n=writers)
    axes[0].plot(x, flow.backlog / 1000, color=color, label=label)
    axes[1].plot(x, flow.wait, color=color, label=label)
for ax, i in zip(axes, (1, 2)):
    title(ax, t(f"c16_pump_t{i}"), t(f"c16_pump_s{i}"))
    ax.set_xlabel(t("c16_minutes"))
axes[0].legend(loc="upper left")
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Le spectateur ne voit rien : sa réponse est partie depuis longtemps. Mais avec un seul écrivain,
# 125 000 mises à jour attendent et la base a jusqu'à **dix minutes** de retard. Tout ce qui lit la base (rapports,
# contrôle d'accès, service client) voit un passé. Avec quatre écrivains, le retard maximal est d'environ 2 secondes.
# La pompe **déplace** le goulot en arrière-plan, elle ne le supprime pas : la base doit encore tout absorber, mais
# elle a le droit de prendre son temps.
#
# Et si un écrivain tombe en panne au milieu d'un message ? Deux précautions : une file **durable**, et un message
# retiré de la file **seulement après** l'accusé de réception envoyé une fois l'écriture faite (c'est la dernière
# flèche du diagramme de séquence). Conséquence : un message peut être traité deux fois. L'écriture doit donc être
# **idempotente**, c'est-à-dire donner le même résultat si on la répète : « C12 est bloqué par Léa » l'est,
# « retirer une place » ne l'est pas.
#
# Reste à choisir la taille des écrivains.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4))
names = ["holds", "prices", "orders"]
for ax, variant in zip(axes, ("domain", "dedicated")):
    d = Diagram(7.6, 4.7, title=t(f"c16_wr_{variant}"), subtitle=t(f"c16_wr_{variant}_sub"), ax=ax)
    base = d.db(6.7, 2.4, t("c16_a_db"), w=1.3)
    if variant == "domain":
        single = d.box(4.7, 2.4, t("c16_writer"), w=1.4, h=1.0, kind="neutral")
        d.arrow(single, base)
    for i, name in enumerate(names):
        y = 4.0 - 1.6 * i
        unit = d.box(1.0, y, t(f"c16_u_{name}"), w=1.6, h=0.75, kind="primary", fontsize=9)
        q = d.queue(2.9, y, w=1.1, slots=3)
        d.arrow(unit, q, ls="--", color=AMBER)
        writer = single if variant == "domain" else d.box(4.7, y, t("c16_writer"), w=1.4, h=0.75, fontsize=9)
        d.arrow(q, writer, ls="--", color=AMBER, src="right", dst="left")
        if variant == "dedicated":
            d.arrow(writer, base, src="right", dst="left" if i == 1 else ("top" if i == 0 else "bottom"))
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# | | Un écrivain par domaine | Un écrivain par pompe |
# |---|---|---|
# | Nombre de pièces | faible | élevé |
# | Montée en charge | tout le domaine à la fois | chaque flux séparément |
# | Changement d'une table | un seul endroit, mais partagé | un petit service, une petite équipe |
# | À choisir si | peu d'écritures, logique commune | un flux domine les autres, comme les blocages |
#
# ### Traduire plutôt que recopier
#
# Lecteurs et écrivains peuvent se contenter de transmettre les lignes de la base. Les unités dépendent alors du
# schéma des tables. Mieux vaut un **contrat** séparé : l'écrivain traduit entre le format du cache et celui de la
# base. Le jour où une colonne est renommée, on modifie l'écrivain et le lecteur ; les 35 unités ne bougent pas.
#
# ## 6. Le lecteur et le démarrage à froid
#
# Une nouvelle unité qui démarre copie le cache **d'une unité voisine** : la base n'est pas sollicitée. Le lecteur
# n'intervient que dans trois cas : toutes les unités sont tombées, toutes ont été redéployées en même temps, ou l'on
# demande une donnée archivée absente du cache.
#
# Dans les deux premiers cas, il n'y a plus de voisine. Si 35 unités interrogeaient la base ensemble, elles
# l'écraseraient. Une seule obtient donc un **verrou** et charge les données pour toutes.

# %%
actors = [t("c16_a_unit", n="A"), t("c16_a_unit", n="B"), t("c16_a_reqq"), t("c16_reader"), t("c16_a_db"),
          t("c16_a_reverse")]
s = Sequence(actors, title=t("c16_cold_title"), subtitle=t("c16_cold_sub"), width=12.5,
             kinds=["primary", "primary", "accent", "neutral", "blue", "accent"])
s.work(0, t("c16_c_lock"), kind="primary").work(1, t("c16_c_wait"), kind="ghost")
s.send(0, 2, t("c16_c_ask")).send(2, 3, t("c16_c_ask")).call(3, 4, t("c16_c_query")).reply(4, 3, t("c16_c_rows"))
s.send(3, 5, t("c16_c_load")).send(5, 0, t("c16_c_load"))
s.work(0, t("c16_c_free"), kind="primary").send(0, 1, t("c16_c_copy"))
s.show()

# %% [markdown]
# Le démarrage à froid est le point faible du style : pendant qu'il dure, **rien ne répond**. D'où deux règles
# d'exploitation : ne jamais redéployer toutes les unités d'un coup, et mesurer le temps de rechargement *avant* le
# jour du festival. Un piège de plus : si des messages dorment encore dans la pompe au moment du rechargement, la base
# est en retard, et le cache rechargé l'est aussi. On vide la pompe d'abord.
#
# > **À retenir.**
# > - Une chaîne va aussi vite que son étage le plus étroit, et la base est l'étage le plus difficile à élargir,
# >   car ses machines doivent se mettre d'accord.
# > - Le style basé sur l'espace garde les données en mémoire dans des unités répliquées et relègue la base en
# >   arrière-plan, derrière une pompe.
# > - Ce que l'on gagne : une capacité presque proportionnelle au nombre d'unités. Ce que l'on paie : des pièces
# >   nombreuses, une base en retard, un démarrage à froid délicat, et des copies qui peuvent diverger.
#
# **Suite :** [cours 2, caches, collisions et choix du style](16_lecture_2_caches_and_collisions.ipynb).
