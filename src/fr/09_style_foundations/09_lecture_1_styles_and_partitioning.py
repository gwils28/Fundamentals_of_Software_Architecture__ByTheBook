# %% [markdown]
# # Chapitre 9 - Cours 1 : styles, boue et partitionnement
#
# [English version](../../en/09_style_foundations/09_lecture_1_styles_and_partitioning.ipynb)
#
# Les chapitres 10 à 18 présentent chacun un style d'architecture. Avant de les comparer, il faut des bases communes.
# Que signifie exactement « style » ? Que se passe-t-il quand on n'en choisit aucun ? Et quelle est la première
# question à trancher ? Ce cours y répond, avec deux expériences.
#
# Plan :
# 1. Style ou pattern ?
# 2. L'absence de style : la grosse boule de boue
# 3. Séparer les machines : client, serveur, niveaux
# 4. Ranger le code : partitionnement technique ou par domaine
# 5. La loi de Conway
# 6. Quatre types d'équipes
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 9. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch09_foundations as c9
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, suptitle, GREEN, BLUE, RED, NEUTRAL
set_style()

# %% [markdown]
# ## 1. Style ou pattern ?
#
# **Le problème.** « On fait des microservices avec du CQRS et un disjoncteur. » Trois mots savants, mais deux
# niveaux différents. Les confondre conduit à croire qu'un bon pattern remplace une bonne architecture.
#
# **L'intuition.** En musique, le *bebop* est un style : il annonce un tempo, une formation, une manière d'improviser.
# La *montée chromatique* est une formule que l'on place à un endroit précis, et que l'on retrouve dans plusieurs
# styles.
#
# **La définition.** Un **style d'architecture** décrit la forme de l'ensemble. Son nom résume cinq choix à la fois.

# %%
d = Diagram(12.6, 5.4, title=t("c9_facets_title"), subtitle=t("c9_facets_sub"))
d.box(6.0, 4.9, t("style_modular_monolith"), w=4.2, h=0.6, kind="primary", bold=True)
d.box(10.4, 4.9, t("style_microservices"), w=4.0, h=0.6, kind="blue", bold=True)
for i, facet in enumerate(["topology", "physical", "deploy", "talk", "data"]):
    y = 4.05 - 0.82 * i
    d.box(1.9, y, t("c9_f_" + facet), w=3.4, h=0.62, kind="neutral", bold=True)
    d.box(6.0, y, t("c9_m_" + facet), w=4.2, h=0.62, kind="primary")
    d.box(10.4, y, t("c9_s_" + facet), w=4.0, h=0.62, kind="blue")
d.show()

# %% [markdown]
# Voilà pourquoi les noms de styles sont précieux : deux mots suffisent pour évoquer tout un ensemble, avec ses forces
# et ses faiblesses connues.
#
# Un **pattern**, lui, est une solution éprouvée à **un problème précis dans un contexte précis**. Il s'utilise à
# l'intérieur d'un style, et le même pattern sert dans plusieurs styles.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.6))
d = Diagram(6.6, 4.4, title=t("c9_zoom_style"), ax=axes[0])
site = d.box(3.3, 3.85, t("user_interface"), w=2.0, h=0.6)
services = [d.box(1.1 + 2.2 * i, 2.3, t("c9_" + k), w=1.7, h=0.75, kind="primary") for i, k in enumerate(["venues", "sales", "access"])]
base = d.db(1.7, 0.65, t("database"), w=2.6)
bank = d.box(5.2, 0.65, t("c9_bank"), w=1.7, h=0.7, kind="neutral")
for s in services:
    d.arrow(site, s, src="bottom", dst="top")
for s in services[:2]:
    d.arrow(s, base, src="bottom", dst="top")
d.arrow(services[1], bank, src="bottom", dst="top", color=RED, lw=2.4)
d.check()
d = Diagram(6.6, 4.4, title=t("c9_zoom_pattern"), ax=axes[1])
sales = d.box(1.1, 2.3, t("c9_sales"), w=1.7, h=0.75, kind="primary")
breaker = d.box(3.4, 2.3, t("c9_breaker"), w=1.7, h=0.9, kind="accent", bold=True)
bank = d.box(5.6, 2.3, t("c9_bank"), w=1.5, h=0.75, kind="neutral")
back = d.box(3.4, 0.6, t("c9_fallback"), w=2.7, h=0.9, kind="ghost", fontsize=9)
d.arrow(sales, breaker, color=RED, lw=2.4)
d.arrow(breaker, bank, color=RED, lw=2.4)
d.arrow(breaker, back, ls=":")
d.check()
suptitle(fig, t("c9_zoom_title"), t("c9_zoom_sub"), y=1.06)
fig.tight_layout()
plt.show()

# %% [markdown]
# Un disjoncteur coupe les appels vers une banque en panne, pour ne pas attendre à chaque fois. Il améliore **une
# flèche**. Il ne dit rien de la façon dont Backbeat est découpé.
#
# | | Style | Pattern |
# |---|---|---|
# | Portée | tout le système | un problème localisé |
# | Répond à | « à quoi ressemble l'ensemble ? » | « comment résoudre *ceci* ? » |
# | Combien en utiliser ? | un principal, parfois une combinaison (chapitre 19) | autant que de problèmes |
# | Changer d'avis coûte | des mois | des jours |
# | Exemples | en couches, microservices | disjoncteur, saga, CQRS (chapitre 20) |
#
# **La limite de cette distinction.** Elle n'est pas étanche. Les couches sont un style quand elles organisent tout le
# système, et un pattern quand elles organisent l'intérieur d'un service. Demandez-vous toujours : *à quelle échelle ?*
#
# **D'où viennent les styles ?** Personne ne les décrète. Un architecte combine des outils nouveaux pour régler un
# problème agaçant, d'autres l'imitent, et l'usage finit par recevoir un nom. Le nom est donc une **étiquette**, pas un
# ordre : « microservices » n'oblige pas à faire les services les plus petits possible.
#
# ## 2. L'absence de style : la grosse boule de boue
#
# Que se passe-t-il si personne ne choisit ? On obtient tout de même une architecture : la **grosse boule de boue**
# (*Big Ball of Mud*). Le nom vient d'un article de Brian Foote et Joseph Yoder, en 1997. Tout dépend de tout, et
# personne n'ose plus rien modifier.
#
# Personne ne la construit exprès. Regardons-la pousser. Soixante classes, réparties en six modules. À chaque étape, un
# développeur ajoute une dépendance entre deux classes. Dans le premier monde, il prend la première classe utile, où
# qu'elle soit. Dans le second, l'équipe suit **deux règles** : on ne traverse les modules que dans un sens, et
# seulement en passant par la **façade** du module visé (sa première classe).

# %%
fig, axes = plt.subplots(1, 2, figsize=(11.5, 6.4))
for ax, disciplined, name in [(axes[0], False, "c9_mud_left"), (axes[1], True, "c9_mud_right")]:
    code = c9.code_graph(c9.grow_code(150, np.random.default_rng(3), disciplined))
    c9.draw_circle(ax, code)
    title(ax, t(name))
    print(t("c9_mud_print", case=t(name), n=code.number_of_edges(), x=fmt(c9.mean_impact(code), 0, pct=True)))
suptitle(fig, t("c9_mud_title"), t("c9_mud_sub"))
fig.tight_layout(rect=(0, 0, 1, 0.92))
plt.show()

# %% [markdown]
# **Lecture.** Les deux dessins contiennent **le même nombre de traits**. À gauche, ils vont partout. À droite, la
# plupart restent dans leur module, et les autres convergent vers quelques façades. L'effet sur le travail quotidien est
# énorme : à gauche, un changement peut toucher presque toutes les classes.
#
# Mais comment en arrive-t-on là sans s'en rendre compte ? Traçons la même mesure au fil du temps.

# %%
sizes = np.arange(0, 181, 10)
fig, ax = plt.subplots(figsize=(9.5, 4.6))
for disciplined, color, name, spot in [(False, RED, "c9_mud_left", (134, 86)), (True, GREEN, "c9_mud_right", (150, 25))]:
    ax.plot(sizes, 100 * c9.impact_curve(sizes, disciplined), color=color, marker="o", ms=4)
    ax.text(*spot, t(name), color=color, fontsize=10, ha="right" if not disciplined else "left")
ax.axvline(60, color=NEUTRAL[400], ls=":", lw=1.5)
ax.text(58, 70, t("c9_curve_one"), ha="right", fontsize=9)
ax.set_ylim(0, 100)
ax.set_xlabel(t("c9_curve_x"))
ax.set_ylabel("%")
title(ax, t("c9_curve_title"), t("c9_curve_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Pendant les premières dizaines de dépendances, les deux courbes se confondent. Rien n'alerte. Puis, un
# peu après une dépendance par classe, la courbe sans règle **décolle** : moins de 10 % à 60 dépendances, 49 % à 100, 84 % à 150.
# C'est un phénomène de **seuil**, bien connu dans les réseaux aléatoires : de petits groupes séparés se rejoignent
# soudain en un seul.
#
# Avec les règles, l'effet n'est pas nul : la courbe verte monte aussi, à 34 % pour 150 dépendances. Les règles ne
# suppriment pas le couplage, elles le **ralentissent** et le rendent prévisible.
#
# Deux leçons :
# - quand la boue se voit, il est déjà tard. Il faut des contrôles automatiques **avant** (chapitre 6) ;
# - la quantité de dépendances compte moins que leur **organisation**.
#
# *Ce que le modèle ignore* : un vrai développeur n'ajoute pas des liens au hasard, et atteindre une classe ne veut pas
# dire la casser. Le pourcentage est un risque, pas un nombre de pannes.
#
# **Est-ce toujours une erreur ?** Pour un prototype à jeter ou un script d'une semaine, la boue est rationnelle : on ne
# range pas une tente. Le danger commence quand le prototype survit.
#
# ## 3. Séparer les machines : client, serveur, niveaux
#
# Au tout début, un programme et sa machine ne faisaient qu'un : c'est l'architecture **unitaire**. Elle existe encore
# dans une montre ou un capteur. Ailleurs, on a vite séparé. L'histoire se résume à une question répétée : **où faire
# passer la coupure ?**

# %%
d = Diagram(13, 5.4, title=t("c9_tiers_title"), subtitle=t("c9_tiers_sub"), scale=0.92)
parts = [("ui", "primary"), ("logic", "accent"), ("store", "blue")]
frames = [[(0, 1, 2)], [(0, 1), (2,)], [(0,), (1, 2)], [(0,), (1,), (2,)]]
ys = [4.05, 2.65, 1.2]
for col, groups in enumerate(frames):
    x = 1.75 + 3.17 * col
    d.text(x, 5.15, t(f"c9_tier_{col}"), fontsize=11, fontweight="bold")
    zones = []
    for g in groups:
        top, low = ys[g[0]] + 0.5, ys[g[-1]] - 0.5
        zones.append(d.zone(x, (top + low) / 2, 2.6, top - low, kind="ghost"))
        for k in g:
            d.box(x, ys[k], t("c9_" + parts[k][0]), w=1.9, h=0.65, kind=parts[k][1])
    for a, z in zip(zones, zones[1:]):
        d.arrow(a, z, src="bottom", dst="top", style="<|-|>")
d.show()

# %% [markdown]
# - **Bureau et base** : une application installée sur le poste, une base sur un serveur. Écrans riches, mais il faut
#   mettre à jour chaque poste.
# - **Navigateur et serveur** : plus rien à installer. C'est le cas du site de Backbeat. Les applications JavaScript
#   d'une seule page ont ensuite ramené une partie du métier dans le navigateur, comme un retour vers la colonne
#   précédente.
# - **Trois niveaux** : un serveur d'application entre les écrans et les données, très en vogue à la fin des années
#   1990.
#
# Chaque coupure apporte une liberté (faire évoluer ou renforcer une partie sans l'autre) et un coût (le réseau, dont le
# [cours 2](09_lecture_2_distributed_fallacies.ipynb) détaille les pièges). Richards et Ford racontent une conséquence
# inattendue : Java a intégré très tôt la *sérialisation* des objets, pour ces fameux trois niveaux. La mode est passée,
# le mécanisme est resté, et il gêne encore l'évolution du langage. **Une architecture à la mode laisse des traces
# longtemps après elle.**
#
# ## 4. Ranger le code : partitionnement technique ou par domaine
#
# Voici la première vraie question de structure : **que lit-on au premier niveau des dossiers ?**
#
# - **Partitionnement technique** : les tiroirs portent des noms de techniques. Présentation, métier, persistance.
# - **Partitionnement par domaine** : les tiroirs portent des noms d'activités. Catalogue, commandes, paiements,
#   billets.
#
# Le code est le même. Seul le rangement change.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 5))
d = Diagram(7, 4.9, title=t("c9_grid_tech"), ax=axes[0])
for i, layer in enumerate(c9.LAYERS):
    y = 4.0 - 1.55 * i
    d.zone(3.5, y, 6.8, 1.4, t("c9_l_" + layer), kind="blue", ls="-")
    for j, dom in enumerate(c9.DOMAINS):
        d.box(1.0 + 1.67 * j, y - 0.15, t("bb_" + dom), w=1.5, h=0.65, kind="accent" if dom == "orders" else "neutral", fontsize=9)
d.check()
d = Diagram(7, 4.9, title=t("c9_grid_dom"), ax=axes[1])
for j, dom in enumerate(c9.DOMAINS):
    x = 0.95 + 1.7 * j
    d.zone(x, 2.45, 1.58, 4.5, t("bb_" + dom), kind="primary", ls="-")
    for i, part in enumerate("pbd"):
        d.box(x, 3.55 - 1.2 * i, t("c9_l_" + part), w=1.3, h=0.7, kind="accent" if dom == "orders" else "neutral", fontsize=9)
d.check()
suptitle(fig, t("c9_grid_title"), t("c9_grid_sub"), y=1.05)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, une demande banale du métier traverse **trois tiroirs**. Si une équipe possède chaque tiroir, il
# faut trois équipes pour un tarif étudiant. À droite, tout est au même endroit. Mais inversons la demande : « changer
# de base de données ». À gauche, un tiroir ; à droite, les quatre.
#
# La bonne réponse dépend donc de la **nature des changements**. Mesurons. On simule des demandes : certaines concernent
# un domaine et touchent la plupart de ses couches, d'autres sont purement techniques et touchent la plupart des
# domaines. Combien de tiroirs faut-il ouvrir en moyenne ?

# %%
shares = np.linspace(0, 1, 21)
result = np.array([c9.partitions_touched(s, np.random.default_rng(0)) for s in shares])
flip = shares[np.argmax(result[:, 0] > result[:, 1])]
fig, ax = plt.subplots(figsize=(9, 4.4))
ax.plot(100 * shares, result[:, 0], color=GREEN)
ax.plot(100 * shares, result[:, 1], color=BLUE)
ax.text(78, 2.95, t("c9_part_dom"), color=GREEN, ha="right", fontsize=10)
ax.text(78, 1.12, t("c9_part_tech"), color=BLUE, ha="right", fontsize=10)
ax.axvline(100 * flip, color=NEUTRAL[400], ls=":", lw=1.5)
ax.set_ylim(0.8, 3.4)
ax.set_xlabel(t("c9_part_x"))
title(ax, t("c9_part_title"), t("c9_part_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche du graphique, tout vient du métier : le partitionnement par domaine ouvre 1 tiroir, le technique
# 2,4 en moyenne. À droite, tout est technique : 3,2 contre 1. Les courbes se croisent vers **40 % de changements
# techniques**.
#
# Où se trouve votre projet ? Il suffit de classer les cinquante dernières demandes pour le savoir. Dans la plupart des
# logiciels de gestion, le métier domine. Cela explique pourquoi le partitionnement par domaine a gagné du terrain,
# aussi bien dans les monolithes que dans les microservices. *Ce que le modèle ignore* : la taille des tiroirs, et le
# fait qu'une demande technique est souvent plus longue, mais se planifie mieux.
#
# | | Technique | Par domaine |
# |---|---|---|
# | On retrouve vite | tout le code d'un même type | tout le code d'une activité |
# | Une demande métier | traverse les couches | reste dans un domaine |
# | Une demande technique | reste dans une couche | traverse les domaines |
# | Équipes | par spécialité | pluridisciplinaires |
# | Passage à des services | difficile : les données sont mêlées | plus facile : les frontières existent |
# | Risque propre | des domaines dilués partout | du code technique dupliqué |
# | Styles | en couches, pipeline, piloté par événements | monolithe modulaire, services, microservices |
#
# **On peut imbriquer les deux.** À droite de la figure, chaque domaine contient ses propres couches. La question ne
# porte que sur le **premier niveau**, celui qui façonne tout le reste.
#
# ## 5. La loi de Conway
#
# En 1968, Melvin Conway publie une observation devenue célèbre : une organisation qui conçoit un système produit une
# copie de sa propre structure de communication. Dit autrement : **montrez-moi vos équipes, je dessinerai votre
# logiciel.**

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
for ax, name, teams, parts, note, kind in [
        (axes[0], "c9_conway_l", ["web", "back", "dba"], ["l_presentation", "l_business", "l_persistence"], "c9_conway_note_l", "blue"),
        (axes[1], "c9_conway_r", ["venues", "sales", "access"], ["venues", "sales", "access"], "c9_conway_note_r", "primary")]:
    d = Diagram(7, 4.6, title=t(name), ax=ax)
    boxes = []
    for i, (team, part) in enumerate(zip(teams, parts)):
        x = 1.2 + 2.3 * i
        who = d.person(x, 3.75, t("c9_team_" + team), kind=kind)
        box = d.box(x, 1.75, t("c9_" + part), w=1.75, h=0.9, kind=kind, bold=True)
        d.arrow((x, 2.95), box)
        boxes.append(box)
    for a, z in zip(boxes, boxes[1:]):
        d.arrow(a, z, color=RED if kind == "blue" else None, lw=2.6 if kind == "blue" else 1.0, style="<|-|>" if kind == "blue" else "-|>")
    d.note(3.5, 0.55, t(note), fontsize=9.5)
    d.check()
suptitle(fig, t("c9_conway_title"), t("c9_conway_sub"), y=1.05)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, trois équipes spécialisées fabriquent naturellement trois couches, et chaque demande devient une
# négociation entre elles. À droite, trois équipes par activité fabriquent trois domaines. Des échanges subsistent, mais
# une demande ordinaire reste dans une seule équipe.
#
# La conséquence est pratique : **dessiner une architecture contre l'organisation, c'est perdre d'avance**. Certaines
# entreprises prennent donc la loi à l'envers : elles forment d'abord les équipes qui produiront naturellement
# l'architecture voulue. C'est la **manœuvre de Conway inversée**. Son coût est humain : on ne déplace pas des personnes
# comme des boîtes, et une réorganisation ratée abîme plus qu'un mauvais schéma.
#
# ## 6. Quatre types d'équipes
#
# Matthew Skelton et Manuel Pais ont prolongé cette idée dans « Team Topologies ». Ils proposent quatre types d'équipes.
# Les chapitres sur les styles diront à chaque fois comment ces équipes s'y trouvent.

# %%
d = Diagram(13, 6.3, title=t("c9_topo_title"), subtitle=t("c9_topo_sub"), scale=0.92)
d.zone(4.75, 3.95, 9.1, 4.2, t("c9_topo_stream"), kind="primary", fontsize=10)
streams = [d.box(4.75, 5.15 - 1.2 * i, t(f"c9_topo_s{i}"), w=8.3, h=0.8, kind="primary", fontsize=11) for i in range(3)]
enabling = d.box(11.4, 5.05, t("c9_topo_enab"), w=2.9, h=1.5, kind="accent")
expert = d.box(11.4, 2.75, t("c9_topo_comp"), w=2.9, h=1.5, kind="plum")
platform = d.box(6.4, 0.6, t("c9_topo_plat"), w=12.4, h=0.9, kind="blue", fontsize=11)
d.arrow(enabling, streams[0], ls="--", src="left", dst="right")
d.arrow(expert, streams[2], src="left", dst="right")
for x in (2.5, 4.75, 7.0):
    d.arrow((x, 1.05), (x, 1.85), color=BLUE)
d.show()

# %% [markdown]
# | Type d'équipe | Sa mission | Chez Backbeat | Le piège |
# |---|---|---|---|
# | Alignée sur un flux | livrer une activité de bout en bout | Ventes, Accès, Salles | lui confier trop de sujets à la fois |
# | Facilitatrice | transmettre un savoir-faire, puis partir | tests de charge avant l'été | devenir indispensable |
# | Sous-système complexe | maîtriser une partie qui demande des experts | dessin et calcul des plans de salle | en créer une par sujet difficile |
# | Plateforme | offrir des services internes en libre-service | déploiement, surveillance, bases | imposer au lieu de rendre service |
#
# L'idée commune est la **charge mentale** : une équipe ne peut maîtriser qu'une quantité limitée de choses. Les trois
# derniers types existent pour en retirer des épaules du premier.
#
# **Les limites.** Le modèle suppose assez de monde. À l'étape « Club », Backbeat a quatre développeurs : ils forment une
# seule équipe alignée sur tout. Parler de plateforme à ce stade serait une distraction.
#
# > **À retenir.** Un style décrit la forme de tout le système en cinq facettes ; un pattern résout un problème local.
# > Sans style ni contrôle, la boue s'installe d'un coup, bien après les premières facilités. Le premier choix de
# > structure est le partitionnement : technique si les changements sont surtout techniques, par domaine sinon. Et
# > l'organisation des équipes pèse autant que le code.
#
# **Suite :** [cours 2, les illusions de l'informatique distribuée](09_lecture_2_distributed_fallacies.ipynb).
