# %% [markdown]
# # Chapitre 4 - Exercices
#
# [English version](../../en/04_characteristics_defined/04_exercises.ipynb)
#
# La partie A répond aux questions de discussion du livre pour ce chapitre (reformulées). La partie B propose des exercices
# originaux sur Backbeat : **énoncé, rappels, solution, vérification, à retenir**. Essayez chaque exercice sur papier avant de
# lire la solution.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A6 | Questions du livre | critères, implicite, familles, absence de norme |
# | B1 | Le cahier des charges du festival | trois critères |
# | B2 | Une chaîne de six modules | calcul de disponibilité |
# | B3 | Régler la lenteur des mots de passe | sécurité contre performance |
# | B4 | Six qualités, cinq seuils, un choix | la moins mauvaise sous contraintes |
# | B5 | Une file d'attente juste | inventer et mesurer une caractéristique |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch04_characteristics as c4
from archkit import sim
from archkit.plotting import set_style, title, GREEN, AMBER, BLUE, RED, INK2, PRIMARY
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Quels sont les trois critères d'une caractéristique d'architecture ?**
#
# Elle ne relève **pas du domaine** (elle dit comment réussir, pas quoi faire), elle **influence la structure** du système, et elle
# est **critique ou importante** pour son succès. Les trois sont nécessaires. Le troisième sert de filtre : beaucoup de qualités
# sont souhaitables, peu sont vitales.
#
# **A2. Quelle différence entre une caractéristique implicite et une explicite ? Un exemple de chacune.**
#
# Une caractéristique *explicite* figure dans le besoin : « tenir 600 requêtes par seconde à l'ouverture » (élasticité). Une
# caractéristique *implicite* n'y figure pas, mais son absence ferait échouer le projet : personne n'a écrit à Backbeat que les
# cartes bancaires ne devaient pas fuiter (sécurité). La repérer demande de connaître le métier.
#
# **A3. Un exemple de caractéristique d'exploitation ?** La **reprise** : après une panne de la base, en combien de temps Backbeat
# vend-il à nouveau, et combien de ventes a-t-il perdues ? Elle impose des sauvegardes, une copie prête à prendre le relais et
# des exercices réguliers.
#
# **A4. Un exemple de caractéristique structurelle ?** L'**extensibilité** : ajouter la revente de billets sans toucher à
# l'encaissement. Elle demande des frontières nettes entre modules, donc un travail sur la structure du code (chapitre 3).
#
# **A5. Un exemple de caractéristique transversale ?** La **confidentialité** : même un employé de Backbeat ne doit pas lire les
# données d'un client sans raison. Elle n'appartient à aucun module et concerne pourtant tous ceux qui touchent au client, des
# commandes aux rapports.
#
# **A6. Pourquoi une liste standard, valable pour toute l'industrie, est-elle hors d'atteinte ?**
#
# Pour quatre raisons au moins :
#
# - **les mots se recouvrent** : disponibilité et fiabilité, par exemple, se confondent souvent ;
# - **le sens dépend du contexte** : « performance » ne veut pas dire la même chose pour un jeu et pour une paie ;
# - **le métier évolue** : l'élasticité à la demande n'avait guère de sens avant l'informatique en nuage ;
# - **chaque organisation en invente** pour ses propres besoins, comme l'équité de l'exercice B5.
#
# La réponse pratique n'est pas une liste mondiale, mais un glossaire **d'équipe**, court et mesurable.

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - Le cahier des charges du festival
#
# **Énoncé.** Backbeat signe un festival : 6 équipes, un pic de 6 000 requêtes par seconde, 900 salles. Parmi ces six demandes,
# lesquelles sont des caractéristiques d'architecture ? Nommez-les.
#
# 1. Répondre en 2 secondes à 6 000 acheteurs par seconde.
# 2. Proposer une assurance annulation.
# 3. Garder les données belges en Belgique (clause du contrat).
# 4. Nommer les variables en anglais.
# 5. Laisser six équipes livrer sans s'attendre.
# 6. Lire les billets à l'entrée même sans réseau.
#
# **Rappels.** Hors du domaine ? Change la structure ? Critique pour le succès ? Il faut trois oui.
#
# **Solution.** Nous notons chaque réponse par 1 ou 0, dans l'ordre des critères.

# %%
answers = {"0": (1, 1, 1), "1": (0, 0, 0), "2": (1, 1, 1), "3": (1, 0, 0), "4": (1, 1, 1), "5": (1, 1, 1)}
c4.criteria_figure(answers, prefix="c4_x_cand_", stage="festival")

# %% [markdown]
# **Vérification.** Testez chaque « oui » du milieu avec une question : *peut-on y répondre sans toucher au schéma des
# composants ?*
#
# - Garder les données en Belgique impose un stockage par région : le schéma change.
# - Lire les billets sans réseau impose une copie locale des billets vendus et une synchronisation : il change aussi.
# - Six équipes autonomes demandent des morceaux livrables séparément. Ici, c'est l'*organisation* qui dicte la structure.
# - L'assurance ajoute un module, comme toute fonction nouvelle, mais elle n'impose aucune façon d'organiser l'ensemble.
#
# **Cas discutable.** La lecture hors réseau peut passer pour une fonction du domaine. Nous retenons la qualité qui se cache
# derrière, la *disponibilité à l'entrée de la salle*. Deux architectes peuvent diverger sur le classement. L'essentiel est que la
# demande ne soit pas oubliée.
#
# > **À retenir.** Quatre caractéristiques, c'est déjà beaucoup : six paires à arbitrer. La prochaine question à poser au client est
# > « laquelle céderiez-vous en premier ? »

# %% [markdown]
# ### Exercice B2 - Une chaîne de six modules
#
# **Énoncé.** Un achat traverse six modules : Catalogue, Placement, Tarifs, Commandes, Paiements, Billets. Chacun est disponible
# 99,9 % du temps, et tombe en panne indépendamment des autres.
#
# 1. Quelle est la disponibilité d'un achat ? Combien de minutes d'arrêt par mois de 30 jours ?
# 2. Le contrat exige 99,9 % *pour l'achat*. Quelle disponibilité faut-il à chaque module ?
# 3. Proposez deux autres façons d'y arriver.
#
# **Rappels.** Si tous les modules sont nécessaires, les disponibilités se multiplient : $A = a^n$. Un mois de 30 jours compte
# $30 \times 24 \times 60 = 43\,200$ minutes.
#
# **Solution.**
#
# 1. $A = 0{,}999^6 \approx 0{,}9940$. L'arrêt vaut $0{,}0060 \times 43\,200 \approx 259$ minutes, plus de quatre heures.
# 2. On inverse la formule : $a = 0{,}999^{1/6} \approx 0{,}99983$. Chaque module n'a plus droit qu'à 7 minutes par mois.

# %%
n = np.arange(1, 10)
total = np.array([sim.availability_series([0.999] * k) for k in n])
minutes = np.array([sim.downtime_minutes(a, 30) for a in total])
print(t("c4_x_chain", n=6, a=fmt(total[5], 1, pct=True), m=fmt(minutes[5], 0)))
print(t("c4_x_need", a=fmt(0.999 ** (1 / 6), 3, pct=True)))
fig, ax = plt.subplots(figsize=(9.5, 4.4))
ax.bar(n, minutes, color=[GREEN if k == 6 else PRIMARY[200] for k in n], width=0.7)
for k, m in zip(n, minutes):
    ax.text(k, m + 6, fmt(m, 0), ha="center", fontsize=10)
ax.axhline(43.2, color=RED, ls="--", lw=1.6)
ax.text(9.5, 50, t("c4_x_ch_goal"), color=RED, ha="right", va="bottom", fontsize=10,
        bbox=dict(fc="white", ec="none", alpha=0.85, pad=2))
ax.set_xticks(n)
ax.set_ylim(0, 430)
ax.set_xlabel(t("c4_x_ch_x"))
ax.set_ylabel(t("c4_x_ch_y"))
title(ax, t("c4_x_ch_title"), t("c4_x_ch_sub"))
plt.show()

# %% [markdown]
# **3. Deux autres voies.**
#
# - **Raccourcir la chaîne.** L'envoi du billet peut attendre une minute : on le sort du chemin de l'achat. Catalogue et Tarifs
#   peuvent être lus dans un cache. Il reste trois modules indispensables : 129 minutes. C'est deux fois mieux, pas encore assez.
# - **Doubler les modules.** Avec deux copies, il faut que les deux tombent ensemble.

# %%
doubled = sim.availability_parallel([0.999, 0.999])
print(t("c4_x_double", m=fmt(sim.downtime_minutes(sim.availability_series([doubled] * 6), 30), 2)))

# %% [markdown]
# **Vérification.** Le calcul du doublement donne moins d'une minute par mois. **Méfiance** : il suppose des pannes
# indépendantes. En pratique, les deux copies partagent le même code, la même configuration, parfois la même base : une mauvaise
# livraison les arrête toutes les deux. Le vrai gain est bien plus modeste.
#
# | Voie | Avantage | Inconvénient |
# |---|---|---|
# | Fiabiliser chaque module | aucune structure à changer | chaque « 9 » de plus coûte beaucoup plus cher que le précédent |
# | Raccourcir la chaîne | souvent la moins chère | billets en retard, prix parfois périmés |
# | Doubler | fort gain sur les pannes de machine | coût, bascule à tester, aucun effet sur un bug commun |
#
# > **À retenir.** Une promesse faite au client ne se recopie pas sur chaque module. Plus la chaîne est longue, plus chaque maillon
# > doit être solide.

# %% [markdown]
# ### Exercice B3 - Régler la lenteur des mots de passe
#
# **Énoncé.** On reprend le modèle du cours 2 : un pirate avec 1 000 processeurs et un milliard d'essais, et 32 processeurs chez
# Backbeat. La sécurité exige **au moins un jour** d'attaque. L'exploitation exige **au plus 60 %** d'occupation. Quel coût $h$
# choisir pour 100, 200, puis 400 connexions par seconde ?
#
# **Rappels.** Durée d'attaque : $10^9 \times h / 1000$ secondes. Occupation : $c \times h / 32$, avec $c$ connexions par seconde.
#
# **Solution.** La sécurité donne un minimum. Un jour compte 86 400 secondes, donc $h \ge 86\,400 / 10^6 = 0{,}0864$ s, soit **86,4 ms**.
# L'exploitation donne un maximum : $h \le 0{,}6 \times 32 / c$, soit 192 ms, 96 ms, puis 48 ms.

# %%
h = np.linspace(1, 260, 200)
low = 86_400 * 1000 * c4.ATTACKER_CORES / c4.GUESSES
fig, ax = plt.subplots(figsize=(10.5, 4.8))
ax.fill_between([low, 260], 0, 0.6, color=PRIMARY[100], lw=0)
ax.axvline(low, color=INK2, ls=":", lw=1.5)
ax.axhline(0.6, color=INK2, ls=":", lw=1.5)
ax.text(low - 3, 1.12, t("c4_x_win_day"), ha="right", color=INK2)
ax.text(258, 0.62, t("c4_x_win_cpu"), ha="right", color=INK2)
for logins, color in ((100, BLUE), (200, AMBER), (400, RED)):
    ax.plot(h, c4.login_load(h, logins), color=color, lw=2.6, label=t("c4_x_win_logins", n=logins))
    high = 0.6 * 1000 * c4.CORES / logins
    window = t("c4_x_win_ok", a=fmt(low, 0), b=fmt(high, 0)) if high >= low else t("c4_x_win_none")
    print(t("c4_x_win_logins", n=logins) + ", " + window)
ax.set_xlim(0, 260)
ax.set_ylim(0, 1.2)
ax.set_yticks(np.arange(0, 1.1, 0.2), [fmt(v, 0, pct=True) for v in np.arange(0, 1.1, 0.2)])
ax.set_xlabel(t("c4_hash_x"))
ax.set_ylabel(t("c4_x_win_y"))
ax.legend(loc="lower right")
title(ax, t("c4_x_win_title"), t("c4_x_win_sub"))
plt.show()

# %% [markdown]
# **Vérification.** Une droite est acceptable là où elle traverse la zone verte.
#
# - À **100** connexions, il y a de la place : 150 ms, par exemple, laisse une marge des deux côtés.
# - À **200**, il ne reste que dix millisecondes de choix. Le réglage tient, mais la moindre croissance le casse.
# - À **400**, la fenêtre est vide. **Aucun réglage ne convient** : le problème a quitté la conception pour devenir un problème de
#   structure. Il faut des processeurs dédiés à la connexion (64 au lieu de 32 suffisent à rouvrir la fenêtre), ou faire connecter
#   les clients avant l'ouverture.
#
# > **À retenir.** Deux exigences opposées dessinent une fenêtre. Tant qu'elle est ouverte, on règle. Quand elle se ferme, on change
# > la structure ou l'on renégocie une exigence.

# %% [markdown]
# ### Exercice B4 - Six qualités, cinq seuils, un choix
#
# **Énoncé.** Le cours 2 a noté 243 architectures sur six qualités. Le métier pose maintenant ses conditions, par ordre
# d'importance : sécurité d'au moins 6, disponibilité 6, scalabilité 5, performance 5, économie 4. Combien d'architectures
# survivent à chaque étape ? Parmi les survivantes, laquelle est la plus simple ? La « moins mauvaise » du cours est-elle encore là ?
#
# **Rappels.** On filtre d'abord par les seuils, on départage ensuite. On n'additionne jamais des notes qui n'ont pas la même
# importance.
#
# **Solution.**

# %%
rules = {"security": 6, "availability": 6, "scalability": 5, "performance": 5, "economy": 4}
left, counts = c4.shortlist(rules)
combos, scores = c4.configurations()
best = max(np.flatnonzero(left), key=lambda i: scores[i, c4.QUALITIES.index("simplicity")])
steps = [t("c4_x_fun_all")] + [t("c4_x_fun_add", name=t(f"c4_ql_{q}").lower(), v=v) for q, v in rules.items()]
fig, ax = plt.subplots(figsize=(10, 4.6))
ax.barh(steps + [t("c4_x_fun_best")], counts + [1], color=[PRIMARY[200]] * len(counts) + [GREEN], height=0.65)
for i, c in enumerate(counts + [1]):
    ax.text(c + 3, i, fmt(c, 0), va="center", fontweight="bold")
ax.invert_yaxis()
ax.set_xticks([])
ax.grid(False)
title(ax, t("c4_x_fun_title"), t("c4_x_fun_sub"))
plt.show()

# %%
levers = ", ".join(f"{t('c4_lv_' + k)} {v}" for k, v in zip(c4.LEVERS, combos[best]) if v)
marks = ", ".join(f"{t('c4_ql_' + k).lower()} {fmt(v, 1)}" for k, v in zip(c4.QUALITIES, scores[best]))
print(t("c4_x_left", levers=levers, scores=marks))

# %% [markdown]
# **Vérification.** Il reste 23 architectures sur 243. La plus simple mise sur un peu de cache, beaucoup de chiffrement et
# beaucoup de copies, **sans découper** le système. Toutes ses notes respectent les seuils.
#
# La « moins mauvaise » du cours est **éliminée** : elle n'avait que 5,5 en disponibilité. Rien d'anormal. Elle était le meilleur
# choix *en l'absence de priorités*. Dès que le métier en exprime, la réponse change.
#
# **Pour aller plus loin.** Montez le seuil d'économie de 4 à 7 et relancez : que devient la liste ? Un filtre qui ne laisse rien
# passer est une information utile : le métier demande l'impossible, et il vaut mieux le savoir avant de construire.
#
# > **À retenir.** Des seuils d'abord, une préférence ensuite. Cette méthode explique son résultat : on peut dire *quelle* exigence a
# > éliminé *quelle* option.

# %% [markdown]
# ### Exercice B5 - Une file d'attente juste
#
# **Énoncé.** Un festival met 1 000 billets en vente. 6 000 personnes arrivent, en 8 secondes pour la moitié d'entre elles, plus
# tard pour les autres : connexion lente, téléphone ancien, handicap. 30 robots envoient chacun 20 requêtes. Les organisateurs
# veulent une vente « **équitable** ». Ce mot n'est dans aucune norme : définissez-le, mesurez-le, et comparez trois règles.
#
# 1. Premier arrivé, premier servi.
# 2. Tirage au sort parmi toutes les requêtes.
# 3. Tirage au sort avec une seule entrée par personne vérifiée (un robot sur dix passe quand même).
#
# **Rappels.** Une bonne définition contient une population, une mesure et un seuil.
#
# **Solution.** Nous proposons un **indice d'équité** : la chance d'obtenir un billet pour la moitié la plus lente du public,
# divisée par la chance de la moitié la plus rapide. 1 veut dire que la vitesse ne compte pas, 0 que seuls les rapides sont servis.
# Seuil visé : au moins 0,9, avec moins de 1 % des billets pour les robots.

# %%
edges = np.array([0, 2, 4, 6, 8, 12, 16, 24, 40])
fig, ax = plt.subplots(figsize=(10.5, 4.8))
for policy, color in (("first", RED), ("lottery", AMBER), ("verified", GREEN)):
    runs = [c4.ticket_draw(policy, np.random.default_rng(seed)) for seed in range(100)]
    delay, won = np.concatenate([r[0] for r in runs]), np.concatenate([r[1] for r in runs])
    chance = [won[(delay >= a) & (delay < b)].mean() for a, b in zip(edges, edges[1:])]
    ax.plot((edges[1:] + edges[:-1]) / 2, chance, color=color, lw=2.6, marker="o", label=t(f"c4_x_pol_{policy}"))
    print(t("c4_x_fair", name=t(f"c4_x_pol_{policy}"), b=fmt(np.mean([r[2] for r in runs]), 1, pct=True),
            f=fmt(np.mean([c4.fairness(*r[:2]) for r in runs]), 2)))
ax.set_ylim(0, 1.05)
ax.set_yticks(np.arange(0, 1.1, 0.2), [fmt(v, 0, pct=True) for v in np.arange(0, 1.1, 0.2)])
ax.set_xlabel(t("c4_x_fair_x"))
ax.set_ylabel(t("c4_x_fair_y"))
ax.legend()
title(ax, t("c4_x_fair_title"), t("c4_x_fair_sub"))
plt.show()

# %% [markdown]
# **Vérification.** Au hasard et sans robot, chacun aurait $1000 / 6000 \approx 16{,}7\ \%$ de chances : c'est la hauteur de la ligne
# verte.
#
# - **Premier arrivé** : tout se joue dans les premières secondes, et la moitié lente n'obtient rien (indice 0). Les robots
#   prennent près de la moitié des billets.
# - **Tirage des requêtes** : la vitesse ne compte plus, l'indice est bon. Mais les robots, avec leurs 600 entrées sur 6 600, emportent
#   environ 9 % des billets. Un seul indice ne suffisait donc pas : il fallait aussi le second seuil.
# - **Tirage vérifié** : les deux seuils sont tenus.
#
# **Est-ce une caractéristique d'architecture ?** Passons les trois critères. Hors du domaine ? On peut en débattre, mais elle dit bien
# *comment* vendre. Structure ? Oui : il faut une salle d'attente séparée, une vérification d'identité, un tirage avant l'achat.
# Critique ? Pour un festival, sans doute : une vente jugée injuste fait la une.
#
# | | Premier arrivé | Tirage vérifié |
# |---|---|---|
# | Avantages | simple, compris de tous, réponse immédiate | équitable, robots écartés, pic étalé |
# | Inconvénients | favorise les robots, crée le pic | attente du résultat, vérification à construire, données personnelles en plus |
# | Quand | petite vente, places en surnombre | demande très supérieure à l'offre |
#
# Remarquez l'effet de bord heureux : avec un tirage, plus personne n'a intérêt à se précipiter. La règle d'équité **réduit aussi le
# pic**, donc le besoin d'élasticité. Et l'effet de bord fâcheux : vérifier les personnes pèse sur la confidentialité.
#
# > **À retenir.** Vous avez le droit d'inventer une caractéristique, si vous la définissez, la mesurez et lui fixez un seuil. Méfiez-vous
# > d'un indice unique : il laisse souvent une porte ouverte.
#
# **Suite :** [chapitre 5, identifier les caractéristiques](../05_identifying_characteristics/README.md).
