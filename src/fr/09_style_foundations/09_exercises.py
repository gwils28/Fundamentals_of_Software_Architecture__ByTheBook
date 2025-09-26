# %% [markdown]
# # Chapitre 9 - Exercices
#
# [English version](../../en/09_style_foundations/09_exercises.ipynb)
#
# La partie A répond aux questions de discussion que le livre pose pour ce chapitre (reformulées ici). La partie B
# propose des exercices originaux, qui suivent le plan **énoncé, rappels, solution, vérification, à retenir**. Cherchez
# d'abord seul, puis poursuivez la lecture.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A5 | Questions du livre | illusions, styles et patterns, partitionnement |
# | B1 | Découper une chaîne de sandwicheries | partitionnement |
# | B2 | Tenir un budget de temps et de disponibilité | illusions 1 et 2 |
# | B3 | Mettre un message au régime | couplage par tampon |
# | B4 | Écrire un détecteur de boue | gouvernance |
# | B5 | Trouver le coupable dans vingt traces | observabilité |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch09_foundations as c9
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, suptitle, GREEN, PRIMARY, SEQ, BG, INK
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Quelles sont les huit illusions de l'informatique distribuée ?**
#
# Croire que : (1) le réseau est **fiable** ; (2) la **latence** est nulle ; (3) la **bande passante** est infinie ; (4) le
# réseau est **sûr** ; (5) la **topologie** ne change jamais ; (6) il y a **un seul administrateur** ; (7) le **transport**
# ne coûte rien ; (8) le réseau est **homogène**. Pour les retenir, groupez-les : trois sur la *qualité* (1, 2, 3), deux sur
# la *confiance* (4, 6), trois sur l'*infrastructure* (5, 7, 8). Le livre en ajoute trois : versions, compensations,
# observabilité.
#
# **A2. Citez trois difficultés propres aux architectures distribuées.**
#
# - *Les pannes partielles* : un service tombe, les autres continuent sans savoir si leur demande a abouti. Dans un
#   monolithe, tout marche ou tout s'arrête.
# - *La cohérence des données* : plus de transaction unique qui annule tout ; il faut des compensations, qui peuvent
#   échouer.
# - *L'enquête* : l'histoire d'une demande est dispersée dans plusieurs journaux.
#
# On pourrait ajouter la latence, la sécurité de chaque appel, les versions de contrats et la facture.
#
# **A3. Qu'est-ce que le couplage par tampon ? Comment le réduire ?**
#
# C'est recevoir une structure entière alors que l'on n'en utilise qu'une partie. Il gaspille la bande passante, et rend
# l'appelant sensible à des changements qui ne le concernent pas. Remèdes : un point d'accès dédié, une sélection de
# champs, GraphQL, des contrats définis par les consommateurs, ou des messages internes réduits au nécessaire. Dans tous
# les cas, la règle est la même : **ne transmettre que ce qui sert**.
#
# **A4. Quelle différence entre partitionnement technique et partitionnement par domaine ?**
#
# Le premier range le premier niveau du code par capacité technique (présentation, métier, persistance). Le second le
# range par activité (catalogue, commandes, billets). La simulation du cours donne le critère : avec moins de 40 %
# environ de changements purement techniques, le partitionnement par domaine fait ouvrir moins de tiroirs. Le seuil
# dépend du nombre de couches et de domaines.
#
# **A5. Citez trois traits qui distinguent un style d'un pattern.**
#
# 1. **La portée** : un style organise tout le système, un pattern règle un problème local.
# 2. **Le contenu** : un style fixe un ensemble (composants, déploiement, communication, données) ; un pattern donne une
#    solution à une situation.
# 3. **Les conséquences attendues** : nommer un style annonce des qualités et des défauts connus pour l'ensemble du
#    système ; un pattern n'influence que la partie où il s'applique.
#
# En pratique, on choisit peu de styles et on combine beaucoup de patterns.

# %% [markdown]
# ## Partie B - Exercices originaux
#
# ### Exercice B1 - Découper une chaîne de sandwicheries
#
# **Énoncé.** Le cas d'école *Silicon Sandwiches* du livre décrit une chaîne de sandwicheries qui prend des commandes en
# ligne. Chaque franchise a ses recettes et ses promotions. Deux découpages sont proposés : (a) par domaine, chaque
# domaine contenant sa partie commune et sa partie locale ; (b) par nature, avec un bloc *Commun* et un bloc *Local*. La
# franchise de Bretagne ajoute sa propre galette. Que touche-t-on dans chaque cas ? Lequel choisir ?
#
# **Rappels.** Chercher quel changement sera le plus fréquent, puis compter les partitions touchées.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
domains = ["order", "recipe", "promo", "deliv"]
d = Diagram(7, 4.6, title=t("c9_x_dom"), ax=axes[0])
for j, dom in enumerate(domains):
    x = 0.95 + 1.7 * j
    d.zone(x, 2.3, 1.58, 4.2, t("c9_x_" + dom), kind="primary", ls="-")
    d.box(x, 2.95, t("c9_x_common"), w=1.3, h=0.9, kind="neutral")
    d.box(x, 1.35, t("c9_x_local"), w=1.3, h=0.9, kind="accent" if dom == "recipe" else "neutral")
d.check()
d = Diagram(7, 4.6, title=t("c9_x_tech"), ax=axes[1])
for i, part in enumerate(["common", "local"]):
    y = 3.35 - 2.15 * i
    d.zone(3.5, y, 6.8, 1.95, t("c9_x_" + part), kind="blue", ls="-")
    for j, dom in enumerate(domains):
        d.box(1.0 + 1.67 * j, y - 0.2, t("c9_x_" + dom), w=1.5, h=0.9, kind="accent" if dom == "recipe" and part == "local" else "neutral")
d.check()
suptitle(fig, t("c9_x_sand_title"), t("c9_x_sand_sub"), y=1.05)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Pour la galette, **une seule partition** est touchée dans les deux cas. Ce changement ne départage donc
# pas les deux découpages ! Il faut en essayer d'autres :
#
# | Demande | (a) par domaine | (b) commun / local |
# |---|---|---|
# | Ajouter une recette régionale | 1 (Recettes) | 1 (Local) |
# | Changer le fonctionnement des promotions partout | 1 (Promotions) | 2 (Commun et Local) |
# | Ouvrir un pays : tout ce qui est local change | 4 | 1 (Local) |
# | Vérifier que rien de local n'a fui dans le commun | difficile : 4 endroits | facile : 1 frontière |
#
# Le choix (b) se défend si l'entreprise vit de l'ouverture de franchises. Le choix (a) se défend si le métier évolue
# partout à la fois, et il prépare mieux une séparation en services.
#
# **Vérification.** Avez-vous testé **plusieurs** demandes ? Avec la seule demande de l'énoncé, on conclurait « c'est
# pareil ».
#
# > **À retenir.** Un découpage se juge sur un échantillon de changements probables, jamais sur un seul exemple.
#
# ### Exercice B2 - Tenir un budget
#
# **Énoncé.** Un achat appelle, l'un après l'autre, *Placement* (25 ms), *Tarifs* (8 ms), *Paiements* (180 ms), *Billets*
# (45 ms) et *Notifications* (60 ms), après 20 ms de travail dans *Commandes*. Chaque appel distant ajoute 30 ms de
# réseau. Chaque service est disponible 99,9 % du temps. Objectif : répondre en moins de 300 ms, avec 99,5 % de
# disponibilité au moins.
#
# a) L'objectif est-il atteint ? b) Que gagne-t-on en interrogeant *Placement* et *Tarifs* en même temps ? c) Et en
# remettant à plus tard ce qui peut l'être ?
#
# **Rappels.** En série, les temps s'ajoutent et les disponibilités se multiplient. En parallèle, on attend le plus lent,
# mais on dépend toujours des deux.

# %%
fig, axes = plt.subplots(3, 1, figsize=(10.5, 6.4), sharex=True)
for ax, kind in zip(axes, ("seq", "par", "def")):
    steps = c9.purchase_plan(kind)
    for i, (service, start, network, work) in enumerate(steps[::-1]):
        ax.barh(i, network, 0.62, left=start, color=PRIMARY[200])
        ax.barh(i, work, 0.62, left=start + network, color=GREEN)
    end = max(s + n + w for _, s, n, w in steps)
    ax.axvline(300, color=INK, ls="--", lw=1.2)
    ax.set_yticks(range(len(steps)), [t("bb_" + s[0]) for s in steps[::-1]], fontsize=8)
    ax.set_title(t("c9_x_" + kind), loc="right", fontsize=10)
    ax.grid(axis="y", visible=False)
    print(t("c9_x_budget", case=t("c9_x_" + kind), a=end, b=fmt(0.999 ** len(steps), 2, pct=True)))
axes[-1].set_xlabel("ms")
title(axes[0], t("c9_x_budget_title"), t("c9_x_budget_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) Non : $20 + (25 + 8 + 180 + 45 + 60) + 5 \times 30 = 488$ ms, et $0{,}999^6 \approx 99{,}40\,\%$. Les deux objectifs
# sont manqués.
#
# b) On n'attend plus que le plus lent des deux : 450 ms. La disponibilité ne bouge pas, car les six services restent
# nécessaires.
#
# c) Le client n'a besoin que de son siège, de son prix et de son paiement. Billets et e-mail peuvent suivre. On arrive à
# 285 ms et $0{,}999^4 \approx 99{,}60\,\%$ : objectifs atteints.
#
# **Vérification.** La ligne pointillée marque 300 ms : seul le dernier plan passe à gauche. Attention, ces temps sont des
# **moyennes**. Le cours a montré que le 95e centile peut valoir trois fois plus.
#
# > **À retenir.** Le parallélisme améliore la latence, pas la disponibilité. Pour les deux à la fois, il faut **moins de
# > dépendances** pendant que le client attend.
#
# ### Exercice B3 - Mettre un message au régime
#
# **Énoncé.** L'application de contrôle d'accès demande à *Catalogue* la fiche d'une salle pour afficher son nom et sa
# capacité, 600 fois par seconde. Comparez : la fiche complète, la fiche sans le plan, les deux champs utiles. Puis
# proposez une solution qui supprime l'appel.
#
# **Rappels.** Débit en Mbit/s = octets × 8 × demandes par seconde / 1 000 000.

# %%
profile = c9.venue_profile()
no_map = [k for k in profile if k != "seat_map"]
for fields in (list(profile), no_map, ["name", "capacity"]):
    size = c9.payload_bytes(c9.select(profile, fields))
    label = ", ".join(fields) if len(fields) < 4 else ", ".join(fields[:3]) + f"... ({len(fields)})"
    print(t("c9_x_stamp", fields=label, n=fmt(size, 0), m=fmt(8 * size * 600 / 1e6, 2)))

# %% [markdown]
# **Solution.** Retirer un seul champ, le plan, divise déjà le débit par plus de 200. Garder les deux champs utiles le
# divise encore par 7 environ. **Commencer par le plus gros champ** donne presque tout le gain : inutile de concevoir une
# interface parfaite dès le premier jour.
#
# Pour supprimer l'appel : le nom et la capacité d'une salle changent une fois par an. L'application peut les garder en
# **cache**, ou les recevoir le matin avec la liste des billets. Prix à payer : une donnée qui peut dater de quelques
# heures. Pour un nom de salle, personne ne s'en plaindra. Pour le nombre de places restantes, si.
#
# **Vérification.** Regardez aussi ce que la fiche complète contient : l'IBAN de la salle ! Transmettre trop de données
# n'est pas qu'un gaspillage, c'est aussi une fuite possible.
#
# > **À retenir.** Mesurer d'abord, couper le plus gros ensuite, et se demander enfin si l'appel est nécessaire.
#
# ### Exercice B4 - Écrire un détecteur de boue
#
# **Énoncé.** Reprenez les deux codes du cours (60 classes, 150 dépendances). Écrivez un contrôle qui compte (1) les
# modules pris dans un cycle et (2) les accès à un module qui contournent sa façade. Quel seuil fixer pour bloquer une
# livraison ?
#
# **Rappels.** Deux modules sont dans un même cycle s'ils peuvent s'atteindre mutuellement. La façade d'un module est ici
# sa première classe.

# %%
for name, disciplined in (("c9_mud_left", False), ("c9_mud_right", True)):
    code = c9.code_graph(c9.grow_code(150, np.random.default_rng(3), disciplined))
    in_cycle, bypass = c9.structure_violations(code)
    print(t(name))
    print("  " + t("c9_x_cycles", n=in_cycle, m=bypass))

# %% [markdown]
# **Solution.** Sans règle, les six modules sont pris dans un même cycle, et 112 accès contournent une façade. Avec les
# règles, zéro et zéro, par construction.
#
# Quel seuil ? Sur un code sain : **zéro**, dès le premier jour. Sur un code déjà boueux, exiger zéro bloquerait tout le
# monde, et le contrôle serait désactivé en une semaine. On fixe alors le seuil à la **valeur actuelle**, avec
# interdiction de la dépasser. Chaque amélioration abaisse le seuil : c'est un cliquet.
#
# **Vérification.** Un contrôle doit savoir échouer. Ajoutez au code propre une dépendance du dernier module vers le
# premier : le nombre de modules en cycle doit devenir positif.
#
# > **À retenir.** La boue arrive d'un coup, mais ses causes arrivent une par une. C'est là qu'un contrôle automatique est
# > imbattable : il ne se fatigue pas à la centième.
#
# ### Exercice B5 - Trouver le coupable
#
# **Énoncé.** Vingt achats ont été tracés. L'un d'eux a été anormalement lent. Comparer les durées brutes ne marche pas :
# *Paiements* est toujours l'étape la plus longue. Proposez une mesure qui fait ressortir l'anomalie.
#
# **Rappels.** Une durée n'est surprenante que par rapport à la durée **habituelle** de la même étape.

# %%
events = c9.traces(np.random.default_rng(11), starts=[50 * i for i in range(20)], slow=(13, "seating", 380))
table = c9.blame(events)
fig, ax = plt.subplots(figsize=(12, 3.8))
ax.imshow(table.T, cmap=SEQ, vmin=0, vmax=8, aspect="auto")
for r in range(table.shape[0]):
    for s in range(table.shape[1]):
        ax.text(r, s, fmt(table[r, s], 1), ha="center", va="center", fontsize=8, color=BG if table[r, s] > 5 else INK)
ax.set_yticks(range(len(c9.STEPS)), [t("bb_" + s) for s, _ in c9.STEPS])
ax.set_xticks(range(20), range(1, 21))
ax.set_xlabel(t("c9_obs_req", n="n"))
ax.grid(False)
ax.tick_params(length=0)
title(ax, t("c9_x_blame_title"), t("c9_x_blame_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** On divise chaque durée par la **médiane** de la même étape sur toutes les demandes. La plupart des cases
# valent environ 1. Une seule sort du lot : *Placement*, pour l'achat 14, 16 fois sa durée habituelle.
#
# La médiane est préférable à la moyenne : l'anomalie elle-même ferait monter la moyenne, et se cacherait en partie.
#
# **Vérification.** L'anomalie a été placée volontairement : 380 ms dans *Placement*, pour la quatorzième demande. La
# méthode la retrouve. Elle ne dit pas *pourquoi* : il faut encore lire les journaux de cette demande, grâce à son
# identifiant.
#
# > **À retenir.** Une trace seule montre une demande. Beaucoup de traces montrent ce qui est normal, et donc ce qui ne
# > l'est pas.
#
# **Retour aux cours :** [styles et partitionnement](09_lecture_1_styles_and_partitioning.ipynb), [illusions](09_lecture_2_distributed_fallacies.ipynb).
