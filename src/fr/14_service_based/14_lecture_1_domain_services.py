# %% [markdown]
# # Chapitre 14 - Cours 1 : des services de domaine
#
# [English version](../../en/14_service_based/14_lecture_1_domain_services.ipynb)
#
# Entre le monolithe, qui se déploie d'un bloc, et les microservices, qui se déploient en dizaines de morceaux, il
# existe un palier très fréquenté : quelques gros services, souvent autour d'une seule base. C'est l'architecture
# **basée sur des services** (*service-based architecture*). Richards et Ford y voient l'un des styles les plus
# pragmatiques. Ce cours montre pourquoi, et à quel prix.
#
# Plan :
# 1. Pourquoi quitter le monolithe
# 2. La topologie : cinq services autour d'une base
# 3. Partager des données plutôt que s'appeler
# 4. L'intérieur d'un service de domaine
# 5. Le grand avantage : de vraies transactions
# 6. La granularité, un compromis
# 7. L'interface et la passerelle
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 14. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import inspect
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch14_service_based as c14
from archkit.plotting import set_style, title, GREEN, AMBER
set_style()

# %% [markdown]
# ## 1. Pourquoi quitter le monolithe
#
# À l'étape « réseau », Backbeat compte 18 développeurs, 150 salles, et des ouvertures à 600 requêtes par seconde. Son
# monolithe modulaire est propre, mais trois gênes reviennent en réunion :
#
# - corriger un e-mail de confirmation oblige à **redéployer la vente**, un vendredi d'ouverture ;
# - une fuite de mémoire dans les rapports a **arrêté tout le site**, y compris le contrôle des billets à l'entrée ;
# - pour tenir le pic du catalogue, on copie **toute** l'application, reversements compris.
#
# Ces trois gênes ont une cause commune : tout partage le même déploiement et le même processus.
#
# ## 2. La topologie : cinq services autour d'une base
#
# Le style se décrit en trois niveaux :
#
# - une **interface**, déployée à part ;
# - des **services de domaine** (*domain services*), à gros grain, déployés séparément. Chacun couvre un pan entier du
#   métier. Leur nom vient de là : ils suivent les **domaines** (vendre, placer, reverser), pas les couches
#   techniques ;
# - une **base de données**, le plus souvent partagée.

# %%
c14.fig_topology()

# %% [markdown]
# **Lecture.** Les neuf modules du monolithe sont toujours là. Ils sont rangés dans cinq unités de déploiement. L'équipe
# qui corrige un e-mail redéploie Billets, et rien d'autre.
#
# Les services sont accessibles par le réseau, en général en HTTP. Pas besoin de conteneurs : un service de domaine se
# déploie comme n'importe quelle application. Une seule instance suffit souvent ; on en ajoute là où la charge ou la
# continuité le demande, avec un répartiteur devant.
#
# **Combien de services ?** Les auteurs conseillent de ne pas dépasser **une douzaine** quand la base est partagée. Nous
# verrons dans le cours 2 ce qui se tend au-delà.
#
# ## 3. Partager des données plutôt que s'appeler
#
# Voici le trait le plus original du style. Backbeat a douze dépendances entre modules. En microservices stricts, chaque
# module garderait ses données pour lui, et chaque dépendance deviendrait un appel réseau. Ici, un service qui a besoin
# d'une donnée **la lit dans la base commune**.

# %%
kinds = c14.dependency_kinds()
for kind, edges in kinds.items():
    names = ", ".join(f"{t('bb_' + a)} > {t('bb_' + b)}" for a, b in edges)
    print(t("c14_kind", kind=t(f"c14_kind_{kind}"), n=len(edges), list=names))
c14.fig_dependencies()

# %% [markdown]
# **Lecture.** Sur douze dépendances, quatre restent à l'intérieur d'un service, sept deviennent des lectures ou des
# écritures en base, et **une seule** reste un appel : Ventes demande à Billets d'émettre les billets, car c'est une
# *action*, pas une donnée. Un test utile : *ai-je besoin d'une information, ou qu'il se passe quelque chose ?*
#
# Mesurons ce que cela change pour un achat, avec 6 ms par appel réseau en moyenne (valeur inventée).

# %%
fig, ax = plt.subplots(figsize=(8.8, 4.2))
bins = np.arange(0, 141, 4)
for style, color, xy in (("domain", GREEN, (22, 0.33)), ("fine", AMBER, (68, 0.11))):
    times = c14.network_time(style, np.random.default_rng(1))
    ax.hist(times, bins=bins, weights=np.full(len(times), 1 / len(times)), color=color, alpha=0.85)
    ax.text(*xy, t(f"c14_net_{style}"), color=color, fontsize=9.5)
ax.yaxis.set_major_formatter(lambda y, _: fmt(y, 0, pct=True))
ax.set(xlabel=t("c14_net_x"), ylabel=t("c14_net_y"), xlim=(0, 140))
title(ax, t("c14_net_title"), t("c14_net_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Avec un appel, l'achat passe environ 6 ms sur le réseau ; avec huit appels successifs, environ 48 ms, et
# 79 ms ou plus pour un achat sur vingt. Ce n'est pas dramatique en soi. Mais chaque appel est aussi une **occasion de panne**,
# un délai d'attente à régler, un contrat à faire évoluer. (Le modèle ignore le temps des requêtes SQL, présent des deux
# côtés, et le fait que l'on pourrait lancer certains appels en parallèle.)
#
# **Le prix de ce confort.** La base devient un contrat commun : renommer une colonne peut toucher plusieurs services.
# C'est le sujet principal du cours 2.
#
# ## 4. L'intérieur d'un service de domaine
#
# Un service de domaine est assez gros pour avoir sa propre architecture. Deux découpes sont courantes.

# %%
c14.fig_inside()

# %% [markdown]
# Dans les deux cas, une **façade** reçoit les demandes et enchaîne les étapes : vérifier le siège, créer la commande,
# encaisser. Cette **orchestration** se fait par des appels de fonctions, dans un seul processus. En microservices, le
# même enchaînement passerait par le réseau.
#
# La découpe en couches est familière et rapide à mettre en place. La découpe en sous-domaines reprend l'idée du
# monolithe modulaire (chapitre 11) ; elle prépare une éventuelle séparation future. Le service Ventes, lui, garde les
# greffons du chapitre 13 pour les règles de chaque salle : les styles se combinent.
#
# ## 5. Le grand avantage : de vraies transactions
#
# Une **transaction ACID** garantit que plusieurs écritures réussissent toutes ou échouent toutes (atomicité), sans que
# les autres voient l'état intermédiaire (isolation), et que ce qui est validé survit à une panne (durabilité). Un
# service de domaine en profite pleinement, puisqu'il fait toutes les écritures lui-même.

# %%
c14.fig_rollback()

# %% [markdown]
# La carte est refusée ? `ROLLBACK`. Le siège n'a jamais été vendu, la commande n'a jamais existé. Remarquez que le
# service Ventes écrit lui-même « siège 12 vendu », dans la base partagée, au lieu de le demander à Placement : c'est ce
# qui permet la transaction.
#
# Comparons avec trois services fins, chacun avec sa base. Chaque écriture est **définitive** dès qu'elle est faite. Pour
# revenir en arrière, il faut une **mise à jour compensatoire** (*compensating update*) : une nouvelle action qui annule
# la précédente.

# %%
c14.fig_compensation()

# %% [markdown]
# Que se passe-t-il si un processus s'arrête au milieu ? Exécutons les deux versions avec de vraies bases SQLite, et
# coupons le programme au hasard entre deux étapes. Voici la version à un seul service.

# %%
print(inspect.getsource(c14.buy_in_one_service))

# %%
rates = np.array([0, 0.0025, 0.005, 0.01, 0.015, 0.02])
ghosts = {s: [c14.ghost_seats(s, q, np.random.default_rng(2)) for q in rates] for s in ("one", "many")}
fig, ax = plt.subplots(figsize=(8.8, 4.3))
ax.plot(rates, ghosts["many"], color=AMBER, marker="o")
ax.plot(rates, ghosts["one"], color=GREEN, marker="o")
ax.text(0.0125, 165, t("c14_ghost_many"), color=AMBER, ha="right", fontsize=9.5)
ax.text(0.0125, 9, t("c14_ghost_one"), color=GREEN, ha="right", fontsize=9.5)
ax.xaxis.set_major_formatter(lambda x, _: fmt(x, 1, pct=True))
for x, y in zip(rates[1:], ghosts["many"][1:]):
    ax.annotate(str(y), (x, y), xytext=(6, -10), textcoords="offset points", color=AMBER, fontsize=9)
ax.set(xlabel=t("c14_ghost_x"), ylabel=t("c14_ghost_y"), xticks=np.arange(0, 0.021, 0.005))
title(ax, t("c14_ghost_title"), t("c14_ghost_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Avec une transaction, **zéro** siège fantôme, quel que soit le taux d'arrêt : la base annule ce qui n'a
# pas été validé. Avec trois bases, 106 sièges sur 5 000 sont perdus quand chaque étape a 1 % de risque d'arrêt. Le soir
# du concert, ces places resteront vides alors qu'elles étaient demandées.
#
# Soyons justes : un système distribué sérieux ne s'arrête pas là. Il tient un **journal** des étapes en cours et
# reprend le travail au redémarrage (chapitres 15 et 18). On obtient alors la **cohérence à terme** (*eventual
# consistency*) : les données finissent par concorder. C'est réalisable, mais il faut l'écrire, le tester et le
# surveiller. Dans un service de domaine, la base le fait gratuitement.
#
# **La limite.** La transaction s'arrête au bord du service. L'émission des billets, dans un autre service, n'en fait pas
# partie : si elle échoue, il faut réessayer. On place donc les frontières là où l'on **accepte** ce décalage.
#
# ## 6. La granularité, un compromis
#
# | | Service de domaine (gros) | Microservice (fin) |
# |---|---|---|
# | Intégrité des données | transaction ACID dans le service | compensation, cohérence à terme |
# | Un changement dans le paiement | on reteste et redéploie **toutes** les ventes | on ne touche que le paiement |
# | Risque d'un déploiement | plus de fonctions exposées à une erreur | périmètre réduit |
# | Monter en charge | on copie aussi ce qui n'en a pas besoin | on copie juste ce qu'il faut |
# | Suivre une demande | un journal, un débogueur | une trace répartie entre plusieurs services |
# | Équipe nécessaire | modeste | plus d'automatisation, plus d'astreinte |
#
# La même propriété, la taille, crée l'avantage de la première ligne et les inconvénients des trois suivantes. Il
# n'existe pas de « bonne taille » universelle ; le chapitre 18 donne les forces qui poussent à couper ou à réunir.
#
# ## 7. L'interface et la passerelle
#
# ### Une ou plusieurs interfaces

# %%
c14.fig_interfaces()

# %% [markdown]
# **Lecture.** Backbeat a trois publics : les spectateurs, le personnel aux portes, les bureaux. Trois interfaces
# séparées (au centre) permettent de couper l'accès public aux outils internes, et de mettre à jour l'application des
# portes sans toucher au site. Une interface par service (à droite) va plus loin, mais le spectateur, lui, veut *un*
# site : il faut alors recoller les morceaux.
#
# ### Une passerelle devant les services

# %%
c14.fig_gateway()

# %% [markdown]
# Sans intermédiaire, chaque client connaît l'adresse de chaque service, et chaque service vérifie lui-même l'identité
# de l'appelant. Une **passerelle d'API** (*API gateway*) prend en charge ces préoccupations communes et répartit la
# charge entre instances. Elle est particulièrement utile dès que des partenaires extérieurs se connectent.
#
# **Les réserves.** C'est une pièce de plus à exploiter, un saut réseau de plus, et un point de passage unique qu'il faut
# doubler. Surtout, on n'y met **pas de règles métier** : une passerelle qui calcule des prix devient un petit bus
# d'entreprise, dont le chapitre 17 raconte les ennuis.
#
# | Situation | Choix raisonnable |
# |---|---|
# | un site, une équipe, quelques services | accès direct |
# | plusieurs types de clients, sécurité à centraliser | passerelle |
# | partenaires externes, quotas, facturation des appels | passerelle, presque toujours |
#
# > **À retenir.** Une architecture basée sur des services, c'est une interface, quelques gros services qui suivent les
# > domaines du métier, et souvent une base partagée. En partageant les données, les services s'appellent peu. En gardant
# > les étapes liées dans un même service, on conserve de vraies transactions. Le prix se paie sur la base, devenue un
# > contrat commun.
#
# **Suite :** [cours 2, données, pannes et évolution](14_lecture_2_data_failures_evolution.ipynb).
