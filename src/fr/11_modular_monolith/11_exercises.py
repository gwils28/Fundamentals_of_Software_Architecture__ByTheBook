# %% [markdown]
# # Chapitre 11 - Exercices
#
# [English version](../../en/11_modular_monolith/11_exercises.ipynb)
#
# La partie A répond aux questions de discussion du livre pour ce chapitre (reformulées). La partie B propose des
# exercices originaux : **énoncé, rappels, solution, vérification, à retenir**. Cherchez d'abord seul.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A5 | Questions du livre | différences, communication, risques, forces, limites |
# | B1 | Renommer une application en couches | espaces de noms |
# | B2 | Limiter le nombre de liens d'un module | gouvernance |
# | B3 | Trouver les tables empruntées | données |
# | B4 | Deux modules trop bavards | découpage des domaines |
# | B5 | L'école de jazz | choix de structure et de communication |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import matplotlib.pyplot as plt
from archkit import ch11_modular_monolith as c11
from archkit.plotting import set_style, title, GREEN, BLUE, INK2
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. En quoi le monolithe modulaire diffère-t-il de l'architecture en couches ?**
#
# Les deux sont livrés en un seul bloc. La différence est le **premier critère de rangement** : la technique pour les couches
# (présentation, métier, persistance), le domaine pour les modules (commandes, placement). En conséquence, un changement métier
# reste dans un module, un changement technique dans une couche. Un module peut contenir ses propres petites couches.
#
# **A2. Pair à pair ou médiateur : quelle différence ?**
#
# **De pair à pair**, un module appelle directement un autre : simple, mais les liens se multiplient. Avec un **médiateur**, un
# composant reçoit les demandes et appelle les modules, qui ne se connaissent plus. Tous sont liés au médiateur : le
# couplage est regroupé, non supprimé.
#
# **A3. Quels sont les trois risques courants ?**
#
# Un bloc **trop gros** (changements lents, effets de bord, équipes qui se gênent, démarrage long) ; trop de **code
# partagé**, qui efface les frontières ; trop de **communication** entre modules, signe de domaines mal découpés.
#
# **A4. Trois forces, et quand choisir ce style ?**
#
# Un **coût** faible, une grande **simplicité** et une bonne **modularité** pour un monolithe. On le choisit avec un budget et un
# délai serrés, au début d'un système dont la direction n'est pas encore claire, avec des équipes organisées par domaine,
# et quand la majorité des changements viennent du métier.
#
# **A5. Puisqu'il est modulaire, pourquoi monte-t-il mal en charge et résiste-t-il mal aux pannes ?**
#
# Parce que ses frontières existent dans le **code**, pas à l'**exécution**. Tous les modules partagent le même processus, la même
# mémoire, le même démarrage. On ne peut pas ajouter des copies de Placement seul ; une erreur grave dans Rapports arrête tout,
# et il faut redémarrer l'ensemble. La modularité aide les personnes qui écrivent le code ; la scalabilité demande des unités
# déployées séparément.

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - Renommer une application en couches
#
# **Énoncé.** Proposez un nom « domaine d'abord » pour ces fichiers. Lequel pose problème ?
#
# 1. `backbeat.presentation.seat_map`
# 2. `backbeat.business.price_rules`
# 3. `backbeat.persistence.seat_repository`
# 4. `backbeat.presentation.refund_form`
# 5. `backbeat.business.helpers`
#
# **Rappels.** Dans un monolithe modulaire, le nom commence par le module, puis vient la nature technique.
#
# **Solution.**
#
# | Avant | Après | Remarque |
# |---|---|---|
# | `presentation.seat_map` | `seating.pages.seat_map` | le domaine est évident |
# | `business.price_rules` | `pricing.rules` | |
# | `persistence.seat_repository` | `seating.store` | retrouve le fichier 1 dans le même dossier |
# | `presentation.refund_form` | `orders.pages.refund` *ou* `payments.pages.refund` | **décision à prendre** |
# | `business.helpers` | aucun nom évident | **à démonter** |
#
# Le quatrième est une vraie question de métier : un remboursement concerne-t-il d'abord la commande ou l'argent ? La réponse
# se trouve avec les utilisateurs, pas dans le code. Le cinquième est un fourre-tout : chaque fonction doit rejoindre le module
# qui l'emploie, quitte à en dupliquer deux ou trois petites.
#
# **Vérification.** Le nom de chaque fichier doit répondre à la question « de quel sujet s'agit-il ? » avant « de quelle
# technique ? ».
#
# > **À retenir.** Un fichier difficile à renommer est une information : il signale une frontière que personne n'a encore
# > décidée.
#
# ### Exercice B2 - Limiter le nombre de liens
#
# **Énoncé.** L'équipe adopte la règle : *aucun module n'est lié à plus de cinq autres* (liens entrants et sortants). Le plan
# de Backbeat la respecte-t-il ? Que faire si ce n'est pas le cas ?
#
# **Rappels.** `c11.coupling_points` donne, pour chaque module, les liens entrants et sortants.

# %%
points = c11.coupling_points(c11.module_graph(c11.clean_code()))
incoming, outgoing = ({m: p[k] for m, p in points.items()} for k in (0, 1))
fig, ax = plt.subplots(figsize=(8.6, 4.6))
c11.bars(ax, incoming, color=BLUE, label=t("c11_x_cp_in"))
c11.bars(ax, outgoing, color=GREEN, label=t("c11_x_cp_out"), left=list(incoming.values()))
ax.axvline(5, color=INK2, lw=1.2, ls="--")
ax.set_xlabel(t("c11_x_cp_x"))
ax.legend(loc="lower right")
title(ax, t("c11_x_cp_title"), t("c11_x_cp_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Commandes a 7 liens (2 entrants, 5 sortants) et dépasse la limite. Trois réponses :
#
# - **relever la limite** à 7 : honnête si l'on pense que Commandes est au centre par nature, mais la règle ne protège plus
#   grand-chose ;
# - **accorder une exception écrite** à Commandes, et garder 5 pour les autres ;
# - **introduire un médiateur d'achat** : les cinq liens sortants le quittent, et Commandes n'a plus que ses deux liens
#   entrants et le médiateur.
#
# **Vérification.** Chaque lien est compté deux fois, une fois à chaque bout : la somme des barres doit valoir $2 \times 12 =
# 24$.
#
# > **À retenir.** Le nombre 5 n'a rien de sacré. Une limite sert à provoquer une conversation au bon moment, avec un seuil
# > choisi par l'équipe et révisé en connaissance de cause.
#
# ### Exercice B3 - Trouver les tables empruntées
#
# **Énoncé.** Tous les contrôles d'imports sont au vert. Pourtant, chaque modification de la table `seats` casse la vente.
# Voici les requêtes SQL de chaque module. Qui utilise les tables d'un autre ? Quel est le cas le plus grave ?
#
# **Rappels.** Une table suit `FROM` ou `JOIN` quand on la lit, `INTO` ou `UPDATE` quand on l'écrit. `c11.OWNER` donne le
# propriétaire de chaque table.

# %%
c11.draw_table_access(c11.QUERIES)

# %% [markdown]
# **Solution.** Le cas le plus grave est rouge : **Commandes écrit dans la table de Placement**. Deux modules modifient les
# mêmes lignes, et les règles de Placement (un siège tenu ne peut pas être vendu) sont contournées. À corriger en premier :
# Commandes doit appeler `seating.api`.
#
# Les cases ambre sont des lectures. Billets lit le titre du concert : un appel à Catalogue suffit. Rapports lit partout ;
# c'est la nature d'un module de synthèse, et lui faire appeler plusieurs modules pour chaque chiffre serait lent. On peut lui
# donner des **vues** SQL publiées par chaque module (la vue devient le contrat), ou une copie des données pour l'analyse.
#
# **Vérification.** La figure montre une seule case rouge et quatre cases ambre : Billets et trois pour Rapports.
#
# > **À retenir.** Une base partagée est une porte dérobée : elle relie les modules sans laisser de trace dans les imports.
# > Contrôlez les tables comme vous contrôlez le code.
#
# ### Exercice B4 - Deux modules trop bavards
#
# **Énoncé.** On a mesuré les appels entre modules pendant une journée. Quelle paire produit le plus de trafic ? Si l'on
# fusionnait ses deux modules, quelle part des appels traverserait encore une frontière ? Faut-il fusionner ?
#
# **Rappels.** Trop d'échanges entre deux modules laisse penser que la frontière est mal placée.

# %%
total = sum(c11.CALLS.values())
print(t("c11_x_before", n=total))
ranked = sorted(c11.CALLS, key=c11.CALLS.get, reverse=True)
for pair in ranked[:3]:
    print(t("c11_x_merge", a=t("bb_" + pair[0]), b=t("bb_" + pair[1]),
            p=fmt(c11.crossing_after_merge(c11.CALLS, pair), 0, pct=True)))

# %% [markdown]
# **Solution.** Commandes et Placement échangent 310 000 appels sur 560 000. Les fusionner ramènerait le trafic entre modules à
# 45 % du total. C'est tentant, mais on obtiendrait un gros module aux deux rôles bien distincts, et Placement est
# justement celui que l'on voudra isoler pour les ouvertures de festival.
#
# Avant de fusionner, il faut regarder **ce que contiennent ces appels**. Si Commandes demande l'état de chaque siège un par un,
# la porte est mal dessinée : une seule fonction `hold(seats)` pour tout le panier diviserait le trafic sans toucher à la
# frontière.
#
# **Vérification.** $(560 - 310) / 560 \approx 45$ %.
#
# > **À retenir.** Un échange intense a deux causes possibles : une frontière au mauvais endroit, ou une porte trop
# > étroite. On essaie d'abord de corriger la porte, car c'est le moins cher.
#
# ### Exercice B5 - L'école de jazz
#
# **Énoncé.** Une école de musique veut gérer les inscriptions, les plannings de salles, la facturation et le prêt
# d'instruments. Trois développeurs, 400 élèves, un budget modeste. L'école espère ouvrir d'autres sites dans deux ans.
# Proposez : un style, une structure, un mode de communication, une organisation des données, et le premier contrôle à
# automatiser.
#
# **Rappels.** Toute réponse se justifie par le contexte ; citez ce qui vous ferait changer d'avis.
#
# **Solution proposée.**
#
# | Décision | Choix | Raison | Ce qui ferait changer d'avis |
# |---|---|---|---|
# | Style | monolithe modulaire | petit budget, avenir incertain, demandes surtout métier | un site avec une charge ou des règles à part |
# | Structure | un seul dépôt | trois personnes, livraisons communes | une seconde équipe |
# | Communication | pair à pair | peu de liens : l'inscription crée une facture et réserve un cours | un parcours à cinq étapes ou plus |
# | Données | une base, un schéma par module | une seule sauvegarde, frontières visibles | des analyses lourdes qui ralentissent la gestion |
# | Premier contrôle | « on n'entre que par la porte » | le plus rentable, dix lignes | aucun : à garder toujours |
#
# **Vérification.** Contre-épreuve : quelle caractéristique ce choix sacrifie-t-il ? La tolérance aux pannes. Une panne arrête
# les inscriptions et les plannings ensemble. Pour une école ouverte en journée, c'est acceptable ; il fallait le dire.
#
# > **À retenir.** Une bonne réponse n'est pas un nom de style, c'est une suite de choix reliés à un contexte, avec leur prix
# > et leur date de péremption.
#
# **Retour au** [cours 1](11_lecture_1_modules_by_domain.ipynb) ou au
# [cours 2](11_lecture_2_boundaries_and_evolution.ipynb).
