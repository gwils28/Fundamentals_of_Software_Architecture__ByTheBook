# %% [markdown]
# # Chapitre 18 - Exercices
#
# [English version](../../en/18_microservices/18_exercises.ipynb)
#
# La partie A répond aux questions de discussion que le livre pose pour ce chapitre (reformulées ici). La partie B
# propose des exercices originaux sur Backbeat, qui suivent le plan **énoncé, rappels, solution, vérification, à
# retenir**. Cherchez d'abord seul, puis poursuivez la lecture.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A9 | Questions du livre | contexte délimité, données, communication, quanta |
# | B1 | Juger trois découpages | granularité |
# | B2 | Tenir un objectif de disponibilité | sauts synchrones |
# | B3 | Ordonner les étapes d'une saga | coût des compensations |
# | B4 | Défaire un monolithe distribué | quanta |
# | B5 | Chorégraphie ou orchestration ? | coordination |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch18_microservices as c18
from archkit.backbeat import MODULES
from archkit.plotting import set_style, title, COLORS, GREEN, AMBER, INK, INK2, GRAY, BG
from archkit.sim import downtime_minutes
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Qu'est-ce qu'un contexte délimité, et pourquoi est-il si important ici ?**
#
# C'est une frontière à l'intérieur de laquelle les mots, le code et les données forment un tout cohérent, et dont rien
# d'interne ne sort. Il est vital parce qu'il **définit** le microservice : un service est un contexte délimité rendu
# physique. Si la frontière est mauvaise, les services s'appellent sans cesse ou changent toujours ensemble, et tous
# les bénéfices du style disparaissent.
#
# **A2. Pourquoi isoler les données ?**
#
# Parce qu'une base commune recolle ce que l'on a séparé. Changer une table oblige à modifier tous ses lecteurs, une
# panne de la base arrête tout, et elle ne grandit pas aussi vite que les services. L'isolation donne aussi à chaque
# équipe le choix de sa technologie de stockage.
#
# **A3. Que signifie « interopérabilité hétérogène consciente du protocole » ?**
#
# Trois idées. *Interopérabilité* : les services coopèrent par le réseau. *Hétérogène* : chacun peut utiliser sa propre
# pile technique. *Consciente du protocole* : sans bus central pour traduire, chaque service doit savoir comment
# parler aux autres (REST, messages...). Les microservices la rendent possible en ne partageant que des contrats, et en
# standardisant quelques protocoles au lieu d'une plateforme.
#
# **A4. Orchestration ou chorégraphie : quelle différence, et quand choisir l'une ou l'autre ?**
#
# En **orchestration**, un service dédié dirige les étapes. Bon exemple : l'achat, qui a des erreurs à gérer et des
# compensations à lancer. En **chorégraphie**, chaque service réagit aux événements des autres, sans chef. Bon
# exemple : après l'achat, l'e-mail, les statistiques et les points de fidélité, qui ne dépendent pas les uns des
# autres.
#
# **A5. Pourquoi une base par service ? Une base unique ou par domaine est-elle possible ?**
#
# Pour préserver le contexte délimité : seul le propriétaire connaît la structure de ses données. Une base **unique**
# n'est pas une option : des dizaines de services liés au même schéma ne sont plus indépendants. Une base par **grand
# domaine** souffre des mêmes maux, à plus petite échelle. Exception raisonnable : quelques services (cinq ou six au
# plus) d'un même contexte élargi, comme les modes de paiement.
#
# **A6. Citez deux des plus grands risques.**
#
# Des services **trop fins** (les « grains de sable ») et **trop de communication** entre eux. Ils vont ensemble : le
# premier provoque le second. Deux autres risques comptent aussi : trop partager les données, et trop réutiliser le
# code métier.
#
# **A7. Pourquoi l'agilité, la testabilité et la déployabilité sont-elles si bonnes ?**
#
# Parce que chaque changement a un petit périmètre. Peu de code à comprendre, peu de tests à lancer, un seul morceau à
# livrer, une seule équipe à convaincre. L'automatisation des déploiements, sans laquelle le style est impraticable,
# fait le reste.
#
# **A8. Quelles sont trois raisons d'une réactivité médiocre ?**
#
# La latence du **réseau** à chaque appel, la latence de **sécurité** (chaque service vérifie identité et droits), et la
# latence des **données** (plusieurs bases consultées pour une seule réponse). On les réduit avec des caches, des
# copies locales et moins de sauts synchrones.
#
# **A9. Décrivez un ensemble de microservices qui ne forme qu'un seul quantum.**
#
# Dix services bien rangés, mais une interface unique qui les appelle tous de façon synchrone. Ou dix services
# branchés sur la même base. Ou une chaîne d'appels synchrones qui passe par tous. Dans chaque cas, aucun ne peut
# rendre service sans les autres.

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - Juger trois découpages
#
# **Énoncé.** Trois collègues proposent chacun un découpage des neuf modules.
#
# - **A** : Catalogue et Tarifs ; Placement, Commandes et Paiements ; Billets et Notifications ; Reversements et
#   Rapports.
# - **B** : comme A, mais Placement a son propre service.
# - **C** : « un service par nature de travail » : consultation (Catalogue, Rapports), saisie (Commandes, Billets),
#   contrôle (Placement, Paiements), calcul (Tarifs, Reversements), envoi (Notifications).
#
# Notez-les avec les deux mesures du cours 1. Lequel éliminez-vous ? Comment choisir entre les deux autres ?
#
# **Rappels.** `coordination` compte les appels et les transactions qui traversent une frontière pendant un achat ;
# `entanglement`, les modules à redéployer quand l'un d'eux change.

# %%
big = [["catalogue", "pricing"], ["seating", "orders", "payments"], ["tickets", "notifications"],
       ["settlement", "reporting"]]
nature = [["catalogue", "reporting"], ["orders", "tickets"], ["seating", "payments"], ["pricing", "settlement"],
          ["notifications"]]
for key, split in zip("abc", (big, c18.FIVE_DOMAINS, nature)):
    print(t("c18_sp_row", name=t(f"c18_x_split_{key}"), x=fmt(c18.coordination(split), 0),
            y=fmt(c18.entanglement(split), 1)))

# %% [markdown]
# **Solution.** **C est à éliminer** : il est moins bon que B sur la coordination (30 contre 17) et à peine différent
# sur l'enchevêtrement. C'est une vieille habitude technique déguisée en services. Son défaut se voit sans calcul :
# aucun achat ne peut se faire sans traverser presque tous les services.
#
# Entre A et B, les nombres hésitent : A coordonne moins (9 contre 17), B est un peu moins enchevêtré (1,8 contre 2,3).
# La différence vient de la transaction entre Placement et Commandes. Ce qui tranche n'est **pas dans le modèle** : à
# l'ouverture, Placement reçoit presque tout le trafic. Dans A, il faut multiplier aussi Commandes et Paiements pour
# suivre. Backbeat choisit B, et paie ce choix avec une saga.
#
# **Vérification.** La coordination de B vaut celle de A, plus 5 (transaction) et 3 (appels entre Commandes et
# Placement) : $9 + 5 + 3 = 17$.
#
# > **À retenir.** Un modèle simple élimine vite les mauvaises idées. Pour départager les bonnes, on cherche ce qu'il
# > ne mesure pas.
#
# ### Exercice B2 - Tenir un objectif de disponibilité
#
# **Énoncé.** L'achat doit être disponible 99,9 % du temps, soit 43 minutes d'arrêt par mois. Chaque service atteint
# justement 99,9 %. Aujourd'hui, un achat appelle sept services de façon synchrone.
#
# a) Quelle est la disponibilité de l'achat ?
# b) Que gagne-t-on en passant billets et e-mails par des événements ? Puis en gardant une copie locale du catalogue
# et des tarifs ? Puis en doublant Placement ?
# c) L'objectif est-il atteint ? Que proposez-vous ?
#
# **Rappels.** En série, on multiplie les disponibilités. Deux exemplaires indépendants : on multiplie les
# *indisponibilités*.

# %%
values = [c18.chain_availability(chain) for chain in c18.PURCHASE_CHAINS]
minutes = [downtime_minutes(a, days=30) for a in values]
fig, ax = plt.subplots(figsize=(9, 4))
ax.bar(range(4), minutes, color=[GRAY, AMBER, AMBER, GREEN], width=0.6)
for i, (a, m) in enumerate(zip(values, minutes)):
    ax.text(i, m + 6, fmt(m, 0), ha="center", fontsize=11, color=INK)
    print(t("c18_x_avail_row", name=t(f"c18_x_avail_{i}").replace("\n", " "), a=fmt(a, 2, pct=True), m=fmt(m, 0)))
ax.axhline(downtime_minutes(0.999, days=30), color=INK2, ls="--", lw=1.3)
ax.set_xticks(range(4), [t(f"c18_x_avail_{i}") for i in range(4)])
ax.set_ylim(0, 340)
title(ax, t("c18_x_avail_title"), t("c18_x_avail_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) $0{,}999^7 \approx 99{,}30\ \%$, soit environ 300 minutes d'arrêt par mois : cinq heures.
#
# b) 216 minutes, puis 129, puis 86. Les deux premières étapes ne coûtent aucun serveur : on a seulement cessé
# d'**attendre** ce dont l'achat n'a pas besoin tout de suite.
#
# c) Non, et c'est la leçon principale. Même la chaîne minimale, Commandes et Paiements, plafonne à deux fois
# 43 minutes. **On ne peut pas être plus disponible que ce que l'on attend.** Il reste trois voies : doubler aussi
# Commandes et Paiements ; accepter une commande « paiement en cours » et encaisser un peu plus tard ; ou expliquer que
# l'objectif de 99,9 % exige des services meilleurs que 99,9 %.
#
# **Vérification.** Deux exemplaires indépendants à 99,9 % donnent $1 - 0{,}001^2 = 99{,}9999\ \%$ : Placement ne pèse
# presque plus rien, et il reste les 86 minutes des deux autres. Attention, des copies qui partagent une même base ou
# une même erreur de code ne sont **pas** indépendantes.
#
# > **À retenir.** Avant d'acheter des serveurs, retirez des maillons.
#
# ### Exercice B3 - Ordonner les étapes d'une saga
#
# **Énoncé.** Un achat a quatre étapes. Dans quel ordre les placer pour que les échecs coûtent le moins possible ?
#
# | Étape | Risque d'échec | Coût pour la défaire |
# |---|---|---|
# | Bloquer le siège | 5 % | 0,10 € |
# | Débiter la carte | 4 % | 1,50 € (frais bancaires) |
# | Émettre le billet | 1 % | 0,40 € |
# | Créditer les points de fidélité | 0,5 % | 0,20 € |
#
# Une contrainte métier : on ne donne jamais un billet avant d'avoir encaissé.
#
# **Rappels.** Si l'étape $k$ échoue, on défait toutes les précédentes. Coût moyen : somme, sur chaque étape, de (la
# probabilité d'arriver là et d'échouer) × (le coût de ce qui est déjà fait).

# %%
orders = c18.possible_orders()
costs = [1000 * c18.expected_undo_cost(o) for o in orders]
fig, ax = plt.subplots(figsize=(10, 5))
ax.barh(range(len(orders)), costs, color=[GREEN if c < 30 else GRAY for c in costs], height=0.65)
for i, c in enumerate(costs):
    ax.text(c + 1.5, i, fmt(c, 0), va="center", fontsize=10, color=INK)
names = [" > ".join(t(f"c18_step_{s}") for s in o) for o in orders]
ax.set_yticks(range(len(orders)), names)
ax.invert_yaxis()
ax.set_xticks([])
ax.grid(False)
ax.spines["bottom"].set_visible(False)
title(ax, t("c18_x_order_title"), t("c18_x_order_sub"))
fig.tight_layout()
plt.show()
rng = np.random.default_rng(6)
paid = []
for _ in range(100_000):
    spent = 0.0
    for name in orders[0]:
        failure, cost = c18.ORDER_STEPS[name]
        if rng.random() < failure:
            paid.append(spent)
            break
        spent += cost
print(t("c18_x_sim", a=fmt(costs[0], 1), b=fmt(sum(paid) / 100, 1)))

# %% [markdown]
# **Solution.** Le meilleur ordre est siège, paiement, billet, points : 27 € pour 1 000 achats. Le pire en coûte 123,
# plus de quatre fois autant, **avec exactement les mêmes services**.
#
# La règle : d'abord ce qui échoue **souvent** et se défait **sans frais** (le siège) ; le plus tard possible, ce qui
# est cher à défaire. Le paiement ne vient qu'en deuxième, car il est cher à rembourser, mais il doit précéder le
# billet.
#
# **Vérification.** Une simulation de 100 000 achats retrouve à peu près le calcul. L'écart restant vient du hasard :
# seuls quelques pour cent des achats échouent.
#
# > **À retenir.** Une action **impossible** à défaire a un coût infini : elle se place en dernier. C'est pour cela que
# > l'e-mail de confirmation part toujours à la fin.
#
# ### Exercice B4 - Défaire un monolithe distribué
#
# **Énoncé.** Backbeat a neuf services et une base commune. Commandes appelle Placement, Tarifs et Paiements ; Rapports
# appelle Commandes ; Reversements appelle Paiements. Tout cela de façon synchrone. Combien de quanta ? Combien après
# chacune de ces réparations, faites l'une après l'autre ?
#
# 1. Donner sa base à chaque service.
# 2. Alimenter Rapports par des événements.
# 3. Déclencher Paiements par un événement plutôt que par un appel.
#
# **Rappels.** Deux services sont dans le même quantum s'ils partagent une base ou s'appellent de façon synchrone,
# directement ou de proche en proche. Les messages ne lient pas.

# %%
fig, ax = plt.subplots(figsize=(12, 4.2))
order = ["orders", "seating", "pricing", "payments", "settlement", "reporting", "catalogue", "tickets", "notifications"]
for row, links in enumerate(c18.REPAIRS):
    groups = sorted(c18.quanta(MODULES, **links), key=lambda g: min(order.index(m) for m in g))
    for k, group in enumerate(groups):
        for name in group:
            x = order.index(name)
            ax.add_patch(plt.Rectangle((x - 0.47, row - 0.36), 0.94, 0.72, fc=COLORS[k % 6], ec=BG))
            ax.text(x, row, t("bb_" + name), ha="center", va="center", color="white", fontsize=9)
    ax.text(8.75, row, len(groups), fontsize=17, fontweight="bold", va="center", color=INK)
ax.set_xlim(-0.6, 9.2)
ax.set_ylim(3.5, -0.5)
ax.set_yticks(range(4), [t(f"c18_x_q{i}") for i in range(4)], fontsize=10)
ax.set_xticks([])
ax.grid(False)
ax.spines[:].set_visible(False)
ax.tick_params(length=0)
title(ax, t("c18_x_q_title"), t("c18_x_q_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** 1, puis 4, puis 5, puis 6 quanta.
#
# - Au départ, la base commune lie tout : **un** quantum. Aucune autre réparation n'aurait d'effet tant qu'elle est là.
# - Sans elle, il reste un gros morceau de six services liés par les appels, et trois services libres.
# - Rapports se détache : il lit désormais sa propre copie, un peu en retard, ce qui convient à un rapport.
# - Paiements part avec Reversements, qui l'appelle encore. Ils forment un quantum « argent ».
#
# Faut-il continuer jusqu'à neuf ? Non. Commandes a besoin d'une réponse **immédiate** de Placement (le siège est-il
# libre ?) et de Tarifs (combien ?). Ce couplage-là vient du métier. S'il gêne trop, la bonne question est de fusionner.
#
# **Vérification.** Faites les réparations 2 et 3 sans la première : on reste à un seul quantum.
#
# > **À retenir.** L'ordre des réparations compte. On commence par la base, même si c'est la plus difficile, car elle
# > annule toutes les autres.
#
# ### Exercice B5 - Chorégraphie ou orchestration ?
#
# **Énoncé.** Choisissez un mode de coordination pour chaque parcours, et dites ce qui vous ferait changer d'avis.
#
# 1. Après un achat : e-mail, statistiques, points de fidélité.
# 2. L'annulation d'un festival : rembourser 20 000 personnes, libérer les sièges, prévenir la salle, corriger les
#    reversements.
# 3. L'affichage de la page d'un concert : titre, prix, places restantes.
# 4. L'ajout d'un nouveau club partenaire : contrat signé, plan de salle, compte bancaire vérifié, ouverture des
#    ventes, sur plusieurs jours.
#
# **Rappels.** Trois questions : les étapes dépendent-elles les unes des autres ? que faire en cas d'erreur ? qui a
# besoin de savoir où l'on en est ?

# %% [markdown]
# **Solution.**
#
# | # | Choix | Pourquoi | Ce qui ferait changer d'avis |
# |---|---|---|---|
# | 1 | Chorégraphie | réactions indépendantes, une erreur n'arrête rien d'autre | si les points devaient figurer dans l'e-mail, il y aurait une dépendance |
# | 2 | Orchestration | beaucoup d'étapes, des erreurs certaines, une question quotidienne : « combien reste-t-il à rembourser ? » | rien de réaliste |
# | 3 | Ni l'un ni l'autre | c'est une lecture : appeler trois services ralentit la page, une copie locale suffit | si les places restantes devaient être exactes à la seconde |
# | 4 | Orchestration, avec un état durable | parcours long, étapes humaines, suivi demandé par les commerciaux | un parcours réduit à une seule étape |
#
# **Vérification.** Pour chaque parcours, imaginez l'appel du service client : « où en est mon dossier ? ». Si
# quelqu'un pose souvent cette question, il faut un endroit qui connaît la réponse, donc un chef d'orchestre.
#
# > **À retenir.** Un même système mélange les deux modes. On choisit parcours par parcours, jamais une fois pour
# > toutes.
#
# **Retour aux cours** [1](18_lecture_1_boundaries_and_data.ipynb),
# [2](18_lecture_2_communication_and_resilience.ipynb) et [3](18_lecture_3_sagas_quanta_and_choice.ipynb).
