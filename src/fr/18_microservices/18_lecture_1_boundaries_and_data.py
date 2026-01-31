# %% [markdown]
# # Chapitre 18 - Cours 1 : frontières, taille et données
#
# [English version](../../en/18_microservices/18_lecture_1_boundaries_and_data.ipynb)
#
# Backbeat a changé d'échelle : 60 développeurs, 900 salles, des ouvertures à 6 000 requêtes par seconde. Les cinq
# services du chapitre 14 deviennent des lieux de passage où tout le monde se marche sur les pieds. Quelqu'un propose
# de « passer aux microservices ». Bonne idée ? Trois cours pour en juger : **où couper** (celui-ci), **comment
# communiquer** (cours 2), **comment rester cohérent et choisir** (cours 3).
#
# Plan :
# 1. L'idée : le contexte délimité
# 2. La topologie
# 3. La granularité : séparer ou regrouper ?
# 4. Expérience : tous les découpages possibles
# 5. L'isolation des données
# 6. Obtenir la donnée d'un autre
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 18. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import ch18_microservices as c18
from archkit.backbeat import MODULES
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, AMBER, RED, INK, INK2, BG, LIGHT, PRIMARY
set_style()

# %% [markdown]
# ## 1. L'idée : le contexte délimité
#
# Qu'est-ce qu'un « concert » ? Posez la question à quatre équipes, vous aurez quatre réponses, toutes justes.

# %%
d = Diagram(12.5, 5.6, title=t("c18_bc_title"), subtitle=t("c18_bc_sub"))
core = d.box(6.25, 2.6, t("c18_bc_core"), w=2.3, h=0.9, kind="dark", bold=True)
corners = [(2.5, 4.15, "catalogue", "blue"), (10.0, 4.15, "seating", "primary"),
           (2.5, 1.1, "pricing", "accent"), (10.0, 1.1, "tickets", "plum")]
for x, y, name, kind in corners:
    d.zone(x, y, 4.5, 2.1, t("bb_" + name), kind=kind, ls="-", fontsize=10.5)
    d.box(x, y - 0.2, t(f"c18_bc_{name}"), w=3.8, h=1.05, kind=kind)
    side = -1 if x > 6 else 1
    d.arrow((x + side * 2.25, y), core, style="-", ls=":", dst="left" if side == 1 else "right")
d.show()

# %% [markdown]
# Dans un gros bloc de code, on cherche à construire **la** classe `Concert` qui satisfait tout le monde. Elle finit
# avec quarante champs, et chaque équipe craint de la modifier. L'approche inverse vient de la conception pilotée par
# le domaine (*domain-driven design*) d'Eric Evans : un **contexte délimité** est une frontière à l'intérieur de
# laquelle les mots ont un seul sens, et où le code et les données peuvent être très liés entre eux. Vers l'extérieur,
# rien ne fuit : ni classe, ni table.
#
# Un **microservice** est la version physique de cette idée : *un contexte délimité, son code, ses données, déployés
# seuls*. On parle d'architecture « sans partage » (*share nothing*).
#
# La conséquence choque souvent les développeurs : on préfère ici **dupliquer plutôt que partager**. Chaque service a
# sa propre petite classe `Concert`. Réutiliser une classe commune ferait gagner quelques lignes, et obligerait à
# coordonner quatre équipes à chaque changement. C'est encore un compromis : la réutilisation s'achète en couplage.
#
# > **Une étiquette, pas une taille.** Martin Fowler, qui a popularisé le terme avec James Lewis en 2014, rappelle que
# > « microservice » est une étiquette, pas une description. « Micro » parle de ce que fait le service (une seule
# > chose), pas de son nombre de lignes.
#
# ## 2. La topologie

# %%
d = Diagram(13, 6.7, title=t("c18_topo_title"), subtitle=t("c18_topo_sub"))
who = d.person(0.7, 5.8, t("customer"))
ui = d.box(3.0, 5.8, t("c18_ui"), w=1.9, h=0.9, kind="plum")
api = d.box(6.6, 4.4, t("c18_api"), w=12.4, h=0.6, kind="plum")
d.arrow(who, ui)
d.arrow(ui, (3.0, 4.7))
names = ["catalogue", "seating", "orders", "payments", "tickets"]
services = []
for i, name in enumerate(names):
    x = 1.5 + 2.55 * i
    d.zone(x, 1.75, 2.05, 3.1, kind="primary")
    services.append(d.box(x, 2.6, t("bb_" + name), w=1.65, h=0.8, kind="primary"))
    store = d.db(x, 0.95, t("c18_data"), w=1.3)
    d.arrow(services[-1], store)
    if i < 3:
        d.arrow((x, 4.1), services[-1])
for a, b in zip(services[2:], services[3:]):
    d.arrow(a, b, ls="--", color=AMBER)
d.text(11.7, 3.55, t("c18_context"), fontweight="bold", color=PRIMARY[700])
d.show()

# %% [markdown]
# Trois choses distinguent cette figure de celle du style basé sur des services (chapitre 14) :
#
# - **chaque service a ses données** : personne ne lit la base d'un autre ;
# - **chaque service vit dans son propre processus** (conteneur ou machine virtuelle) : s'il consomme trop de mémoire,
#   il ne gêne que lui ;
# - **les services sont plus fins** : un par sous-domaine, pas un par grand domaine.
#
# Ce style est né quand le conteneur et l'automatisation ont rendu une machine de plus presque gratuite. Sans
# déploiement automatisé, vingt services sont vingt corvées. C'est une condition d'entrée, pas un détail.
#
# ## 3. La granularité : séparer ou regrouper ?
#
# Le livre est formel : trouver la bonne taille est **la** clé du style, et l'erreur la plus fréquente est de couper
# trop fin. Mark Richards appelle cela des **grains de sable**. Des services minuscules doivent s'appeler sans cesse
# pour accomplir quoi que ce soit, et l'on obtient une grosse boule de boue, distribuée cette fois.
#
# Deux séries de forces s'opposent. Richards, Ford, Sadalage et Dehghani les nomment **désintégrateurs** et
# **intégrateurs** dans « Software Architecture: The Hard Parts ».

# %%
d = Diagram(13, 5.9, title=t("c18_gr_title"), subtitle=t("c18_gr_sub"))
for x, side, kind, count in ((3.3, "split", "primary", 5), (9.7, "join", "blue", 4)):
    d.zone(x, 2.95, 6.1, 5.7, t(f"c18_gr_{side}"), kind=kind, ls="-", fontsize=11.5)
    step = 4.6 / count
    for i in range(count):
        d.box(x, 4.95 - step * (i + 0.5) + 0.1, t(f"c18_gr_{side[0]}{i}"), w=5.7, h=0.66, kind=kind, fontsize=9.5)
d.show()

# %% [markdown]
# Aucune force ne suffit seule. Paiements illustre le conflit : la sécurité pousse à l'isoler (on y manipule des
# cartes bancaires), la transaction pousse à le garder avec Commandes. Il faut **choisir quelle douleur accepter**, et
# l'écrire (chapitre 21).
#
# La force la plus décisive est la **transaction**. Si deux données doivent toujours changer ensemble, le meilleur
# endroit pour elles est le même service. Le cours 3 montrera ce qu'il en coûte sinon.
#
# ## 4. Expérience : tous les découpages possibles
#
# Backbeat a neuf modules. Il existe exactement 21 147 façons de les répartir en services, d'un seul bloc à neuf
# services. Un ordinateur peut toutes les noter en un instant. Deux notes, à minimiser :
#
# - la **coordination** : pour un achat, le nombre d'appels qui traversent une frontière, plus 5 points par
#   transaction coupée en deux ;
# - l'**enchevêtrement** : quand un module change, combien de modules faut-il retester et redéployer avec lui ?
#
# Les volumes d'appels et les fréquences de changement sont inventés, mais plausibles.

# %%
splits, x, y, size = c18.score_all_splits()
front = c18.pareto_front(x, y)
bad = max((i for i in range(len(splits)) if size[i] == 5), key=lambda i: (x[i], y[i]))
marks = {"one": (x[size == 1][0], y[size == 1][0]), "nine": (x[size == 9][0], y[size == 9][0]),
         "five": (c18.coordination(c18.FIVE_DOMAINS), c18.entanglement(c18.FIVE_DOMAINS)), "bad": (x[bad], y[bad])}
fig, ax = plt.subplots(figsize=(10, 5.2))
jitter = np.random.default_rng(0).uniform(-0.35, 0.35, len(x))
ax.scatter(x + jitter, y, s=5, color="#B5BEB1", lw=0, rasterized=True)
ax.plot(x[front], y[front], color=GREEN, lw=1.8, marker="o", ms=4)
ax.text(9.4, 1.5, t("c18_sp_front"), color=GREEN, ha="right", fontsize=9.5)
places = {"one": (12, 0), "nine": (22, -17), "five": (4, 60), "bad": (-10, 75)}
for name, point in marks.items():
    ax.scatter(*point, s=90, color=RED if name == "bad" else AMBER, zorder=4)
    ax.annotate(t(f"c18_sp_{name}"), point, xytext=places[name], textcoords="offset points", fontsize=10, color=INK,
                ha="left" if name == "one" else "right" if name == "nine" else "center", va="center", zorder=5,
                bbox=dict(fc=BG, ec="none", alpha=0.85, pad=1.5),
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8) if name in ("five", "bad") else None)
    print(t("c18_sp_row", name=t(f"c18_sp_{name}"), x=fmt(point[0], 0), y=fmt(point[1], 1)))
ax.set_xlabel(t("c18_sp_x"))
ax.set_ylabel(t("c18_sp_y"))
ax.set_ylim(-0.4, 9.5)
ax.set_yticks([1, 3, 5, 7, 9])
ax.set_xlim(-1.5, 34)
title(ax, t("c18_sp_title"), t("c18_sp_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Le nuage gris contient tous les découpages. Trois enseignements :
#
# 1. **Le compromis est réel.** Le seul bloc n'a aucune coordination et un enchevêtrement maximal ; neuf services,
#    l'inverse. La ligne verte relie les meilleurs compromis : on ne peut améliorer une note sans abîmer l'autre.
# 2. **Où l'on coupe compte plus que combien.** Les deux points « 5 services » ont le même nombre de services. L'un
#    demande 17 points de coordination, l'autre 31, autant que neuf services, tout en restant plus enchevêtré. C'est
#    la pire situation : le prix de la distribution sans l'indépendance.
# 3. **Les premiers coups de ciseaux sont les plus rentables.** De 1 à 4 services bien choisis, l'enchevêtrement
#    tombe de 9 à 2,3. Ensuite chaque service de plus rapporte peu : entre nos 5 services et les 9, il ne baisse plus
#    que de 1,8 à 1, et la coordination double presque.
#
# **Ce que le modèle ne voit pas.** Le calcul préfère garder Placement avec Commandes et Paiements, à cause de la
# transaction. Mais il ignore que Placement reçoit tout le pic d'ouverture, et que Paiements a des exigences de
# sécurité. Un tel calcul sert à **écarter les mauvaises options**, pas à désigner la bonne. Et l'on n'y arrive pas
# du premier coup : on découpe, on observe, on fusionne, on redécoupe.
#
# > **À retenir.** Commencez gros, coupez quand une raison précise apparaît. Séparer un service trop gros est plus
# > facile que recoller des services trop petits, qui ont chacun leur base et leur équipe.
#
# ## 5. L'isolation des données
#
# Supposons des services parfaits... branchés sur une base commune. Renommons une colonne de la table des concerts.
# Combien de services faut-il modifier, tester et livrer **le même jour** ?

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), sharey=True)
colors = ListedColormap([BG, PRIMARY[200], PRIMARY[700]])
for ax, shared in zip(axes, (True, False)):
    usage = c18.table_usage(shared)
    ax.pcolormesh(usage, cmap=colors, vmin=0, vmax=2, edgecolors=LIGHT, lw=0.8)
    for j, count in enumerate((usage > 0).sum(axis=0)):
        ax.text(j + 0.5, 9.45, count, ha="center", va="center", fontsize=12, fontweight="bold",
                color=RED if count > 2 else GREEN)
    ax.set_xticks(np.arange(len(c18.TABLES)) + 0.5, [t(f"c18_t_{name}") for name in c18.TABLES], rotation=35, ha="right")
    ax.set_yticks([*(np.arange(9) + 0.5), 9.45], [*(t("bb_" + m) for m in MODULES), t("c18_tab_count")])
    ax.set_ylim(10, 0)
    ax.tick_params(length=0)
    ax.grid(False)
    ax.spines[:].set_visible(False)
    title(ax, t("c18_tab_shared" if shared else "c18_tab_owned"), t("c18_tab_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, toucher à la table des concerts concerne **sept services sur neuf**. Ils sont séparés sur le
# papier, liés dans les faits. À droite, chaque table n'a qu'un utilisateur : le propriétaire change ce qu'il veut,
# tant que son contrat (ce qu'il répond aux autres) ne bouge pas.
#
# Trois autres raisons condamnent la base unique :
#
# - **Le pic.** On ajoute des instances de services, mais la base, elle, ne grandit pas (chapitre 16).
# - **Les connexions.** Chaque instance ouvre un petit lot de connexions. Avec 60 services, 4 instances chacun et
#   10 connexions par instance, cela fait 2 400 connexions : beaucoup de bases s'étouffent avant.
# - **La panne.** Quand la base s'arrête, tout s'arrête. L'indépendance était une illusion.
#
# L'isolation apporte aussi une liberté : chaque équipe choisit la base qui lui convient (relationnelle pour les
# paiements, recherche plein texte pour le catalogue) et peut en changer sans rien demander.
#
# > **Attention au piège de l'entité.** Isoler les données ne veut pas dire « un service par table ». Un service
# > `Sièges`, un service `Prix`, un service `Concerts` qui ne font que lire et écrire leur table ne contiennent aucun
# > métier : toute action utile doit les appeler tous.
#
# ## 6. Obtenir la donnée d'un autre
#
# Commandes a besoin du prix. Le prix appartient à Tarifs. Trois possibilités.

# %%
fig, axes = plt.subplots(1, 3, figsize=(13.4, 4.5))
for ax, name in zip(axes, ("call", "copy", "share")):
    d = Diagram(6, 4.9, title=t(f"c18_get_{name}"), subtitle=t(f"c18_get_{name}_sub"), ax=ax)
    if name == "share":
        d.zone(3, 2.4, 5.8, 4.5, t("c18_context"), kind="primary")
        store = d.db(3, 1.0, t("bb_payments"), w=1.9)
        for px, kind in ((1.15, "card"), (3.0, "gift"), (4.85, "points")):
            d.arrow(d.box(px, 3.3, t(f"c18_pay_{kind}"), w=1.65, h=0.8, kind="primary", fontsize=9), store,
                    src="bottom", dst="top")
    else:
        orders = d.box(1.2, 3.6, t("bb_orders"), w=1.9, h=0.8, kind="primary")
        pricing = d.box(4.8, 3.6, t("bb_pricing"), w=1.6, h=0.8, kind="primary")
        d.arrow(pricing, d.db(4.8, 1.4, t("c18_t_prices"), w=1.3))
        if name == "call":
            d.arrow(orders, pricing, t("c18_ask_price"))
        else:
            d.arrow(pricing, orders, t("c18_ev_changed"), ls="--", color=AMBER)
            d.arrow(orders, d.db(1.2, 1.4, t("c18_copy_prices"), w=1.3, kind="accent"))
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# | | Demander | Garder une copie | Partager la base |
# |---|---|---|---|
# | Fraîcheur | immédiate | léger retard | immédiate |
# | Si le propriétaire tombe | bloqué | on continue avec la copie | tous bloqués avec la base |
# | Couplage | au contrat **et** à la disponibilité | au contrat de l'événement | au schéma des tables |
# | À choisir si | donnée critique, peu de demandes | donnée lue souvent, qui change peu | deux ou trois services d'un même domaine |
#
# Dans tous les cas, **un seul service est la source de vérité** et lui seul modifie la donnée. Une copie est faite
# pour être lue.
#
# La troisième image mérite un mot. Trois petits services gèrent les modes de paiement et partagent une base. Ce
# n'est pas de la triche : c'est un contexte délimité **plus large**, assumé. Le livre conseille de ne pas dépasser
# cinq ou six services par base ; au-delà, les ennuis de la base unique reviennent.
#
# > **À retenir.**
# > - Un microservice est un contexte délimité rendu physique : son code, son processus, ses données.
# > - On duplique pour rester indépendant ; on ne partage que des contrats.
# > - La taille résulte d'un équilibre entre raisons de séparer et raisons de regrouper. Le nombre de services ne dit
# >   rien ; l'emplacement des frontières dit tout.
# > - Sans isolation des données, il n'y a pas de microservices.
#
# **Suite :** [cours 2, communiquer sans tomber ensemble](18_lecture_2_communication_and_resilience.ipynb).
