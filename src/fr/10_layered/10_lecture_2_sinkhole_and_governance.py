# %% [markdown]
# # Chapitre 10 - Cours 2 : passe-plats, déploiement et gouvernance
#
# [English version](../../en/10_layered/10_lecture_2_sinkhole_and_governance.ipynb)
#
# Le cours 1 a montré ce que les couches protègent. Celui-ci regarde ce qu'elles coûtent : des étages traversés pour
# rien, un déploiement en bloc, des redémarrages lents. Il montre aussi leur grande force cachée : c'est le style le
# plus facile à **vérifier automatiquement**.
#
# Plan :
# 1. Le gouffre : des requêtes qui traversent tout pour rien
# 2. Quatre couches logiques, combien de machines ?
# 3. Données et cloud
# 4. Les risques d'un seul bloc
# 5. Gouverner : une règle d'accès vérifiée par du code
# 6. Équipes
# 7. La fiche du style, et quand le choisir
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 10. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch10_layered as c10
from archkit import styles
from archkit.diagrams import Sequence
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, PLUM, RED, INK2
set_style()

# %% [markdown]
# ## 1. Le gouffre : des requêtes qui traversent tout pour rien
#
# Une page affiche le nom d'un client. Que font les couches ?

# %%
s = Sequence([t("c10_l_presentation"), t("c10_l_business"), t("c10_l_persistence"), t("database")],
             title=t("c10_hole_title"), subtitle=t("c10_hole_sub"), width=11,
             kinds=["blue", "primary", "accent", "teal"])
s.call(0, 1, t("c10_hole_q")).work(1, t("c10_hole_nothing"), kind="ghost").call(1, 2, t("c10_hole_q"))
s.call(2, 3, "SELECT ...").reply(3, 2, t("c10_hole_r")).reply(2, 1, t("c10_hole_r"))
s.work(1, t("c10_hole_nothing"), kind="ghost").reply(1, 0, t("c10_hole_r"))
s.show()

# %% [markdown]
# La couche métier reçoit une demande et la transmet telle quelle. C'est l'antipatron du **gouffre**
# (*architecture sinkhole*) : la requête tombe à travers les étages sans qu'aucun ne calcule, ne vérifie ni ne
# transforme quoi que ce soit. On écrit et on teste du code qui ne fait rien, on crée des objets pour les recopier.
#
# Toute application en couches en contient. La bonne question n'est pas « en avons-nous ? » mais « **quelle part
# de nos requêtes ?** ». Le livre propose un repère : 20 % de requêtes passe-plats, c'est acceptable ; 80 %, c'est le
# signe que ce style ne convient pas au problème.
#
# Mesurons. Un petit programme lit le code de la couche métier et repère les fonctions dont tout le corps est
# « appeler une autre fonction avec les mêmes arguments ». On croise ensuite avec le journal des requêtes.

# %%
c10.draw_audit()
functions, requests = c10.sinkhole_share(c10.BUSINESS_SOURCE, c10.TRAFFIC)
print(t("c10_audit_print", f=fmt(functions, 0, pct=True), r=fmt(requests, 1, pct=True)))

# %% [markdown]
# **Lecture.** En lisant le code, on compte 5 fonctions vides sur 11, soit 45 %. En comptant les requêtes, on monte à
# 65,5 % : les deux pages les plus visitées sont des passe-plats. **Les deux mesures ne disent pas la même chose, et
# c'est celle des requêtes qui compte.**
#
# Backbeat se situe entre les deux repères, plutôt du mauvais côté. Que faire ? Regardons mieux : tous les passe-plats
# sont des **lectures**. L'achat, lui, est plein de règles. Plusieurs réponses sont possibles.
#
# | Réponse | Gain | Prix |
# |---|---|---|
# | Ne rien faire | aucune règle à changer | un peu de code inutile |
# | Ouvrir la couche métier pour quelques lectures stables | trajet plus court | isolation perdue pour ces lectures (cours 1) |
# | Mettre ces pages en cache | la plupart des requêtes ne descendent plus | des données un peu anciennes |
# | Séparer lectures et écritures en deux chemins | chaque chemin a la forme qui lui convient | deux modèles à maintenir |
# | Changer de style | adapté au vrai problème | une réécriture |
#
# À cinq requêtes par seconde, la première réponse est tout à fait défendable. Le gouffre est un **signal**, pas
# une faute.
#
# ## 2. Quatre couches logiques, combien de machines ?
#
# Une couche est une notion **logique** : une façon de ranger le code. Son installation sur des machines est une
# décision **physique**, distincte. Trois variantes sont courantes.

# %%
c10.draw_variants()

# %% [markdown]
# **Lecture.** Les cadres gris sont des unités déployées ; les flèches rouges traversent le réseau.
#
# - **Classique** : une application, une base à côté. C'est le choix de Backbeat, et le plus fréquent.
# - **Présentation séparée** : les pages vivent dans leur propre unité. On peut les livrer sans toucher aux règles,
#   ou les placer dans une zone réseau exposée. En échange, chaque appel au métier traverse le réseau.
# - **Tout en un** : la base est embarquée. Parfait pour une application mobile, un outil livré chez le client, ou
#   le terminal de contrôle à l'entrée d'une salle qui doit fonctionner sans connexion.
#
# Combien coûte une flèche rouge ? Comparons une page qui fait plus ou moins d'appels au métier. Temps de trajet
# choisis pour l'exemple : 0,01 ms dans le même processus, 0,5 ms dans un même centre de données, 20 ms entre un site
# d'entreprise et le cloud.

# %%
calls = np.arange(1, 13)
styles_v = {"embedded": GREEN, "classic": BLUE, "split": PLUM, "cloud_front": AMBER, "cloud_app": RED}
fig, ax = plt.subplots(figsize=(9.6, 4.8))
for name, color in styles_v.items():
    y = [c10.page_ms(name, n) for n in calls]
    ax.plot(calls, y, color=color, marker="o", label=t(f"c10_v_{name}"))
ax.set_yscale("log")
ax.set_yticks([50, 100, 200, 500], [fmt(v, 0) for v in (50, 100, 200, 500)])
ax.minorticks_off()
ax.set_xlabel(t("c10_lat_x"))
ax.set_ylabel(t("c10_lat_y"))
ax.legend(loc="upper left", bbox_to_anchor=(1.0, 0.9))
title(ax, t("c10_lat_title"), t("c10_lat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** L'échelle verticale est logarithmique : chaque graduation multiplie le temps. Les trois variantes
# installées au même endroit restent groupées : pour 10 appels, 40 ms tout en un, 55 ms en classique, 60 ms avec la
# présentation séparée. Traverser une couche dans un même processus ne coûte presque rien.
#
# Les deux variantes à cheval sur le cloud décrochent : 255 ms quand seule la présentation est partie, 640 ms quand
# c'est l'application, parce que les nombreuses requêtes SQL font alors le grand trajet. **Le découpage le plus
# coûteux est celui qui passe au milieu de la conversation la plus bavarde.**
#
# ## 3. Données et cloud
#
# **Données.** Ce style va presque toujours avec une base unique. La couche de persistance sert de traducteur entre
# les objets du code et les tables ; c'est le terrain habituel des outils de correspondance objet-relationnel (ORM).
# L'avantage est réel : une transaction couvre toute la vente, et une requête peut croiser les commandes et les
# concerts. L'inconvénient aussi : toute l'application dépend d'un seul schéma.
#
# **Cloud.** Le découpage se prête à une installation couche par couche : une base gérée par le fournisseur, un service
# d'hébergement pour l'application. Mais on n'en tire qu'une partie du bénéfice, car l'application reste un bloc. Et
# la figure précédente donne la règle de prudence : déplacer les couches bavardes **ensemble**.
#
# ## 4. Les risques d'un seul bloc
#
# Backbeat est une seule unité déployée. Si le calcul d'un rapport épuise la mémoire, ce n'est pas le rapport qui
# tombe : ce sont aussi les ventes. Et il faut attendre le redémarrage complet. Le livre cite des démarrages de deux
# minutes à plus d'un quart d'heure pour les grosses applications.

# %%
minutes = np.linspace(0.5, 15, 60)
fig, ax = plt.subplots(figsize=(8.8, 4.4))
for n, color in ((1, GREEN), (4, BLUE), (12, AMBER)):
    hours = n * 12 * minutes / 60
    ax.plot(minutes, hours, color=color)
    ax.text(15.2, hours[-1], t("c10_down_leg", n=n), color=color, va="center", fontsize=9.5)
ax.axhline(8.76, color=INK2, lw=1, ls="--")
ax.text(0.5, 9.3, fmt(0.999, 1, pct=True), color=INK2, fontsize=9.5)
ax.set_xlim(0, 19)
ax.set_xlabel(t("c10_down_x"))
ax.set_ylabel(t("c10_down_y"))
title(ax, t("c10_down_title"), t("c10_down_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Le calcul est une simple multiplication (arrêts × durée), pour une instance unique. La ligne pointillée
# marque 8,8 heures par an, soit 99,9 % de disponibilité. Avec quatre arrêts par mois, on passe sous cette barre si le
# redémarrage prend plus de 11 minutes ; à 2 minutes, on en est loin. **Raccourcir le redémarrage protège autant que
# réduire le nombre d'incidents.**
#
# Une deuxième instance derrière un répartiteur de charge aide contre une machine qui lâche. Elle aide moins contre un
# défaut du code : les deux instances contiennent le même.
#
# L'autre risque est la **livraison**. Trois lignes modifiées obligent à redéployer tout le bloc. Comme c'est lourd, on
# attend, on groupe. Supposons que 2 % des changements soient nuisibles, indépendamment les uns des autres.

# %%
n = np.arange(1, 81)
fig, ax = plt.subplots(figsize=(8.6, 4.4))
ax.plot(n, c10.release_risk(n), color=GREEN)
for x, key in ((4, "day"), (20, "week"), (80, "month")):
    y = c10.release_risk(x)
    ax.scatter([x], [y], s=60, color=AMBER, zorder=5)
    ax.annotate(t("c10_risk_" + key, p=fmt(y, 0, pct=True)), (x, y), xytext=(8, -14) if x < 80 else (0, 10),
                textcoords="offset points", ha="left" if x < 80 else "right", fontsize=9.5, color=INK2)
ax.set_ylim(0, 1)
ax.set_xlabel(t("c10_risk_x"))
ax.set_ylabel(t("c10_risk_y"))
title(ax, t("c10_risk_title"), t("c10_risk_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Pour une équipe qui produit 4 changements par jour ouvré, livrer chaque jour donne 8 % de risque, chaque
# semaine 33 %, chaque mois 80 %. Le cercle est vicieux : la livraison fait peur, donc on attend, donc elle devient
# plus risquée. À cela s'ajoute le test : pour trois lignes, personne ne relance volontiers des heures de vérification
# complète. Voilà d'où viennent les mauvaises notes de déployabilité et de testabilité.
#
# Nuance : rien n'interdit à un petit monolithe d'être livré chaque jour. C'est la **taille** qui rend l'opération
# lourde, pas la présence de couches.
#
# ## 5. Gouverner : une règle d'accès vérifiée par du code
#
# Le chapitre 6 a introduit les **fonctions de conformité** : des tests qui vérifient l'architecture. Pour les
# couches, la règle s'écrit en une phrase : *on descend, sans sauter une couche fermée*. En Python, dix lignes
# suffisent, à partir des `import` lus dans le code. Appliquons-les à la version avec raccourcis.

# %%
code = c10.club_code(shortcuts=True)
c10.draw_access_matrix(code)
violations = c10.check_layers(code)
print(t("c10_viol", n=len(violations)))
for a, b in violations:
    print(t("c10_viol_row", a=a, b=b))

# %% [markdown]
# **Lecture.** Une ligne appelle, une colonne est appelée. Le vert dessine un escalier : chaque couche peut appeler
# elle-même et la suivante. La case rouge contient les six raccourcis, et la liste nomme les fichiers. Placé dans la
# chaîne d'intégration, ce test refuse un raccourci **le jour où il est écrit**, quand le corriger coûte dix minutes.
#
# Dans d'autres langages, des bibliothèques offrent la même chose : ArchUnit pour Java, NetArchTest et ArchUnitNET pour
# .NET. Les premières ont été pensées avec les couches en tête, si bien que la gouvernance de ce style est la mieux
# outillée de toutes.
#
# Limite : le contrôle voit les dépendances, pas les intentions. Une règle de prix écrite dans une page n'importe
# rien d'interdit. L'exercice B3 ajoute un second contrôle pour un cas voisin.
#
# ## 6. Équipes
#
# Selon les quatre types d'équipes de *Team Topologies* (chapitre 9) :
#
# | Type d'équipe | Avec des couches |
# |---|---|
# | Alignée sur un flux | convient tant que l'application est petite : une équipe suit la demande de haut en bas |
# | Facilitatrice | peut essayer un nouvel outil d'affichage dans une couche, sans gêner les autres |
# | Sous-système compliqué | dispose d'un point d'accès net, par exemple la persistance pour des analyses |
# | Plateforme | beaucoup d'outils existants, mais un bloc de plus en plus lourd à faire tourner |
#
# Le livre conclut que ce style s'accommode de toutes les organisations. Une réserve pourtant, qui vient de la
# figure « une ligne, une colonne » : si l'on crée une équipe **par couche**, chaque demande métier traverse toutes
# les équipes. À quatre personnes, la question ne se pose pas. À dix-huit, elle devient pénible.
#
# ## 7. La fiche du style, et quand le choisir

# %%
styles.scorecard("layered", compare="modular_monolith")

# %% [markdown]
# **Comment lire ces notes.** Les points pleins sont le style en couches, les cercles bleus le monolithe modulaire du
# chapitre 11.
#
# - **Simplicité 5/5, coût minimal** : tout le monde connaît, rien à distribuer. Ces notes baissent quand
#   l'application grossit.
# - **Modularité, maintenabilité, déployabilité, évolutivité 1/5** : le métier est étalé, tout part en un bloc.
# - **Testabilité 2/5** : un peu mieux, car on peut remplacer une couche entière par un double de test.
# - **Réactivité 3/5** : correcte avec du soin (cache, traitements parallèles), freinée par les étages à traverser.
# - **Scalabilité, élasticité, tolérance aux pannes 1/5** : un seul **quantum** (une seule unité qui se déploie et
#   tombe d'un coup), que l'on ne peut agrandir qu'en entier.
#
# | Choisir les couches si | Chercher ailleurs si |
# |---|---|
# | application petite ou simple, budget et délai serrés | application grande, plusieurs équipes |
# | l'équipe débute et connaît ce modèle | demandes surtout métier, très fréquentes |
# | les changements prévus sont techniques | forts écarts de charge entre fonctions |
# | on ne sait pas encore quel style viser, mais il faut commencer | une partie doit rester debout quand l'autre tombe |
#
# **Exemples.** Les systèmes d'exploitation (matériel, noyau, appels système, applications) et les protocoles réseau
# (physique, liaison, réseau, transport, application) sont des couches. On y change une technique, comme le Wi-Fi
# à la place du câble, sans réécrire le navigateur : exactement le cas où ce style excelle.
#
# **Alternatives et perspectives.**
#
# - Le **monolithe modulaire** (chapitre 11) garde un seul bloc mais le range par domaine. C'est souvent l'étape
#   suivante, et on peut y conserver des couches *à l'intérieur* de chaque module.
# - L'**architecture hexagonale**, ou « ports et adaptateurs », d'Alistair Cockburn, place le métier au centre. La base
#   devient un branchement comme un autre, et le métier ne dépend plus de la persistance.
# - Pour garder une porte de sortie, le livre conseille de limiter la réutilisation entre fichiers et les longues chaînes
#   d'héritage : ce sont elles qui rendent le futur découpage pénible.
#
# > **À retenir.** Mesurez le gouffre en part de **requêtes**, pas de fonctions. Une couche ne coûte presque rien, un
# > trajet réseau coûte cher : on ne coupe pas au milieu d'une conversation bavarde. Un seul bloc tombe et se livre
# > en entier. La règle des couches se vérifie en dix lignes de code, et c'est un excellent premier test
# > d'architecture. Pour démarrer petit et vite, ce style reste un très bon choix.
#
# **Suite :** [exercices](10_exercises.ipynb), puis [chapitre 11, le monolithe modulaire](../11_modular_monolith/README.md).
