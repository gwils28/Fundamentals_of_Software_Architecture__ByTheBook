# %% [markdown]
# # Chapitre 3 - Cours 1 : modules, granularité et cohésion
#
# [English version](../../en/03_modularity/03_lecture_1_modules_and_cohesion.ipynb)
#
# Personne ne demande jamais un logiciel « modulaire ». Le directeur de Backbeat veut des billets vendus et des
# nouveautés livrées. Pourtant, si le code n'est pas bien découpé, chaque nouveauté coûte un peu plus cher que la
# précédente. La modularité est une qualité **implicite** : on ne la remarque que lorsqu'elle manque.
#
# Elle ne se maintient pas toute seule. Comme une cave que personne ne range, un code sans entretien tend vers le
# désordre. Encore faut-il savoir ce que « bien rangé » veut dire, et si possible le **mesurer**. C'est l'objet de ce
# chapitre.
#
# Plan :
# 1. Qu'est-ce qu'un module ?
# 2. Modularité et granularité : deux idées à ne pas confondre
# 3. La cohésion : ce qui mérite d'être ensemble
# 4. Un module ou deux ?
# 5. Mesurer le manque de cohésion
# 6. Ce que la mesure ne voit pas
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 3. Les textes,
# figures, code et données de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch03_modularity as c3
from archkit.plotting import set_style, title, SEQ, RED, BLUE, AMBER, INK, BG
set_style()

# %% [markdown]
# ## 1. Qu'est-ce qu'un module ?
#
# Nous suivrons le livre : un **module** est un *regroupement logique de code lié*. Selon le langage, ce sera un paquet,
# un espace de noms, une classe, un ensemble de fonctions. Deux précisions évitent bien des malentendus.
#
# - **Logique ne veut pas dire physique.** Deux modules peuvent vivre dans le même programme, livrés ensemble. Les
#   séparer physiquement (deux services, deux serveurs) est une *autre* décision, bien plus coûteuse. On peut avoir un
#   programme unique très modulaire, et vingt services inextricablement mêlés.
# - **Un module est aussi un espace de noms.** Backbeat a une « commande » de billets et une « commande » de matériel
#   pour les salles. `orders.Order` et `supplies.Order` peuvent coexister, parce que le module lève l'ambiguïté.
#
# Pourquoi l'architecte s'intéresse-t-il à la façon dont les développeurs rangent leur code ? Parce que ce rangement
# fixe ce qui sera facile plus tard. Si Paiements et Commandes sont emmêlés, on ne pourra ni réutiliser l'un sans
# l'autre, ni les confier à deux équipes, ni les séparer le jour où la charge l'exigera.
#
# ## 2. Modularité et granularité
#
# - La **modularité** répond à la question : *découpe-t-on, et selon quelles lignes ?*
# - La **granularité** répond à la question : *quelle taille font les morceaux ?*
#
# Mark Richards conseille d'embrasser la première et de se méfier de la seconde. Voyons pourquoi. Voici 18 petites
# responsabilités de Backbeat (chercher un concert, bloquer un siège, calculer une remise, etc.), reliées par les appels
# qu'elles échangent lors d'un achat. Nous les répartissons en 1, 6 ou 18 modules, avec un algorithme qui cherche à
# garder ensemble celles qui se parlent beaucoup.

# %%
c3.cuts_figure((1, 6, 18))

# %% [markdown]
# **Lecture.** Une couleur par module ; un trait rouge est un appel qui franchit une frontière ; plus il est épais, plus
# l'appel est fréquent. Le code à relire est la taille moyenne, en part du total, du module où tombe un changement.
#
# - Avec **un seul module**, aucun appel ne franchit de frontière, mais il faut toujours tout relire : rien ne dit où
#   s'arrête l'effet d'une modification.
# - Avec **dix-huit modules**, chacun est minuscule, mais tous les appels sortent. On a remplacé la complexité *dans* les
#   morceaux par de la complexité *entre* les morceaux.
# - Avec **six modules**, 13 % des appels franchissent une frontière, et l'on relit 17 % du code.
#
# Les deux grandeurs évoluent en sens inverse. Traçons-les pour toutes les tailles.

# %%
graph = c3.task_graph()
sizes = np.arange(1, 19)
cross = np.array([c3.crossing_share(graph, c3.cut(graph, k)) for k in sizes])
read = np.array([c3.reading_share(c3.cut(graph, k)) for k in sizes])
fig, ax = plt.subplots(figsize=(9.5, 4.4))
ax.plot(sizes, read, color=BLUE, marker="o", label=t("c3_gran_read"))
ax.plot(sizes, cross, color=RED, marker="o", label=t("c3_gran_cross"))
ax.plot(sizes, read + cross, color=AMBER, lw=3, alpha=0.6, label=t("c3_gran_sum"))
best = int((read + cross).argmin())
ax.scatter(sizes[best], (read + cross)[best], s=180, facecolors="none", edgecolors=AMBER, lw=2.2, zorder=5)
ax.set_xticks([1, 3, 6, 9, 12, 15, 18])
ax.set_ylim(0, 1.12)
ax.set_xlabel(t("c3_gran_x"))
ax.set_ylabel(t("c3_gran_y"))
ax.legend(loc="upper center")
title(ax, t("c3_gran_title"), t("c3_gran_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, on souffre parce que les morceaux sont trop gros ; à droite, parce qu'ils sont trop fins. Entre
# les deux s'étend une zone confortable, ici de 4 à 7 modules. Le minimum (cercle) tombe à 6, et ce sont exactement les
# six domaines métier : catalogue, placement, commandes, paiements, billets, reversements.
#
# **Ne pas en déduire trop.** Ajouter les deux courbes avec le même poids est arbitraire, et ce graphe d'appels a été
# construit pour l'exemple. Ce qui se généralise, c'est la **forme** : passé un certain point, découper davantage fait
# *remonter* le coût. Et ce coût change d'échelle quand les morceaux sont des services : un appel entre modules prend
# des nanosecondes, un appel réseau des millisecondes, et il peut échouer. Le livre appelle le résultat d'un découpage
# trop fin un *monolithe distribué* : les inconvénients des deux mondes.
#
# | | Morceaux plus gros | Morceaux plus fins |
# |---|---|---|
# | Avantages | peu d'échanges, transactions simples, tout est à portée de main | chacun se lit vite, se teste seul, se confie à une équipe |
# | Inconvénients | l'effet d'un changement est difficile à borner | beaucoup d'échanges, contrats à maintenir, vue d'ensemble perdue |
# | À préférer si | l'équipe est petite, le domaine encore mal compris | les morceaux changent à des rythmes différents |
#
# **En cas de doute**, commencer plus gros. Il est plus facile de couper un module cohérent que de recoller deux services
# séparés à tort.
#
# ## 3. La cohésion
#
# Reste la question centrale : *selon quelles lignes découper ?* On cherche des morceaux **cohésifs**. La cohésion est le
# degré auquel les parties d'un module méritent d'être ensemble.
#
# Larry Constantine en donne un test négatif, que l'on peut reformuler ainsi : si l'on coupe un module réellement
# cohésif, les moitiés passent leur temps à s'appeler, et le code devient moins lisible. Une bonne coupe ne fait pas mal.
#
# On distingue traditionnellement sept niveaux, selon la *raison* qui a fait ranger le code ensemble.

# %%
c3.cohesion_ladder()

# %% [markdown]
# **Lecture.** En haut, le vert : les parties ont besoin les unes des autres. Au milieu, l'ambre : elles ne partagent
# qu'un ordre ou un moment. En bas, le rouge : elles ne partagent qu'une étiquette, ou rien.
#
# Deux niveaux méritent une remarque :
#
# - la cohésion **logique** trompe, parce qu'elle a l'air bien rangée. Un module « exports » contient des fonctions qui se
#   ressemblent mais ne changent jamais ensemble. Le jour où le format PDF des billets change, c'est du côté des billets
#   que l'on regarde ;
# - la cohésion **temporelle** est parfois inévitable (il faut bien un endroit où tout démarre). L'important est que ce
#   module ne contienne *rien d'autre*.
#
# > **Une question suffit souvent :** « *si je modifie ceci, est-ce que je modifie aussi cela ?* » Oui, presque toujours :
# > ensemble. Presque jamais : séparés.
#
# ## 4. Un module ou deux ?
#
# La cohésion se discute. Prenons le module Clients de Backbeat, avec six fonctions. Les deux dernières (lister et annuler
# les billets d'un client) sont-elles à leur place ?

# %%
c3.customer_figure()

# %% [markdown]
# **Lecture.** À gauche, un module et sept appels internes. À droite, on sort les deux fonctions liées aux billets : trois
# appels (en rouge) franchissent désormais la frontière. Qui a raison ? Comme souvent, cela dépend. Trois questions aident
# à décider :
#
# 1. **Le morceau que l'on sort va-t-il grandir ?** Deux fonctions ne justifient pas un module. Mais si l'échange, le don
#    et la revente de billets arrivent, elles seront bientôt dix.
# 2. **Le module de départ va-t-il grossir ?** Un module Clients de 200 lignes peut attendre.
# 3. **Combien d'échanges la séparation crée-t-elle ?** Trois appels, tous dans le même sens (Billets vers Clients) : c'est
#    acceptable. S'il en fallait dans les deux sens, ce serait un mauvais signe.
#
# Pour Backbeat au stade « club », on garde un module. Au stade « réseau », quand la revente de billets est annoncée, on
# sépare. **Même code, deux bonnes réponses, à deux moments.**
#
# ## 5. Mesurer le manque de cohésion
#
# Peut-on repérer les classes à couper sans les lire toutes ? Chidamber et Kemerer ont proposé une famille de mesures
# appelée **LCOM** (*Lack of Cohesion in Methods*, manque de cohésion des méthodes). L'idée : *deux méthodes qui
# n'utilisent aucun champ commun n'ont peut-être rien à faire ensemble.*
#
# Commençons par regarder. Pour chaque classe, relions chaque méthode (carré) aux champs qu'elle utilise (rond). Le code
# ci-dessous lit réellement les classes et leur arbre syntaxique. Le constructeur est exclu, puisqu'il touche à tout.

# %%
print(c3.CLASSES["VenueDesk"])
fig, axes = plt.subplots(1, 3, figsize=(13, 3.6))
for ax, name in zip(axes, ("SeatHold", "VenueDesk", "Purchase")):
    c3.class_panel(ax, c3.CLASSES[name], name)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Une couleur par groupe indépendant.
#
# - `SeatHold` forme un bloc : toutes les méthodes parlent du même siège et de la même échéance.
# - `VenueDesk` est composée de trois classes qui ne se connaissent pas. Rien ne casserait si on les séparait.
# - `Purchase` est presque cohésive, mais l'impression du billet (en bleu) vit sa vie à part.
#
# Il existe plusieurs formules pour résumer ce dessin en un nombre. En voici trois.
#
# - **LCOM 1** : on compte les paires de méthodes sans champ commun ($P$) et celles qui en partagent un ($Q$).
#
# $$\mathrm{LCOM}_1 = \max(0,\; P - Q)$$
#
# - **LCOM 96b** : pour chaque champ, la part des méthodes qui *ne l'utilisent pas* ; puis la moyenne sur les $a$ champs.
#   Ici $m$ est le nombre de méthodes et $\mu(A_j)$ le nombre de celles qui utilisent le champ $A_j$. Zéro signifie que
#   chaque méthode utilise tous les champs.
#
# $$\mathrm{LCOM}_{96b} = \frac{1}{a} \sum_{j=1}^{a} \frac{m - \mu(A_j)}{m}$$
#
# - **Nombre de groupes** (souvent nommé LCOM 4) : le nombre de couleurs de la figure. Un seul groupe : cohésive. Trois
#   groupes : trois classes en une.
#
# **Calcul à la main** pour `VenueDesk` : 3 méthodes, donc 3 paires, toutes sans champ commun. $P = 3$, $Q = 0$, donc
# $\mathrm{LCOM}_1 = 3$. Chaque champ est ignoré par 2 méthodes sur 3, donc $\mathrm{LCOM}_{96b} = 0{,}67$. Et 3 groupes.

# %%
names = list(c3.CLASSES)
uses = {n: c3.method_fields(c3.CLASSES[n], n) for n in names}
rows = [(c3.lcom1(u), c3.lcom96b(u), len(c3.groups(u))) for u in uses.values()]
fig, ax = plt.subplots(figsize=(9.5, 4))
for i, (name, row) in enumerate(zip(names, rows)):
    for j, (value, top) in enumerate(zip(row, (3, 1, 3))):
        level = 0.0 if value is None else (value - (j == 2)) / (top - (j == 2))
        ax.add_patch(plt.Rectangle((j, i), 0.96, 0.92, fc=SEQ(0.75 * level), ec="none"))
        text = "-" if value is None else fmt(value, 2 if j == 1 else 0)
        ax.text(j + 0.48, i + 0.46, text, ha="center", va="center", fontsize=12, color=BG if level > 0.6 else INK)
    ax.text(3.6, i + 0.46, t(f"c3_v_{name}"), ha="center", va="center", fontsize=9.5)
ax.set_xlim(0, 4.2)
ax.set_ylim(len(names), 0)
ax.set_xticks([0.48, 1.48, 2.48, 3.6], [t(f"c3_lcom_{k}") for k in ("1", "96b", "4", "verdict")], fontsize=9.5)
ax.set_yticks(np.arange(len(names)) + 0.46, names, family="monospace", fontsize=10)
ax.xaxis.tick_top()
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
ax.set_xlabel(t("c3_lcom_sub"))
title(ax, t("c3_lcom_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# ## 6. Ce que la mesure ne voit pas
#
# **Lecture.** Les trois premières lignes concordent à peu près avec notre avis. Regardons les désaccords, ils sont plus
# instructifs.
#
# - `Purchase` obtient **0** avec LCOM 1, alors que l'impression n'a rien à y faire : trois paires partagent un champ, trois
#   non, et la différence efface le problème. Le nombre de groupes, lui, le trouve (2).
# - `TextTools` n'a aucun champ : LCOM 96b ne peut rien en dire. Les autres formules la signalent, à raison : ses fonctions
#   n'ont aucun lien. Faut-il pour autant la découper ? Un tel fourre-tout coûte peu tant qu'il est petit. Il coûte cher le
#   jour où l'on veut séparer deux services qui l'utilisent tous les deux.
# - `Address` est une **fausse alerte**. Rue, ville et pays vont évidemment ensemble, mais chaque méthode ne lit qu'un champ.
#   La formule voit trois classes là où tout le monde en voit une.
#
# La raison est simple : LCOM mesure une structure, pas une intention. C'est la deuxième loi : *le pourquoi compte plus que
# le comment*. Un nombre élevé est **une invitation à lire**, jamais un verdict.
#
# | Usage de LCOM | |
# |---|---|
# | Pour | se calcule tout seul ; trie 2 000 classes en quelques secondes ; repère les fourre-tout avant une migration |
# | Contre | aveugle au sens ; sensible aux accesseurs ; plusieurs formules, donc des outils qui se contredisent |
# | À utiliser pour | trouver où regarder, suivre une tendance |
# | À ne pas faire | fixer un seuil qui bloque les livraisons : on finirait par contenter la formule |
# | Alternatives | regarder l'historique : les fichiers modifiés *ensemble* disent la vraie cohésion ; ou demander à l'équipe |
#
# L'analyse de l'historique est une piste prometteuse, car elle mesure directement ce que LCOM essaie de deviner : ce qui
# change ensemble.
#
# > **À retenir.** Un module est un regroupement *logique*. Découper trop fin coûte autant que ne pas découper. On garde
# > ensemble ce qui change ensemble, et pour la même raison. LCOM aide à trouver les classes suspectes, mais seule une
# > lecture dit si elles sont coupables.
#
# **Suite :** [cours 2, couplage et connascence](03_lecture_2_coupling_and_connascence.ipynb).
