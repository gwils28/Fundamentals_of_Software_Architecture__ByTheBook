# %% [markdown]
# # Chapitre 10 - Exercices
#
# [English version](../../en/10_layered/10_exercises.ipynb)
#
# La partie A répond aux questions de discussion du livre pour ce chapitre (reformulées). La partie B propose des
# exercices originaux sur Backbeat : **énoncé, rappels, solution, vérification, à retenir**. Cherchez d'abord seul.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A6 | Questions du livre | couches, isolation, gouffre, caractéristiques |
# | B1 | Écrire la table des accès à cinq couches | couche ouverte |
# | B2 | Auditer séparément lectures et achats | gouffre |
# | B3 | Traquer le SQL égaré | fonction de conformité |
# | B4 | Quand un raccourci devient-il rentable ? | isolation |
# | B5 | Choisir une installation, puis un rythme de livraison | variantes physiques, déployabilité |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch10_layered as c10
from archkit.plotting import set_style, title, GREEN, AMBER, INK2
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Qu'est-ce qui distingue une couche ouverte d'une couche fermée ?**
#
# Une couche **fermée** ne peut pas être sautée : toute requête qui descend doit passer par elle. Une couche **ouverte**
# peut être contournée pour atteindre la couche d'en dessous. Attention au vocabulaire : « ouverte » ne veut pas dire
# « accessible à tous », mais « facultative sur le trajet ».
#
# **A2. Que sont les couches d'isolation, et à quoi servent-elles ?**
#
# C'est le principe selon lequel un changement dans une couche n'atteint pas les autres tant que le contrat ne bouge pas.
# Trois bénéfices : un changement reste local ; on peut **remplacer** une couche entière (un nouvel outil d'affichage) ; on
# peut tester une couche en remplaçant sa voisine par un double. La condition : fermer les couches du trajet principal.
#
# **A3. Qu'est-ce que l'antipatron du gouffre ?**
#
# Des requêtes qui traversent les couches sans qu'aucune n'ajoute de travail : pas de calcul, pas de contrôle, pas de
# transformation. Il en existe toujours. On s'inquiète selon leur **part** dans le trafic : autour de 20 %, rien
# d'alarmant ; autour de 80 %, le style est probablement mal choisi.
#
# **A4. Quelles caractéristiques poussent à choisir ce style ?**
#
# Surtout le **coût** et la **simplicité**, et derrière elles la **faisabilité** : livrer le périmètre prévu, avec
# l'équipe et le temps dont on dispose. Une réactivité correcte complète le tableau. Si la première exigence est
# l'élasticité ou la tolérance aux pannes, ce n'est pas le bon style.
#
# **A5. Pourquoi la testabilité est-elle faible ?**
#
# Parce que l'unité à vérifier est l'application entière. Un changement de trois lignes demande en principe toute la série
# de tests, qui est longue ; on est donc tenté de la réduire. La note n'est pas la plus basse (2 et non 1) car on peut
# simuler une couche entière pour tester celle du dessus.
#
# **A6. Pourquoi l'agilité est-elle faible ?**
#
# L'agilité, ici, est la capacité à répondre vite à un changement. Elle combine maintenabilité, testabilité et
# déployabilité, toutes basses. Deux causes : un **domaine étalé** sur toutes les couches, donc plusieurs endroits et
# parfois plusieurs personnes pour une seule idée ; un **déploiement en bloc**, donc lourd et rare.

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - La table des accès
#
# **Énoncé.** L'application a maintenant cinq couches : Présentation, Métier, Services, Persistance, Données. Seule
# Services est ouverte. Remplissez de tête un tableau 5 × 5 : qui peut appeler qui ? Combien de permissions l'ouverture de
# Services ajoute-t-elle par rapport à cinq couches fermées ?
#
# **Rappels.** On descend, jamais on ne remonte. On peut appeler sa propre couche. On peut sauter une couche seulement si
# elle est ouverte.

# %%
layers = ("presentation", "business", "services", "persistence", "database")
c10.draw_access_matrix(layers=layers, open_layers=("services",), main=t("c10_x_matrix_title"),
                       sub=t("c10_x_matrix_sub"))

# %% [markdown]
# **Solution.** Avec cinq couches fermées, il y a 9 permissions : 5 dans la même couche et 4 vers la suivante. Ouvrir
# Services en ajoute **une seule** : Métier vers Persistance.
#
# **Vérification.** La présentation n'atteint toujours pas Services : pour cela, il faudrait sauter Métier, qui est fermée.
# C'est exactement l'effet recherché.
#
# > **À retenir.** Ouvrir une couche ne crée pas un libre-service. Cela donne une permission précise, à la couche juste
# > au-dessus. Ouvrir **deux** couches voisines en crée davantage : essayez avec `("business", "services")`.
#
# ### Exercice B2 - Auditer séparément lectures et achats
#
# **Énoncé.** Le cours trouve 65,5 % de requêtes passe-plats. Un collègue conclut : « il faut abandonner les couches ».
# Refaites la mesure en séparant les lectures (consulter) et le parcours d'achat (prix, siège, commande, annulation).
# La conclusion tient-elle ?
#
# **Rappels.** `c10.sinkhole_share` renvoie la part de fonctions vides et la part de requêtes passe-plats.

# %%
buying = {"quote_price", "hold_seat", "place_order", "cancel_order"}
holes = c10.sinkholes(c10.BUSINESS_SOURCE)
groups = {"all": set(c10.TRAFFIC), "read": set(c10.TRAFFIC) - buying, "write": buying}
for key, names in groups.items():
    total = sum(c10.TRAFFIC[n] for n in names)
    hollow = sum(c10.TRAFFIC[n] for n in names & holes)
    print(t("c10_x_audit", name=t(f"c10_x_{key}"), f=fmt(len(names & holes) / len(names), 0, pct=True),
            r=fmt(hollow / total, 1, pct=True)))

# %% [markdown]
# **Solution.** Le parcours d'achat ne contient **aucun** passe-plat : pour lui, la couche métier est indispensable. Les
# lectures en contiennent 79,2 %, tout près du repère d'alerte de 80 %. Il n'y a donc pas un problème, mais deux
# populations de requêtes. La conclusion raisonnable : garder les couches pour l'achat, et traiter les lectures à part
# (cache, ou chemin de lecture plus court et assumé).
#
# **Vérification.** 655 passe-plats sur 827 lectures : $655 / 827 \approx 79{,}2$ %. Et $827 + 173 = 1000$.
#
# > **À retenir.** Une moyenne peut mélanger deux situations opposées. Avant de juger un style, découpez la mesure selon les
# > grands parcours des utilisateurs.
#
# ### Exercice B3 - Traquer le SQL égaré
#
# **Énoncé.** Un développeur écrit une requête SQL directement dans la page du tableau de bord. Le contrôle des imports ne
# voit rien. Pourquoi ? Écrivez un contrôle qui trouve ce fichier.
#
# **Rappels.** Le module `ast` de Python transforme un code source en arbre. Une chaîne de caractères y est un nœud
# `ast.Constant`.

# %%
code = c10.club_code()
print(t("c10_viol", n=len(c10.check_layers(code))))
code["presentation.dashboard"] += 'QUERY = "SELECT SUM(total) FROM orders"\n'
code["persistence.orders"] += 'QUERY = "SELECT total FROM orders WHERE id = ?"\n'
print(t("c10_viol", n=len(c10.check_layers(code))))
print(t("c10_x_sql", names=", ".join(c10.sql_outside(code)) or t("c10_x_none")))

# %% [markdown]
# **Solution.** Le premier contrôle suit les `import`. Or la page n'importe rien d'interdit : elle contient du SQL dans une
# simple chaîne. `sql_outside` parcourt donc toutes les chaînes et signale celles qui commencent par SELECT, INSERT,
# UPDATE ou DELETE hors de la persistance.
#
# **Vérification.** Le contrôle des imports annonce 0 violation avant et après. Le second trouve la page, et ne signale
# pas `persistence.orders`, qui a le droit de contenir du SQL.
#
# Ce contrôle est imparfait : un texte d'interface comme « Update your profile » le tromperait, et une requête
# construite par morceaux lui échapperait. On accepte quelques fausses alertes, avec une liste d'exceptions écrite.
#
# > **À retenir.** Chaque fonction de conformité a un angle mort. On en combine plusieurs, simples, plutôt que d'en chercher
# > une parfaite.
#
# ### Exercice B4 - Quand un raccourci devient-il rentable ?
#
# **Énoncé.** Reprenez le modèle du cours 1. Backbeat ajoute 60 fois par an une donnée sur une page. En comptant les
# fichiers modifiés dans l'année, jusqu'à combien de changements de contrat des stockages les lectures directes
# restent-elles préférables ?
#
# **Rappels.** Coût annuel = 60 × (fichiers par ajout) + n × (fichiers par changement de contrat).

# %%
store, field = c10.isolation_curve([0.0, 1.0], np.random.default_rng(3))
n = np.arange(0, 31)
closed, opened = 60 * field[0] + n * store[0], 60 * field[1] + n * store[1]
even = 60 * (field[0] - field[1]) / (store[1] - store[0])
fig, ax = plt.subplots(figsize=(8.4, 4.4))
ax.plot(n, closed, color=GREEN)
ax.plot(n, opened, color=AMBER)
ax.axvline(even, color=INK2, lw=1, ls="--")
ax.text(29, closed[-1] - 45, t("c10_x_even_closed"), color=GREEN, ha="right", fontsize=10)
ax.text(21, opened[-1] - 40, t("c10_x_even_open"), color=AMBER, ha="right", fontsize=10)
ax.set_ylim(150, 500)
ax.set_xlabel(t("c10_x_even_x"))
ax.set_ylabel(t("c10_x_even_y"))
title(ax, t("c10_x_even_title"), t("c10_x_even_sub"))
fig.tight_layout()
plt.show()
print(t("c10_x_even", n=fmt(even, 1)))

# %% [markdown]
# **Solution.** Chaque ajout coûte 4 fichiers avec des couches fermées et 3 en direct : 60 fichiers d'écart par an. Chaque
# changement de contrat coûte environ 6,1 fichiers de plus avec les lectures directes. L'équilibre est à
# $60 / 6{,}1 \approx 9{,}8$ changements par an.
#
# **Vérification.** Les droites se croisent bien juste avant 10. À gauche, le raccourci gagne ; à droite, l'isolation.
#
# Prudence avant de conclure « nous sommes à 5 par an, ouvrons tout » : le modèle compte un fichier oublié comme un
# fichier modifié, alors qu'un oubli devient un bug chez le client. Et le jour où l'on change de base de données,
# **tous** les contrats bougent en même temps.
#
# > **À retenir.** « Toujours fermer » et « ouvrir pour aller vite » sont deux slogans. La question utile est : *à quelle
# > fréquence ce contrat change-t-il ?* Une table des pays n'appelle pas la même réponse que la table des sièges.
#
# ### Exercice B5 - Une installation, puis un rythme
#
# **Énoncé.**
#
# a) Choisissez une variante physique (classique, présentation séparée, tout en un) pour : un terminal de contrôle des
# billets dans une cave sans réseau ; le site de vente ; un guichet dont l'écran est refait tous les mois alors que les
# règles changent peu.
#
# b) L'équipe produit 240 changements par an, dont 2 % sont nuisibles. Comparez des livraisons de 4, 20 et 80
# changements : risque de chacune, et nombre de livraisons à problème dans l'année.

# %%
for size in (4, 20, 80):
    risk = c10.release_risk(size)
    print(t("c10_x_release", n=size, p=fmt(risk, 0, pct=True), k=fmt(240 / size * risk, 1)))

# %% [markdown]
# **Solution.**
#
# a) Terminal : **tout en un**, puisqu'il doit fonctionner seul (il faudra prévoir la synchronisation ensuite). Site de
# vente : **classique**, le plus simple. Guichet : **présentation séparée**, pour livrer l'écran sans redéployer les règles,
# en surveillant le nombre d'appels par page.
#
# b) Le résultat surprend : les grosses livraisons à problème sont **moins nombreuses** (2,4 par an contre 4,7). Faut-il
# donc livrer rarement ? Non, car le nombre de changements nuisibles est le même dans tous les cas : $240 \times 2\ \%
# \approx 5$ par an. Ce qui change, c'est ce que l'on fait ensuite. Avec 4 changements, on trouve le coupable en
# minutes et on annule peu de choses. Avec 80, on le cherche longtemps, et revenir en arrière supprime 79 changements
# sains.
#
# **Vérification.** $60 \times 0{,}078 \approx 4{,}7$ ; $12 \times 0{,}33 \approx 4{,}0$ ; $3 \times 0{,}80 \approx 2{,}4$.
#
# > **À retenir.** Livrer petit ne supprime pas les erreurs : cela les rend **faciles à trouver et à annuler**. Une mesure
# > seule (« nombre de livraisons ratées ») pouvait mener à la mauvaise conclusion.
#
# **Retour au** [cours 1](10_lecture_1_layers_and_isolation.ipynb) ou au
# [cours 2](10_lecture_2_sinkhole_and_governance.ipynb).
