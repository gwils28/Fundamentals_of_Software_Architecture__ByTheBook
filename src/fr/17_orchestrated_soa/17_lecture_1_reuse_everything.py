# %% [markdown]
# # Chapitre 17 - Cours 1 : tout réutiliser
#
# [English version](../../en/17_orchestrated_soa/17_lecture_1_reuse_everything.ipynb)
#
# Pourquoi étudier un style que presque personne ne choisit plus ? Parce qu'il est parti d'une idée que chacun de
# nous a déjà eue : « nous réécrivons sans cesse la même chose, mettons-la en commun une fois pour toutes ». La
# **SOA pilotée par l'orchestration** (*orchestration-driven service-oriented architecture*) a poussé cette idée jusqu'au
# bout. Ce cours la prend au sérieux, la construit en miniature, puis mesure ce qu'elle coûte.
#
# Plan :
# 1. Backbeat change de propriétaire
# 2. D'où vient l'idée
# 3. La topologie : quatre sortes de services et un bus
# 4. Le voyage d'une vente
# 5. Ce que coûte un passage obligé
# 6. Le client canonique
# 7. Réutiliser, c'est coupler
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 17. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import inspect
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import ch17_orchestrated_soa as c17
from archkit.plotting import set_style, title, RED, INK2, NEUTRAL, PRIMARY
set_style()

# %% [markdown]
# ## 1. Backbeat change de propriétaire
#
# Le groupe **Grand Tempo** (fictif) vient d'acheter Backbeat. Il possède aussi une radio, un magazine, un label, une
# boutique et une agence de voyages musicaux. Ses systèmes communiquent par un **bus de services d'entreprise** (en
# anglais *enterprise service bus*, ESB) installé il y a longtemps. Le directeur informatique du groupe demande :
# « Quand mettez-vous Backbeat sur le bus, comme tout le monde ? »
#
# Avant de répondre, il faut comprendre ce bus, et ce qui a poussé des gens intelligents à le construire.
#
# > **Attention au mot « service ».** Il désigne trois choses très différentes dans ce livre : un service de domaine
# > (chapitre 14) est un gros morceau de métier, un microservice (chapitre 18) est un petit morceau autonome, et un
# > service de SOA est une pièce technique réutilisable, dépendante des autres. Demandez toujours : *service de quoi ?*
#
# ## 2. D'où vient l'idée

# %%
c17.fig_forces()

# %% [markdown]
# **Lecture.** Le style apparaît à la fin des années 1990. Les systèmes d'exploitation, les bases et les serveurs
# d'applications se paient alors à la machine, et cher. Les entreprises grossissent par fusions, et chacune arrive avec
# sa propre définition du client. Les services informatiques réécrivent ce que leurs voisins ont déjà écrit. Dans ce
# contexte, **réutiliser au maximum** est une réponse logique.
#
# Un architecte juge donc une architecture avec les contraintes de *son* époque. Mais il se demande aussi : ces
# contraintes sont-elles encore les nôtres ? Aujourd'hui, un serveur s'obtient en une minute, et les logiciels libres
# ont fait disparaître une grande partie des licences.
#
# ## 3. La topologie : quatre sortes de services et un bus

# %%
c17.fig_taxonomy()

# %% [markdown]
# | Rangée | Contenu | Qui la définit | Test |
# |---|---|---|---|
# | **Services métier** | un nom, des entrées, des sorties, **aucun code** | le métier et ses analystes | « notre activité est-elle de... vendre des billets ? » oui |
# | **Bus et orchestration** | l'enchaînement des étapes, la conversion des messages, les transactions | l'équipe d'intégration | qui appelle qui, dans quel ordre |
# | **Services d'entreprise** | des briques fines et partagées par tout le groupe | des équipes de développement communes | « notre activité est-elle de... créer des clients ? » non, mais il le faut |
# | **Services applicatifs** | un besoin d'une seule application, non partagé | l'équipe de l'application | personne d'autre n'en veut |
# | **Services d'infrastructure** | sécurité, journaux, surveillance | l'exploitation | rien de métier |
#
# **Où est « vendre un billet » ?** Partout et nulle part : un nom en haut, un enchaînement dans le bus, cinq briques,
# des utilitaires. C'est le **partitionnement technique** (chapitre 9) poussé à l'extrême. Un domaine n'est plus un
# endroit du système, c'est un trajet.
#
# ## 4. Le voyage d'une vente
#
# Construisons le bus en miniature. Les processus sont de simples données : le service métier ne contient vraiment pas
# de code.

# %%
print(inspect.getsource(c17.Bus))
bus = c17.run_workflow("SellTicket")
for i, (depth, caller, name) in enumerate(bus.trace, 1):
    print(t("c17_trace", n=i, indent="   " * depth, caller=caller, name=name, layer=t(f"c17_y_{c17.LAYER[name]}")))
print(t("c17_trace_total", name="SellTicket", calls=len(bus.trace), messages=bus.messages))

# %% [markdown]
# Douze appels, chacun avec une demande et une réponse : le bus traite **24 messages** pour vendre *un* billet. Même
# `TakePayment` et `WriteAudit`, qui pourraient se parler, passent par lui.

# %%
c17.fig_flow()

# %% [markdown]
# **Lecture.** Aucun service ne connaît l'adresse d'un autre : tous connaissent le bus. Il y a de vrais avantages :
#
# - on remplace `VenueRules` sans prévenir ses clients ;
# - les conversions de format sont faites à un seul endroit ;
# - on voit passer tout le trafic, donc on peut tout journaliser ;
# - un vieux progiciel et un service neuf se parlent sans se connaître.
#
# Retenez cette liste : c'est elle qui explique ce qui **survit** aujourd'hui (cours 2).
#
# ## 5. Ce que coûte un passage obligé
#
# Le bus traite 16 messages à la fois, en 4 ms chacun. Une vente représente 280 ms de travail métier. Comparons la vente
# orchestrée (24 messages) avec une vente qui ne traverse le bus qu'une fois à l'aller et une fois au retour, tout le
# travail étant fait d'un bloc, comme dans un service de domaine. Durées inventées.

# %%
rates = np.array([10, 40, 80, 110, 130, 140, 150, 158, 164])
p95 = {m: [np.percentile(c17.bus_latency(r, np.random.default_rng(1), messages=m)[1], 95) for r in rates]
       for m in (24, 2)}
fig, ax = plt.subplots(figsize=(8.8, 4.3))
ax.plot(rates, p95[24], color=c17.SOA_COLOR, marker="o")
ax.plot(rates, p95[2], color=c17.DOMAIN_COLOR, marker="o")
ax.axvline(c17.bus_capacity(), color=RED, ls="--", lw=1.2)
ax.text(c17.bus_capacity() + 2, 0.12, t("c17_lat_cap", n=fmt(c17.bus_capacity(), 0)), color=RED, fontsize=9.5)
ax.text(60, 0.44, t("c17_lat_soa"), color=c17.SOA_COLOR, ha="center", fontsize=9.5)
ax.text(60, 0.24, t("c17_lat_once"), color=c17.DOMAIN_COLOR, ha="center", fontsize=9.5)
ax.set(xlabel=t("c17_lat_x"), ylabel=t("c17_seconds"), ylim=(0, 0.95), xlim=(0, 200))
title(ax, t("c17_lat_title"), t("c17_lat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À faible charge, la traversée répétée coûte déjà un tiers de temps en plus (0,41 s contre 0,30 s). Puis
# l'attente s'envole à l'approche de $16 / (24 \times 0{,}004) \approx 167$ ventes par seconde. Dans la version à deux
# messages, le même bus tiendrait douze fois plus.
#
# Soyons honnêtes : on peut ajouter des serveurs au bus, et les éditeurs l'ont fait avec talent. C'est pourquoi les
# auteurs accordent à ce style **quatre étoiles en scalabilité**, mais seulement deux en réactivité : on sait élargir le
# bus, on ne sait pas raccourcir le trajet.
#
# ## 6. Le client canonique
#
# Les six sociétés du groupe ont toutes une notion de « client ». Le mot d'ordre est donc d'en faire **un seul** service,
# avec un format unique dit **canonique**. Regardons ce qu'il contient.

# %%
matrix = c17.field_matrix()
fig, ax = plt.subplots(figsize=(10.6, 4.4))
ax.pcolormesh(matrix, cmap=ListedColormap([NEUTRAL[200], PRIMARY[400]]), edgecolors="white", lw=3)
for i, row in enumerate(matrix):
    ax.text(12.15, i + 0.5, t("c17_can_used", p=fmt(row.mean(), 0, pct=True)), va="center", fontsize=9.5, color=INK2)
ax.set_xticks(np.arange(12) + 0.5, [t(f"c17_f_{f}") for f in c17.FIELDS], rotation=35, ha="right")
ax.set_yticks(np.arange(6) + 0.5, [t(f"c17_d_{d}") for d in c17.DIVISIONS])
ax.invert_yaxis()
ax.set_xlim(0, 13.6)
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c17_can_title"), t("c17_can_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Seuls le nom et l'e-mail servent à tout le monde. En moyenne, une société utilise **36 %** des champs. La
# billetterie doit pourtant connaître le numéro de passeport exigé par les voyages, le protéger, et suivre ses
# changements de format.
#
# Le problème est plus profond qu'une question de place. « Client » n'a pas le même **sens** partout : pour le
# magazine, c'est une adresse de livraison ; pour la radio, un auditeur qui n'a peut-être rien acheté. La conception
# pilotée par le domaine (DDD) en a tiré une leçon opposée : à chaque **contexte délimité** (*bounded context*) sa
# définition, et une traduction explicite aux frontières.
#
# ## 7. Réutiliser, c'est coupler

# %%
c17.fig_reuse()

# %% [markdown]
# **Lecture.** À gauche, six copies : si la boutique ajoute la taille de vêtement, personne d'autre ne le sait. À droite,
# une seule copie, et six dépendants : le même ajout oblige les cinq autres à vérifier que rien n'est cassé. Le code en
# double a disparu, **les dépendances l'ont remplacé**.
#
# Mesurons ce troc sur sept notions du groupe. On les met en commun une par une, en commençant par celle qui supprime le
# plus de code en double. À chaque étape, on compte sur le graphe des dépendances combien de sociétés doivent retester
# quand une notion change.

# %%
order = sorted(c17.NOTIONS, key=lambda n: -c17.NOTIONS[n][1] * (len(c17.NOTIONS[n][0]) - 1))
steps = [order[:k] for k in range(len(order) + 1)]
x, y = [c17.duplicated_lines(s) for s in steps], [c17.blast_radius(s) for s in steps]
fig, ax = plt.subplots(figsize=(9, 4.7))
ax.plot(x, y, color=c17.SOA_COLOR, marker="o")
for k, (a, b) in enumerate(zip(x, y)):
    name = "+ " + t(f"c17_n_{order[k - 1]}") if k else t("c17_trade_none")
    ax.annotate(name, (a, b), xytext=(8, -13), textcoords="offset points", fontsize=9.5, color=INK2)
ax.xaxis.set_major_formatter(lambda v, _: fmt(v, 0))
ax.invert_xaxis()
ax.set(xlabel=t("c17_trade_x"), ylabel=t("c17_trade_y"), ylim=(0.7, 4.4), xlim=(12900, -1300))
title(ax, t("c17_trade_title"), t("c17_trade_sub"))
fig.tight_layout()
plt.show()
for k in (0, 1, 7):
    print(fmt(x[k], 0), fmt(y[k], 2))

# %% [markdown]
# **Lecture.** Au départ, 12 200 lignes en double, et un changement ne touche qu'une société. À l'arrivée, plus aucun
# doublon, mais un changement en touche presque quatre sur six (3,86 en moyenne). Remarquez que les dépendances se
# **propagent** : le magazine n'appelle jamais Paiement, mais il utilise Facture, qui s'appuie sur Paiement. Un changement de
# Paiement l'atteint donc quand même.
#
# La courbe ne dit pas « ne partagez rien ». Elle dit que chaque point est un **choix**. Mettre en commun Artiste, qui
# change rarement, est une bonne affaire. Mettre en commun Client, qui change tous les mois, en est une mauvaise. La SOA
# avait supprimé cette question en répondant toujours « oui ». L'exercice B3 la rouvre.
#
# > **À retenir.** La SOA orchestrée range les services par nature technique (métier, entreprise, applicatif,
# > infrastructure) et fait tout passer par un bus. Son but, la réutilisation, répondait à de vraies contraintes. Son
# > prix : un domaine éparpillé, un passage obligé, et un couplage qui grandit avec chaque mise en commun. **La
# > réutilisation se réalise par le couplage** : on ne peut pas avoir l'une sans l'autre.
#
# **Suite :** [cours 2, ce que l'histoire nous apprend](17_lecture_2_lessons_and_legacy.ipynb).
