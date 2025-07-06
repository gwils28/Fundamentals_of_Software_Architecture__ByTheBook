# %% [markdown]
# # Chapitre 2 - Exercices
#
# [English version](../../en/02_architectural_thinking/02_exercises.ipynb)
#
# La partie A répond aux questions de discussion du livre pour ce chapitre (reformulées). La partie B propose des
# exercices originaux sur Backbeat : **énoncé, rappels, solution, vérification, à retenir**. Cherchez d'abord seul.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A4 | Questions du livre | critères, pyramide, largeur, rester proche du code |
# | B1 | Placer quatre décisions sur la gamme | architecture ou conception |
# | B2 | Un quatrième destinataire trop curieux | sujet ou files |
# | B3 | Contrôler l'équilibre d'un radar | largeur de connaissances |
# | B4 | Combien de jours coder ? | goulot d'étranglement |
# | B5 | Répondre à « et si un club perd sa connexion ? » | homme des cavernes congelé |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch02_thinking as c2
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, INK, INK2, BG, NEUTRAL, SEQ
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Quels sont les trois critères qui aident à dire si une décision relève plutôt de l'architecture ou plutôt de
# la conception ?**
#
# Sa **portée stratégique** (réflexion, nombre de personnes concernées, durée de vie), l'**effort** nécessaire pour
# la réaliser ou en changer, et l'**importance des compromis**. Plus les trois sont élevés, plus on est du côté de
# l'architecture. Quand ils divergent, comme pour le format du code-barres de Backbeat, la discussion porte
# justement sur le critère qui dépasse.
#
# **A2. Quels sont les trois niveaux de la pyramide des connaissances ? Un exemple pour chacun.**
#
# - *Ce que je sais faire* : écrire une requête SQL avec des jointures, la tester, l'accélérer.
# - *Ce que je connais sans savoir le faire* : je sais que le traçage distribué suit une requête à travers plusieurs
#   services, mais je n'en ai jamais installé.
# - *Ce dont j'ignore l'existence* : par définition, je ne peux pas donner d'exemple pour moi-même ! Je peux en
#   donner un *au passé* : avant ce chapitre, vous n'aviez peut-être jamais entendu parler d'un aiguillage AMQP.
#
# **A3. Pourquoi la largeur technique compte-t-elle plus que la profondeur pour un architecte ?**
#
# Parce que son travail est de **choisir** en rapprochant des besoins et des contraintes. Connaître cinq solutions
# possibles vaut mieux qu'en maîtriser une seule, que l'on proposerait partout. Notre simulation le confirme et le
# nuance : la valeur du choix passe de 0,50 à 0,76 entre une et huit techniques, puis redescend si l'on se disperse.
# Un minimum de fond reste nécessaire pour juger.
#
# **A4. Comment un architecte peut-il garder de la profondeur et rester proche du code ?**
#
# En réalisant de petites fonctionnalités **hors du chemin critique**, prévues une à trois itérations plus tard. S'il
# ne peut pas développer avec l'équipe : écrire des prototypes (proprement), traiter de la dette technique, corriger
# des bugs, automatiser des tâches et des contrôles, relire du code.

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - Placer quatre décisions sur la gamme
#
# **Énoncé.** Notez de 0 à 10 chacune de ces décisions sur les trois critères (portée stratégique, effort, compromis),
# puis dites qui devrait décider.
#
# a) Renommer une variable. b) Représenter les montants en centimes entiers plutôt qu'en nombres à virgule. c) Permettre
# la lecture des billets hors connexion à l'entrée des salles. d) Installer une base de données par pays.
#
# Votre classement dépend-il de l'importance que vous donnez à chaque critère ?
#
# **Rappels.** La position est la moyenne des critères, pondérée si l'on veut. Pour tester un classement, on tire des
# pondérations au hasard et l'on regarde s'il tient.

# %%
answers = {"rename": (0, 1, 0), "money": (4, 8, 3), "barcode_scan": (7, 8, 8), "tenant": (9, 9, 9)}
weightings = np.random.default_rng(5).dirichlet((1, 1, 1), 400)
fig, ax = plt.subplots(figsize=(9.5, 3.6))
for y, (name, scores) in enumerate(answers.items()):
    places = np.array([c2.position(scores, w) for w in weightings])
    jitter = np.random.default_rng(y).uniform(-0.22, 0.22, len(places))
    ax.scatter(places, y + jitter, s=10, color=np.where(places > 5, GREEN, BLUE), alpha=0.5, lw=0)
    ax.scatter(c2.position(scores), y, s=120, marker="D", color=AMBER, zorder=4)
    print(t("c2_x_share", name=t(f"c2_x_new_{name}"), share=fmt((places > 5).mean(), 0, pct=True)))
ax.axvline(5, color=INK2, lw=1, ls="--")
ax.set_yticks(range(4), [t(f"c2_x_new_{n}") for n in answers])
ax.set_xlim(-0.3, 10)
ax.set_xticks([0, 5, 10], [t("c2_axis_design"), t("c2_axis_grey"), t("c2_axis_archi")])
ax.grid(False)
title(ax, t("c2_x_wt_title"), t("c2_x_wt_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Le losange est la moyenne simple, chaque petit point une pondération différente.
#
# - **Renommer une variable** : conception, quelle que soit la pondération. Le développeur décide seul.
# - **Montants en centimes** : (4, 8, 3), moyenne 5. En pleine zone grise. L'idée est simple et ses inconvénients
#   légers, mais revenir en arrière une fois des millions de lignes enregistrées coûte cher. On en discute en équipe,
#   *tôt*, et l'on écrit le choix.
# - **Lecture hors connexion** : architecture. Il faut copier des données dans chaque salle, donc accepter qu'elles ne
#   soient pas à jour : un même billet peut passer à deux portes.
# - **Une base par pays** : architecture, sans débat possible. C'est peut-être aussi une question juridique.
#
# **Vérification.** Vos notes peuvent différer de deux ou trois points. Refaites le calcul avec les vôtres : si une
# décision reste du même côté pour presque toutes les pondérations, le désaccord n'a pas d'importance.
#
# > **À retenir.** Inutile de débattre des poids quand la conclusion n'en dépend pas. Le temps de discussion se réserve
# > à la zone grise.
#
# ### Exercice B2 - Un quatrième destinataire trop curieux
#
# **Énoncé.** Un partenaire extérieur, qui vend des affiches de concert, voudrait être prévenu de chaque vente. Il n'a
# besoin que de la salle et de la date. Backbeat utilise un sujet.
#
# a) Écrivez le code qui liste ce qu'il recevrait en trop. b) Un collègue répond : « ce n'est rien, il ignorera les
# champs inutiles ». Que lui dites-vous ? c) Proposez deux solutions, avec leur prix.
#
# **Rappels.** Un sujet diffuse un message unique : la réunion des besoins de tous les abonnés.

# %%
needs = c2.NEEDS | {"partner": {"venue_id", "sold_at"}}
extra = c2.excess_fields(needs)["partner"]
print(t("c2_x_excess", who=t("c2_partner"), fields=", ".join(sorted(t(f"c2_field_{f}") for f in extra))))
c2.fields_figure(needs)

# %% [markdown]
# **Solution.**
#
# a) Le partenaire recevrait six champs inutiles, dont le nom, l'e-mail et la référence bancaire des clients.
#
# b) Ignorer un champ ne l'empêche pas d'avoir été **transmis**. Des données personnelles sortiraient de l'entreprise
# sans nécessité, ce que la réglementation européenne sur les données personnelles demande justement d'éviter
# (principe de minimisation). Et rien n'indiquerait à Backbeat que le partenaire les conserve.
#
# c) Deux possibilités parmi d'autres :
#
# - **une file réservée au partenaire**, alimentée par un petit composant abonné au sujet, qui ne recopie que deux
#   champs. Prix : un composant de plus à écrire et à surveiller. Avantage : Commandes ne change pas ;
# - **un second sujet, public**, au contenu volontairement pauvre. Prix : deux contrats à maintenir. Avantage : le
#   prochain partenaire s'y branchera sans travail.
#
# **Vérification.** Dans la figure, la ligne du partenaire doit contenir exactement deux cases vertes.
#
# > **À retenir.** L'avantage du sujet (« n'importe qui peut s'abonner ») et son inconvénient (« n'importe qui peut
# > s'abonner ») sont la même phrase. Un compromis n'est pas une liste de pour et une liste de contre : c'est souvent une
# > seule propriété, vue des deux côtés.
#
# ### Exercice B3 - Contrôler l'équilibre d'un radar
#
# **Énoncé.** Voici le radar d'un développeur de Backbeat qui vient d'être nommé architecte. Écrivez un contrôle qui
# signale les quarts sans aucun point à *évaluer*. Que lui conseillez-vous ?
#
# **Rappels.** Quatre quarts (techniques, outils, plateformes, langages), quatre anneaux (adopter, essayer, évaluer,
# éviter).

# %%
developer = [("languages", "adopt")] * 5 + [("languages", "trial")] * 3 + [("languages", "assess")] * 2 + \
            [("tools", "adopt")] * 4 + [("platforms", "adopt")]
fig, axes = plt.subplots(1, 2, figsize=(11.5, 3.8))
for ax, radar, name in ((axes[0], developer, "before"), (axes[1], [b[:2] for b in c2.RADAR], "after")):
    table = np.array([[radar.count((q, r)) for r in c2.RINGS] for q in c2.QUADRANTS])
    ax.imshow(table, cmap=SEQ, vmin=0, vmax=6, aspect="auto")
    for (i, j), v in np.ndenumerate(table):
        ax.text(j, i, v, ha="center", va="center", color=BG if v >= 4 else (INK if v else NEUTRAL[300]), fontsize=12)
    ax.set_xticks(range(4), [t(f"c2_ring_{r}") for r in c2.RINGS])
    ax.set_yticks(range(4), [t(f"c2_quad_{q}") for q in c2.QUADRANTS])
    ax.tick_params(length=0)
    ax.grid(False)
    title(ax, t(f"c2_x_radar_{name}"), t("c2_x_radar_sub"))
    empty = [t(f"c2_quad_{q}") for q, row in zip(c2.QUADRANTS, table) if row[c2.RINGS.index("assess")] == 0]
    print(t(f"c2_x_radar_{name}"), "-", t("c2_x_radar_empty", q=", ".join(empty) or t("c2_x_radar_ok")))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Le radar du développeur a dix points sur quinze dans les langages, aucun dans les techniques, et rien à
# éviter. C'est un excellent radar de *développeur*. Pour un architecte, il signale trois choses :
#
# - aucune **technique** (événements, tests de l'architecture, fiches de décision) : l'étage du milieu de sa pyramide est
#   étroit ;
# - rien à **éviter** : il n'a pas encore décidé à quoi renoncer, alors que son temps n'augmentera pas ;
# - rien à évaluer dans trois quarts sur quatre : ses vingt minutes du matin iront naturellement aux langages.
#
# Conseil : garder deux langages, déplacer le reste, et ajouter un point à évaluer par quart, choisi dans les problèmes
# *actuels* de Backbeat.
#
# **Vérification.** Le même contrôle appliqué au radar du cours ne doit signaler aucun quart.
#
# > **À retenir.** Un radar décrit autant ce que l'on ignore que ce que l'on sait. Les cases vides sont les plus
# > utiles.
#
# ### Exercice B4 - Combien de jours coder ?
#
# **Énoncé.** L'équipe termine 5 fonctionnalités par semaine, dont 30 % exigent 2 jours de code critique, que
# l'architecte tient à garder.
#
# a) Combien de jours par semaine doit-il coder au minimum ? b) Ce minimum suffit-il ? c) Il ne dispose que de 1,25 jour.
# Quelle part de fonctionnalités critiques peut-il absorber ?
#
# **Rappels.** La charge est le travail qui arrive divisé par le travail possible. Au-dessus de 1, la file grandit sans
# fin.

# %%
days = np.array([1, 1.25, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5])
waits = []
for a in days:
    pairs = [c2.deliveries("architect", np.random.default_rng(s), availability=a) for s in range(100)]
    waits.append(np.mean([(done - ready).mean() for ready, done in pairs]))
fig, ax = plt.subplots(figsize=(8.5, 4))
ax.plot(days, waits, color=BLUE, marker="o")
ax.axvline(3, color=INK2, lw=1, ls="--")
ax.text(3.08, 6, t("c2_x_days_limit", d=3), color=INK2, fontsize=9.5)
ax.set_xlabel(t("c2_x_days_x"))
ax.set_ylabel(t("c2_x_days_y"))
ax.set_ylim(0)
title(ax, t("c2_x_days_title"), t("c2_x_days_sub"))
fig.tight_layout()
plt.show()
for a, w in zip(days, waits):
    if a in (1.25, 3, 4):
        print(t("c2_p_wait", d=fmt(a, 2), w=fmt(w, 1)))
for share in (0.05, 0.125, 0.30):
    print(t("c2_x_load", share=fmt(share, 1, pct=True), load=fmt(c2.architect_load(share), 1)))

# %% [markdown]
# **Solution.**
#
# a) Il arrive $5 \times 0{,}30 \times 2 = 3$ jours de travail critique par semaine : il lui faut au moins **3 jours**.
#
# b) Tout juste. À 3 jours exactement, une fonctionnalité prête attend encore 0,7 semaine en moyenne, car le travail
# arrive irrégulièrement. Il faut 4 jours pour descendre vers 0,3 semaine. À 4 jours de code par semaine, il n'est plus
# architecte.
#
# c) $1{,}25 / (5 \times 2) = 12{,}5$ %. Au-delà, l'attente augmente chaque semaine.
#
# **Vérification.** La charge affichée vaut 1,0 pour 12,5 % et 2,4 pour 30 %. Avec 1,25 jour, l'attente moyenne
# atteint 6 semaines sur la période simulée, et elle serait plus longue si l'on simulait plus longtemps.
#
# > **À retenir.** Le piège du goulot n'est pas une question de compétence ni de bonne volonté. C'est une division.
#
# ### Exercice B5 - Répondre à « et si un club perd sa connexion ? »
#
# **Énoncé.** Le directeur veut équiper les 12 clubs d'une seconde connexion, pour 6 000 euros par an. L'équipe propose
# trois autres dépenses. Pour chacune, on connaît le coût annuel et la part du risque supprimée (données inventées).
# Que recommandez-vous, et comment le dire sans vexer ?
#
# | Parade | Risque visé | Coût par an | Part supprimée |
# |---|---|---|---|
# | Seconde connexion | un club perd sa connexion | 6 k€ | 90 % |
# | Répétition générale avant chaque festival | panne à l'ouverture | 20 k€ | 60 % |
# | Livraison progressive | livraison ratée | 10 k€ | 70 % |
# | Verrou unique sur les sièges | siège vendu deux fois | 5 k€ | 95 % |
#
# **Rappels.** Gain net = (coût attendu du risque × part supprimée) moins le coût de la parade.

# %%
fixes = {"venue_offline": (6, 0.90), "opening_crash": (20, 0.60), "bad_deploy": (10, 0.70), "double_sale": (5, 0.95)}
gain = {name: c2.exposure(name) * cut - price for name, (price, cut) in fixes.items()}
order = sorted(gain, key=gain.get)
fig, ax = plt.subplots(figsize=(9.5, 3.4))
bars = ax.barh(range(4), [gain[n] for n in order], color=[GREEN if gain[n] > 0 else AMBER for n in order])
for y, name in enumerate(order):
    v = gain[name]
    ax.text(v + (0.6 if v > 0 else -0.6), y, fmt(v, 1), va="center", ha="left" if v > 0 else "right", color=INK2)
ax.axvline(0, color=INK2, lw=1)
ax.set_yticks(range(4), [t(f"c2_x_fix_{n}") for n in order])
ax.set_xlim(-9, 39)
ax.grid(axis="y", visible=False)
ax.set_xlabel(t("c2_x_ratio_x"))
title(ax, t("c2_x_ratio_title"), t("c2_x_ratio_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** La seconde connexion coûte 6 000 euros pour éviter 360 euros de pertes attendues : elle perd 5 600 euros
# par an. La répétition générale en rapporte 34 000, la livraison progressive 23 600, le verrou 6 400.
#
# **Comment le dire.** Ne pas répondre « ce risque est ridicule ». Plutôt : « Vous avez raison, c'est déjà arrivé. J'ai
# estimé ce que cela nous coûte, à côté de nos autres risques. Voyez-vous une erreur dans mes chiffres ? Si non, je
# propose de commencer par la répétition générale, et de prévoir une liste imprimée des billets dans chaque club : cela
# ne coûte presque rien. »
#
# On reconnaît l'expérience, on montre les nombres, on propose une parade bon marché.
#
# **Vérification.** À partir de quelle fréquence la seconde connexion serait-elle rentable ? Il faut
# $f \times 8 \times 0{,}9 > 6$, soit $f > 0{,}83$ : presque un incident par an, au lieu d'un tous les vingt ans. Voilà
# le **point de bascule** à surveiller.
#
# > **À retenir.** On ne guérit pas une peur en la niant. On lui donne un nombre, une parade proportionnée, et un seuil
# > à partir duquel on changera d'avis.
#
# **Retour aux** cours [1](02_lecture_1_design_and_breadth.ipynb) **et** [2](02_lecture_2_trade_offs_and_coding.ipynb).
