# %% [markdown]
# # Chapitre 7 - Exercices
#
# [English version](../../en/07_scope_of_characteristics/07_exercises.ipynb)
#
# La partie A répond aux questions de discussion que le livre pose pour ce chapitre (reformulées ici). La partie
# B propose des exercices qui suivent le plan **énoncé, rappels, solution, vérification, à retenir**. Cherchez d'abord
# seul, puis poursuivez la lecture.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A4 | Questions du livre | quantum, compter les quanta, couplages, synchrone |
# | B1 | Compter les quanta de la filiale | calcul à la main puis par graphe |
# | B2 | Kata Going Green | des besoins aux quanta |
# | B3 | Dimensionner une file | rafale et excès permanent |
# | B4 | Où couper en premier ? | couplage statique |
# | B5 | Nommer les couplages | sémantique, implémentation, statique, dynamique |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch07_scope as c7
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, INK2
from archkit.sim import poisson_arrivals
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Qu'est-ce qu'un quantum d'architecture, et pourquoi compte-t-il ?**
#
# C'est la plus petite partie d'un système qui fonctionne de façon indépendante : elle se déploie seule, sert un but métier clair, ne partage presque rien
# avec l'extérieur, et emporte tout ce dont elle a besoin, base de données comprise. Il compte parce qu'il est le **périmètre** des caractéristiques : on ne
# dit plus « le système est élastique », mais « le quantum de la vente est élastique ». Il aide aussi à choisir un style : un seul quantum oriente vers un
# monolithe, plusieurs vers une architecture distribuée.
#
# **A2. Une seule interface, quatre services déployés séparément, chacun avec sa base : un quantum ou quatre ?**
#
# **Un seul**, si l'interface est une application unique qui a besoin des quatre services pour fonctionner : elle est leur point commun. La panne ou le changement
# d'un service l'atteint, et elle se livre d'un bloc.
#
# Ce serait **quatre** si chaque domaine livrait sa propre partie de l'interface, capable de s'afficher sans les autres. La réponse dépend donc des *liens*, pas du
# nombre de boîtes. Dans une discussion, le plus utile est de dire l'hypothèse que l'on fait.
#
# **A3. Quelle différence entre couplage statique et dynamique ? Un exemple de chacun ?**
#
# Le **statique** est le câblage : ce dont une partie a besoin pour exister. Exemple : Commandes et Reversements lisent la même base. Le **dynamique** apparaît
# pendant l'exécution, quand une partie en appelle une autre. Exemple : Commandes appelle Paiements pour débiter une carte. Le premier transmet surtout les
# changements, le second les pannes et les lenteurs.
#
# **A4. Pourquoi la communication synchrone pèse-t-elle davantage que l'asynchrone sur les caractéristiques d'exploitation ?**
#
# Parce que l'appelant **attend**. Pendant ce temps, il subit la vitesse, la capacité et la disponibilité de l'appelé. Dans le cours 2, une rafale de 30 achats par
# seconde vers un service qui en traite 8 fait échouer presque tous les appels ; avec une file, aucun n'est perdu, car elle sert de tampon. La limite : une file ne
# compense pas un excès permanent.

# %% [markdown]
# ## Partie B - Exercices
#
# ### Exercice B1 - Compter les quanta de la filiale
#
# **Énoncé.** Backbeat rachète une petite entreprise d'affiches et de contrôle d'accès. Son système comprend cinq services :
#
# - **Boutique** et **Stock** partagent une base ;
# - **Boutique** appelle **Courrier** par message ;
# - **Contrôle d'accès** a sa propre base et ne parle à personne pendant les concerts ;
# - **Statistiques** lit la base du Contrôle d'accès, et interroge Stock par un appel synchrone pour chaque rapport.
#
# a) Combien de quanta si l'on ne regarde que le câblage ? b) Et en comptant les appels synchrones ? c) Le directeur veut que le contrôle d'accès « ne dépende
# jamais de la boutique ». Est-ce le cas ?
#
# **Rappels.** On relie ce qui partage un point commun, puis ce qui attend une réponse. On compte les groupes.

# %%
services = ["shop", "stock", "mailing", "access", "stats"]
wiring = [("shop", "stock"), ("stats", "access")]        # shared databases
waits = [("stats", "stock")]                             # synchronous calls
for links in (wiring, wiring + waits):
    groups = c7.groups_of(services, links)
    print(t("c7_x_q_print", n=len(groups), g=" | ".join(" + ".join(c7.part(p) for p in g) for g in groups)))

# %% [markdown]
# **Solution.** a) Trois quanta : {Boutique, Stock}, {Contrôle d'accès, Statistiques}, {Courrier}. Le message vers Courrier ne soude rien.
#
# b) Deux : l'appel de Statistiques vers Stock réunit les deux premiers groupes.
#
# c) **Non**, pas tout à fait. Le contrôle d'accès n'appelle personne, mais il partage sa base avec Statistiques. Si Stock devient lent, Statistiques garde des
# connexions ouvertes sur la base du contrôle d'accès... un soir de concert. Le chemin est indirect, donc invisible sur un schéma où l'on ne regarde qu'un service à
# la fois.
#
# *Correction possible* : donner à Statistiques sa propre copie des données, mise à jour par messages. On obtient alors quatre quanta, au prix de chiffres en retard de
# quelques minutes, ce qui est sans gravité pour des statistiques.
#
# **Vérification.** Retirez les deux liens de Statistiques dans le code et relancez : quatre groupes.
#
# > **À retenir.** Un quantum se propage de proche en proche. La question n'est pas « qui m'appelle ? » mais « qui puis-je atteindre en suivant tous les liens ? ».
#
# ### Exercice B2 - Le kata Going Green
#
# **Énoncé** (kata du livre, résumé avec nos mots). Going Green rachète de vieux téléphones pour les revendre ou les recycler. Le public décrit son appareil sur une
# borne ou sur le site et reçoit une offre. S'il accepte, il dépose l'appareil ou l'envoie dans une boîte fournie. L'entreprise l'évalue, paie la personne, puis revend
# ou recycle. Elle tient sa comptabilité et produit des rapports.
#
# Un seul jeu de caractéristiques suffit-il ? Si non, tracez les quanta et dites comment ils communiquent.
#
# **Rappels.** Notez les besoins de chaque partie, regroupez, vérifiez que chaque groupe a un but métier.

# %%
fig, ax = plt.subplots(figsize=(9, 5.2))
c7.draw_needs(ax, c7.GREEN_NEEDS, c7.GREEN_CHARS, 3, t("c7_gg_need_title"), t("c7_gg_need_sub"))
fig.tight_layout()
plt.show()
c7.draw_going_green()

# %% [markdown]
# **Solution.** Un seul jeu ne suffit pas. Trois familles se dégagent, et chacune correspond à une réalité de l'entreprise :
#
# | Quantum | Besoins | Raison métier |
# |---|---|---|
# | **Accueil du public** | scalabilité, disponibilité | une borne en panne est un client perdu |
# | **Évaluation** | déployabilité, testabilité (et maintenabilité) | de nouveaux modèles sortent sans cesse ; évaluer vite et juste fait la marge |
# | **Arrière-boutique** | intégrité, sécurité, auditabilité | on verse de l'argent : tout doit être exact et prouvable |
#
# La deuxième ligne est la plus intéressante. Un débutant rangerait l'évaluation dans l'arrière-boutique (« c'est interne »). Mais ses règles changent chaque semaine, alors que la
# comptabilité doit bouger le moins possible.
#
# *Communication.* Des messages entre les trois. La réception d'un colis déclenche une évaluation ; l'évaluation déclenche un paiement ; personne n'attend au bout du fil. Le point
# délicat est l'**offre immédiate** : le client patiente devant la borne. Un appel synchrone vers Évaluation souderait les deux premiers quanta. Notre proposition : Évaluation *publie* ses
# règles de prix, et l'accueil en garde une copie. L'offre peut être calculée avec des règles vieilles de quelques minutes ; c'est un compromis à valider avec le métier.
#
# **Vérification.** Les groupes trouvés par le calcul dépendent de nos notes. Changez une ligne de `GREEN_NEEDS` : si les groupes bougent pour un point d'écart, la frontière est fragile
# et mérite une discussion.
#
# > **À retenir.** Les caractéristiques servent de guide de découpage. Et entre deux quanta, la question décisive est : « quelqu'un attend-il la réponse ? »
#
# ### Exercice B3 - Dimensionner une file
#
# **Énoncé.** Paiements traite 8 achats par seconde. Il en arrive 3 par seconde, et 30 pendant une minute à l'ouverture. a) Quelle taille maximale la file atteint-elle ? En combien de
# temps se vide-t-elle ? b) Un partenariat amène 10 achats par seconde en permanence. La file aide-t-elle ?
#
# **Rappels.** La file grandit de (arrivées − traitements) par seconde, et se vide de la même façon.

# %%
times = np.arange(0, 601)
burst = c7.opening_burst(np.random.default_rng(3), duration=600)
steady = poisson_arrivals(10, 600, np.random.default_rng(4))
fig, ax = plt.subplots(figsize=(9.5, 4.3))
for arrivals, color, key in ((burst, GREEN, "burst"), (steady, RED, "more")):
    size = c7.backlog(arrivals, c7.queue_payments(arrivals), times)
    ax.plot(times, size, color=color, label=t(f"c7_x_file_{key}"))
    print(t(f"c7_x_file_{key}"), "|", fmt(size.max(), 0), "|", fmt(size[-1], 0))
ax.legend()
ax.set_xlabel(t("c7_time_s"))
ax.set_ylabel(t("c7_bur_y1"))
title(ax, t("c7_x_file_title"), t("c7_x_file_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** a) Elle grandit de $30 - 8 = 22$ par seconde pendant 60 s, soit environ **1 320** messages. Elle se vide ensuite de $8 - 3 = 5$ par seconde : $1\,320 / 5 = 264$ s, un peu plus
# de quatre minutes. La personne la moins chanceuse attend environ $1\,320 / 8 = 165$ s.
#
# b) Non. Il manque 2 traitements par seconde : la file gagne 120 messages par minute, 7 200 par heure. Elle ne fait que **retarder** l'échec et le rendre plus coûteux. Il faut ajouter de
# la capacité à Paiements, ou refuser une partie des demandes.
#
# **Vérification.** La simulation trouve environ 1 270 messages au plus haut, un peu moins que le calcul : les arrivées sont tirées au hasard.
#
# En pratique, on surveille l'**âge du plus vieux message**, plus parlant que la taille, et on donne à la file une limite : une file sans plafond est une mémoire qui déborde plus tard.
#
# > **À retenir.** Une file sépare des *rythmes*, pas des *moyennes*. Avant de l'ajouter, vérifiez que le consommateur est plus rapide que le producteur, en moyenne.
#
# ### Exercice B4 - Où couper en premier ?
#
# **Énoncé.** Dans le cours 1, cinq éléments partagés soudaient huit services en un seul quantum. Le budget permet d'en supprimer **un**. Lequel donne le plus d'indépendance ? Et avec un budget
# de trois ?
#
# **Rappels.** `c7.count_after_removal({...})` compte les quanta quand certains partages disparaissent. Il n'y a que 32 combinaisons : essayez-les toutes.

# %%
single = {name: c7.count_after_removal((name,)) for name in c7.SHARED}
single = dict(sorted(single.items(), key=lambda kv: -kv[1]))
fig, ax = plt.subplots(figsize=(8.8, 3.6))
ax.barh([t(f"c7_x_{n}") for n in single], single.values(), height=0.6, color=[AMBER] + [BLUE] * (len(single) - 1))
ax.axvline(c7.count_after_removal(), color=INK2, ls="--", lw=1.2)
for i, v in enumerate(single.values()):
    ax.text(v + 0.05, i, v, va="center", fontweight="bold")
ax.invert_yaxis()
ax.set_xticks(range(4))
ax.grid(axis="y", visible=False)
ax.set_xlabel(t("c7_mer_y"))
title(ax, t("c7_x_cut_title"), t("c7_x_cut_sub"))
fig.tight_layout()
plt.show()
for k, (n, choices) in c7.cheapest_cuts().items():
    print(t("c7_x_cut_print", k=k, n=n, c=len(choices)), "|", ", ".join(t(f"c7_x_{x}") for x in choices[0]))

# %% [markdown]
# **Solution.** La **base principale** : on passe de 1 à 3 quanta. Couper le site commun, le fichier des taux ou la base du catalogue ne change **rien**, car les services restent reliés par un autre
# chemin. Avec trois suppressions, une seule combinaison atteint 6 quanta : site commun, base principale, bibliothèque « client ».
#
# Cela explique une déception fréquente : une équipe passe six mois à supprimer un partage et constate que rien n'a changé. Le gain n'est pas proportionnel à l'effort ; il arrive quand le
# **dernier** lien cède.
#
# **Vérification.** Le modèle compte les quanta, pas le coût. Séparer une base principale est la suppression la plus rentable *et* la plus chère. Un chemin raisonnable : commencer par la
# bibliothèque (2 quanta, travail modeste), puis la base.
#
# > **À retenir.** Avant d'investir dans une séparation, calculez ce qu'elle débloque. Et demandez-vous d'abord si vous avez **besoin** de quanta supplémentaires.
#
# ### Exercice B5 - Nommer les couplages
#
# **Énoncé.** Pour chaque phrase, dites si le couplage est sémantique ou d'implémentation, et dans le second cas statique ou dynamique. Peut-on le supprimer ?
#
# 1. « Un remboursement concerne toujours une commande. »
# 2. « Tarifs et Reversements lisent le même fichier de taux. »
# 3. « La page du concert demande au Placement les sièges libres avant de s'afficher. »
# 4. « Quand la loi sur la TVA change, il faut modifier Tarifs et Reversements. »
# 5. « Billets prévient Notifications par un message. »
# 6. « Toutes les équipes utilisent la même version de la bibliothèque client. »

# %% [markdown]
# **Solution.**
#
# | # | Couplage | Que peut-on faire ? |
# |---|---|---|
# | 1 | Sémantique | rien : c'est le métier. Le garder dans un seul quantum si possible |
# | 2 | Implémentation, statique | chacun garde sa copie, mise à jour par message |
# | 3 | Implémentation, dynamique, synchrone | afficher la page d'abord, charger les sièges ensuite, avec un repli |
# | 4 | Sémantique | l'architecture ne l'empêche pas ; elle peut *localiser* la règle dans un module |
# | 5 | Implémentation, dynamique, asynchrone | déjà lâche ; reste le format du message, à faire évoluer avec soin |
# | 6 | Implémentation, statique | versions indépendantes, ou une classe « client » par domaine |
#
# **Vérification.** Les phrases 2 et 4 se ressemblent, et c'est voulu. Supprimer le fichier partagé (2) ne supprime pas la loi (4) : les deux équipes devront toujours changer quelque chose, mais
# plus au même instant ni dans le même fichier.
#
# > **À retenir.** On ne lutte pas contre le couplage sémantique, on s'organise autour. L'effort de l'architecte porte sur le couplage d'implémentation, qu'il a lui-même créé.
#
# **Retour au** [cours 1](07_lecture_1_architecture_quantum.ipynb) **ou au** [cours 2](07_lecture_2_from_quanta_to_style.ipynb).
