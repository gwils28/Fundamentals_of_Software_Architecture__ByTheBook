# %% [markdown]
# # Chapitre 10 - Cours 1 : des couches qui isolent
#
# [English version](../../en/10_layered/10_lecture_1_layers_and_isolation.ipynb)
#
# L'architecture **en couches** est sans doute le style le plus répandu. C'est aussi celui que l'on construit sans
# l'avoir choisi : on commence à coder, on range les écrans d'un côté, le SQL de l'autre, et la voilà. Ce cours
# explique ce que les couches apportent réellement, et à quelle condition. Cette condition tient en un mot,
# **l'isolation**, et nous allons la mesurer sur du code.
#
# Plan :
# 1. Backbeat à ses débuts : quatre couches
# 2. Le trajet d'une requête
# 3. Un découpage par technique, avec son avantage et son prix
# 4. Couches fermées, couches ouvertes
# 5. Mesurer l'isolation
# 6. Ajouter une couche
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 10. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch10_layered as c10
from archkit.diagrams import Sequence
from archkit.plotting import set_style, title, GREEN, AMBER
set_style()

# %% [markdown]
# ## 1. Backbeat à ses débuts : quatre couches
#
# Étape « club » : quatre développeurs, douze salles, cinq requêtes par seconde. Le budget est serré et il faut
# vendre des billets avant l'été. L'équipe range le code selon sa **nature technique** :
#
# - la **présentation** affiche les pages et reçoit les clics ;
# - la couche **métier** applique les règles : calculer un prix, tenir un siège pendant dix minutes ;
# - la **persistance** traduit les demandes en SQL ;
# - la **base de données** conserve.

# %%
c10.draw_stack()

# %% [markdown]
# La colonne de droite est la plus importante. Une couche se définit autant par **ce qu'elle ignore** que par ce
# qu'elle fait. La page d'achat ne sait pas que le prix vient d'une table ; la persistance ne sait pas qu'un écran
# existe. Cette ignorance est voulue : ce que l'on ignore ne peut pas nous casser.
#
# Le nombre de couches n'est pas fixé. Une petite application fusionne souvent métier et persistance (trois
# couches). Une grande en ajoute parfois une cinquième. On dit aussi « architecture *n-tiers* » ; en français, on
# réserve plutôt « tiers » aux couches installées sur des machines distinctes, ce que nous verrons au cours 2.
#
# > **Intuition.** Dans un restaurant, la salle prend la commande, la cuisine prépare, la réserve fournit. Le
# > serveur n'entre pas dans la réserve, même pour une bouteille d'eau. Cela paraît lent, jusqu'au jour où l'on
# > réorganise la réserve sans prévenir la salle, et où personne ne s'en aperçoit.
#
# ## 2. Le trajet d'une requête
#
# Un spectateur demande le prix d'une place au balcon. Suivons sa demande.

# %%
s = Sequence([t("customer"), t("c10_l_presentation"), t("c10_l_business"), t("c10_l_persistence"), t("database")],
             title=t("c10_seq_title"), subtitle=t("c10_seq_sub"), width=12,
             kinds=["neutral", "blue", "primary", "accent", "teal"])
s.call(0, 1, t("c10_seq_click")).call(1, 2, t("c10_seq_quote")).call(2, 3, t("c10_seq_base"))
s.call(3, 4, t("c10_seq_sql")).reply(4, 3, t("c10_seq_row")).reply(3, 2, t("c10_seq_30"))
s.work(2, t("c10_seq_rule")).reply(2, 1, t("c10_seq_24")).reply(1, 0, t("c10_seq_page"))
s.show()

# %% [markdown]
# **Lecture.** Trois appels descendent, trois réponses remontent, et une seule étape contient une règle de gestion :
# le balcon coûte 80 % du prix de base. Chaque couche parle uniquement à sa voisine, dans son propre vocabulaire. La
# présentation parle de devis, la persistance de lignes.
#
# Ce trajet a deux conséquences que l'on retrouvera tout au long du chapitre :
#
# - **la clarté** : devant un bug de calcul, on sait dans quelle couche regarder ;
# - **la répétition** : chaque couche ajoute un appel, même quand elle n'a rien à faire.
#
# ## 3. Un découpage par technique, avec son avantage et son prix
#
# Le chapitre 9 distingue deux façons de découper : par **technique** (écrans, règles, SQL) ou par **domaine**
# (concerts, sièges, commandes). Les couches relèvent de la première. Comparons deux changements ordinaires.

# %%
c10.draw_two_changes()

# %% [markdown]
# **Lecture.** Chaque case est un fichier. Les lignes sont les couches, les colonnes les domaines de Backbeat.
#
# - À gauche, on remplace l'outil d'affichage. Tout le travail tient dans une ligne : une personne experte en
#   interfaces peut s'en charger seule. **Le découpage par technique est excellent pour les changements techniques.**
# - À droite, le service client veut connaître le motif des annulations. Il faut un champ à l'écran, une règle, une
#   requête, une colonne. Quatre fichiers, un par couche, pour une seule idée.
#
# Le domaine « commandes » n'existe nulle part en un seul morceau : il est **étalé** sur toute la hauteur. C'est
# pourquoi la conception pilotée par le domaine (DDD, chapitre 7) s'accorde mal avec ce style. C'est aussi pourquoi
# l'agilité (répondre vite à un changement) y est faible : la plupart des demandes d'une entreprise sont des
# colonnes, pas des lignes.
#
# | | Découpage par technique | Découpage par domaine |
# |---|---|---|
# | Changer d'outil d'affichage ou de base | **une couche** | tous les modules |
# | Ajouter une règle ou un champ métier | toutes les couches | **un module** |
# | Équipes naturelles | experts écrans, règles, données | équipes mixtes par sujet |
# | Trouver « tout ce qui concerne les commandes » | chercher dans chaque couche | ouvrir un dossier |
#
# Le chapitre 11 fera le choix inverse, avec le même code.
#
# ## 4. Couches fermées, couches ouvertes
#
# Une couche est **fermée** quand une requête n'a pas le droit de la sauter. Elle est **ouverte** quand on peut la
# contourner pour atteindre la suivante.

# %%
c10.draw_open_closed()

# %% [markdown]
# Pour afficher la liste des concerts, la lecture directe est tentante : aucune règle à appliquer, donc pourquoi
# passer par la couche métier ? Dans les années 2000, ce raccourci portait même un nom de patron, *Fast-Lane
# Reader*. Il est plus court à écrire et un peu plus rapide.
#
# Le prix se paie plus tard. Avec des couches fermées, chaque couche ne connaît que sa voisine. On peut modifier la
# persistance **à condition de prévenir une seule couche**. C'est ce que l'on appelle les **couches d'isolation** :
# un changement dans une couche n'atteint pas les autres tant que le **contrat** entre elles (les fonctions proposées,
# leurs paramètres, leurs résultats) ne bouge pas. Et si le contrat bouge, seule la couche du dessus est concernée.
#
# Avec un raccourci, la présentation connaît aussi la persistance. Elle devient une seconde voisine à prévenir.
#
# ## 5. Mesurer l'isolation
#
# Construisons le code de Backbeat : 7 pages, 6 fichiers métier, 4 fichiers de persistance et une connexion à la base.
# Les dépendances ne sont pas dessinées à la main : elles sont **lues dans les instructions `import`** du code.
#
# Le changement : la persistance des sièges renvoyait « libre » ou « vendu », elle doit maintenant renvoyer aussi
# « tenu jusqu'à telle heure ». Son contrat change. Quels fichiers faut-il modifier ?

# %%
c10.draw_isolation()

# %% [markdown]
# **Lecture.** Sans raccourci, 2 fichiers : la persistance et son unique appelant, Placement, qui traduit la nouvelle
# information et garde son propre contrat. Avec raccourcis, 5 fichiers, dont trois pages. Rien dans ces pages ne
# laissait deviner qu'elles dépendaient du format d'une table.
#
# Est-ce un cas choisi pour la démonstration ? Pour le savoir, tirons au hasard 200 applications (20 pages, 8 fichiers
# métier, 6 stockages) pour chaque proportion de raccourcis, et mesurons **deux** changements : le contrat d'un
# stockage change, ou une page affiche une donnée de plus.

# %%
shares = np.linspace(0, 1, 11)
store_change, new_field = c10.isolation_curve(shares, np.random.default_rng(3))
fig, ax = plt.subplots(figsize=(8.6, 4.6))
ax.plot(shares, store_change, color=AMBER, marker="o")
ax.plot(shares, new_field, color=GREEN, marker="o")
ax.text(0.4, 7.6, t("c10_curve_store"), color=AMBER, ha="center", fontsize=10)
ax.text(0.5, 2.5, t("c10_curve_field"), color=GREEN, ha="center", fontsize=10)
ax.set_ylim(0, 10.5)
ax.set_xlabel(t("c10_curve_x"))
ax.set_ylabel(t("c10_curve_y"))
title(ax, t("c10_curve_title"), t("c10_curve_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** La courbe ambre confirme l'idée du livre : de 3,4 fichiers en moyenne à 9,5 quand toutes les lectures
# sont directes. Mais la courbe verte raconte l'autre moitié : pour montrer une donnée de plus, le raccourci fait
# **gagner** un fichier (3 au lieu de 4), puisqu'une couche est sautée.
#
# L'isolation n'est donc pas gratuite. C'est une **assurance** : une petite prime à chaque ajout, en échange d'une
# facture limitée le jour où un contrat change. Le raccourci fait l'inverse. Le bon choix dépend de la fréquence des
# deux événements ; l'exercice B4 calcule le point d'équilibre.
#
# Ce que ce modèle ignore : un fichier modifié n'a pas toujours le même coût, et un changement *oublié* (la page que
# personne n'a pensé à corriger) coûte bien plus qu'un changement fait.
#
# | | Couches fermées | Couches ouvertes |
# |---|---|---|
# | Effet d'un changement de contrat | contenu dans la couche du dessus | se propage à tous ceux qui sautent |
# | Remplacer une couche entière | possible | difficile |
# | Lecture simple | un détour | directe |
# | Quantité de code | plus de fonctions de passage | moins |
# | À choisir pour | le trajet principal des requêtes | des couches utilitaires, des lectures très stables |
#
# ## 6. Ajouter une couche
#
# Voici un cas où ouvrir une couche est la bonne décision. La couche métier contient des objets partagés (dates, audit,
# journal). L'équipe décide que les pages n'ont pas le droit de les utiliser. Mais les pages ont accès à la couche
# métier, donc à tout ce qu'elle contient : la règle repose sur la bonne volonté.

# %%
c10.draw_services_layer()

# %% [markdown]
# **Lecture.** On déplace les objets partagés dans une nouvelle couche, sous la couche métier. Comme Métier reste
# **fermée**, les pages ne peuvent plus atteindre Services : l'interdiction devient une propriété de la structure. En
# revanche, Services doit être **ouverte**, sinon chaque lecture SQL devrait traverser une boîte à outils de dates
# avant d'arriver à la persistance.
#
# Deux réflexes à garder :
#
# - **écrire quelles couches sont ouvertes, et pourquoi**. Sans cela, chacun invente sa règle et l'application finit
#   par ressembler à la version avec raccourcis ;
# - **ne pas ajouter de couche sans raison**. Chaque couche ajoute un étage au trajet de *toutes* les requêtes.
#
# > **À retenir.** Les couches rangent le code par technique : c'est simple, familier, et idéal pour les changements
# > techniques. Leur vraie valeur est l'isolation, qui n'existe que si les couches du trajet principal sont
# > **fermées**. Un raccourci fait gagner un peu à chaque ajout et coûte cher au premier changement de contrat.
# > Une couche ouverte est utile, à condition que ce soit une décision écrite.
#
# **Suite :** [cours 2, le passe-plat, le déploiement et la gouvernance](10_lecture_2_sinkhole_and_governance.ipynb).
