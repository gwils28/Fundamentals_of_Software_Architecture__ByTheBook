# %% [markdown]
# # Chapitre 19 - Cours 2 : choisir, puis vérifier que le choix tient
#
# [English version](../../en/19_choosing_a_style/19_lecture_2_deciding_and_testing.ipynb)
#
# Le [cours 1](19_lecture_1_from_needs_to_shape.ipynb) a découpé le problème : trois groupes de besoins, des données à
# placer, des communications à choisir. Il reste à nommer un style, et surtout à savoir **à quel point ce choix est
# solide**.
#
# Plan :
# 1. Le piège du tableau de notes
# 2. Une méthode plus sobre : le moins cher qui suffit
# 3. Étude de cas monolithique
# 4. Étude de cas distribuée
# 5. Le choix de Backbeat
# 6. Mettre le choix à l'épreuve
# 7. Y aller par étapes
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 19. Les notes des
# styles sont celles des auteurs ; les textes, figures, données et simulations sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import styles
from archkit import ch19_choosing as c19
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, COLORS, AMBER, BG, INK, INK2, NEUTRAL, PRIMARY, SECONDARY, SEQ
set_style()
STYLE_COLOR = dict(zip(["service_based", "microservices", "event_driven", "space_based", "modular_monolith"],
                       [COLORS[0], COLORS[1], COLORS[4], COLORS[2], COLORS[3]]))

# %% [markdown]
# ## 1. Le piège du tableau de notes
#
# La méthode la plus répandue consiste à dresser une liste de critères, à leur donner des poids, puis à calculer
# une moyenne pour chaque style. Elle a l'air objective. Testons-la sans aucun projet en tête : tirons 20 000 jeux
# de poids **au hasard** et regardons qui gagne. Les critères sont les dix caractéristiques notées par les auteurs,
# plus le prix (6 moins le coût).

# %%
counts = [2, 4, 7, 11]
shown = ["microservices", "event_driven", "space_based", "service_based"]
fig, ax = plt.subplots(figsize=(10, 3.8))
for row, n in enumerate(counts):
    wins, left = c19.average_winners(n), 0.0
    parts = [(s, wins[s]) for s in shown] + [("others", 1 - sum(wins[s] for s in shown))]
    for s, share in parts:
        ax.barh(row, share, left=left, color=STYLE_COLOR.get(s, NEUTRAL[400]), height=0.68)
        if share > 0.045:
            ax.text(left + share / 2, row, fmt(100 * share, 0), color=BG, ha="center", va="center", fontweight="bold")
        left += share
for i, s in enumerate(shown + ["others"]):
    ax.scatter([], [], marker="s", s=70, color=STYLE_COLOR.get(s, NEUTRAL[400]), label=t(f"style_{s}") if s != "others" else t("c19_others"))
ax.legend(ncols=5, loc="upper center", bbox_to_anchor=(0.45, -0.16), columnspacing=1.2, handletextpad=0.2)
ax.set_yticks(range(len(counts)), [t("c19_avg_row", n=n) for n in counts])
ax.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0", "25", "50", "75", "100"])
ax.set_xlabel(t("c19_avg_x"), loc="right")
ax.invert_yaxis()
ax.set_xlim(0, 1)
ax.grid(False)
title(ax, t("c19_avg_title"), t("c19_avg_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Avec les onze critères, les microservices gagnent 70 % des tirages, sans que l'on sache rien du projet.
# Ce n'est pas la preuve qu'ils sont meilleurs. C'est un défaut de la méthode, pour trois raisons :
#
# 1. **Les critères se répètent.** Maintenabilité, testabilité, déployabilité, évolutivité et modularité vont souvent
#    ensemble : les microservices ont 5 partout. Le prix et la simplicité, où ils ont 1, ne comptent que deux fois.
# 2. **Une moyenne compense.** Un excellent score de testabilité ne rend pas élastique un système qui ne l'est pas.
# 3. **Une moyenne récompense l'excès.** Elle donne des points pour une qualité dont personne n'a besoin.
#
# > **Réflexe.** Devant un tableau de notes qui conclut, demandez : *quel style gagnerait avec des poids au
# > hasard ?* Si c'est le même, le tableau n'a rien appris à personne.
#
# ## 2. Une méthode plus sobre : le moins cher qui suffit
#
# Remplaçons la question « lequel est le meilleur ? » par « **lesquels suffisent, et quel est le moins cher
# d'entre eux ?** ».
#
# 1. Choisir **deux à quatre** besoins moteurs, avec un niveau exigé. Les autres deviennent des points de vigilance.
# 2. Éliminer les styles qui n'atteignent pas l'un des niveaux. Pas de compensation.
# 3. Parmi ceux qui restent, prendre le **moins cher**.
# 4. À égalité, regarder ce qui manque sur les besoins secondaires, puis la forme du problème et l'équipe.
#
# Appliquons cette règle aux deux premières étapes de Backbeat. « Club » : simplicité 4, réactivité 3. « Réseau » :
# simplicité 4, maintenabilité 2, évolutivité 2.

# %%
for stage, need in c19.STAGE_NEEDS.items():
    names = ", ".join(t(f"style_{s}") for s in c19.choose(need).qualified)
    print(t("c19_stage_line", stage=t(f"c19_stage_{stage}"), styles=names))

# %% [markdown]
# À l'étape « club », quatre styles suffisent, tous au même prix : les notes **ne tranchent pas**, et c'est une bonne
# nouvelle, car elles nous renvoient au contexte. Quatre développeurs, des écrans simples, des outils qui poussent
# vers les couches : le choix du chapitre 10 est raisonnable. À l'étape « réseau », les couches sont éliminées par la
# maintenabilité ; il reste trois styles, et la forme du problème (des domaines nets) désigne le monolithe modulaire.
#
# Et que se passe-t-il quand les exigences montent ? La carte suivante applique la règle à toutes les combinaisons
# de deux besoins.

# %%
fig, ax = plt.subplots(figsize=(9.4, 5.2))
face = {1: NEUTRAL[100], 2: PRIMARY[100], 3: PRIMARY[200], 4: SECONDARY[200], 5: SECONDARY[400]}
for e in range(1, 6):
    for dep in range(1, 6):
        style = c19.choose({"elasticity": e, "deployability": dep}).style
        color = face[styles.cost(style)] if style else "#F2DAD8"
        ax.add_patch(plt.Rectangle((e - 0.48, dep - 0.46), 0.96, 0.92, fc=color, ec="none"))
        label = t(f"style_{style}").replace(" ", "\n", 1) if style else t("c19_none")
        ax.text(e, dep + 0.1, label, ha="center", va="center", fontsize=9, color=INK)
        if style:
            ax.text(e, dep - 0.31, "€" * styles.cost(style), ha="center", va="center", fontsize=9, color=INK2)
ax.set_xlim(0.45, 5.55)
ax.set_ylim(0.5, 5.5)
ax.set_xticks(range(1, 6))
ax.set_yticks(range(1, 6))
ax.set_xlabel(t("c19_map_x"))
ax.set_ylabel(t("c19_map_y"))
ax.grid(False)
ax.spines[:].set_visible(False)
ax.tick_params(length=0)
title(ax, t("c19_map_title"), t("c19_map_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Dans la colonne de gauche, l'élasticité ne compte pas : on passe des couches au monolithe modulaire, au
# micronoyau, puis aux services. Dès que l'élasticité exigée atteint 2, il faut distribuer. En haut à droite, **aucun
# style ne suffit** : livrer très souvent *et* absorber des foules brutales, partout à la fois, n'existe pas en
# rayon. Il faut alors baisser une exigence ou **découper** le système. C'est le cas de Backbeat.
#
# | | Moyenne pondérée | Le moins cher qui suffit |
# |---|---|---|
# | Avantage | classe toutes les options, familier des comités | un critère raté se voit ; le prix garde sa place |
# | Inconvénient | compense, double compte, favorise le plus riche en étoiles | effet de seuil : 3 ou 4, la réponse saute |
# | Quand | options proches, critères indépendants | choix de structure, besoins vraiment exigés |
# | À compléter par | un test avec des poids au hasard | un test de sensibilité (partie 6) |
#
# ## 3. Étude de cas monolithique
#
# Le livre reprend *Silicon Sandwiches*, une chaîne de sandwicheries qui prend des commandes en ligne, avec des
# boutiques franchisées qui adaptent les recettes et les promotions. L'analyse donne un seul jeu de besoins et un
# petit budget : **un monolithe**. Mais lequel ? Un besoin sort du lot, la **personnalisation** locale.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.9))
d = Diagram(6.4, 5, title=t("c19_sand_a"), ax=axes[0])
d.zone(3.2, 2.85, 6.0, 2.5, ls="-")
web = d.box(3.2, 4.55, t("c19_sand_web"), w=2, h=0.6)
over = d.box(3.2, 2.1, t("c19_sand_over"), w=2.4, h=0.7, kind="accent")
for x, key in ((1.2, "order"), (3.2, "recipe"), (5.2, "promo")):
    part = d.box(x, 3.4, t(f"c19_sand_{key}"), w=1.75, h=0.7, kind="primary")
    d.arrow(web, part, src="bottom", dst="top")
    d.arrow(part, over, src="bottom", dst={"order": "left", "recipe": "top", "promo": "right"}[key])
db = d.db(1.3, 0.75, t("database"), w=1.9)
d.arrow((1.3, 1.6), db)
d.note(4.4, 0.75, t("c19_sand_note_a"))
d.check()
d = Diagram(6.4, 5, title=t("c19_sand_b"), ax=axes[1])
web = d.box(3.2, 4.55, t("c19_sand_web"), w=2, h=0.6)
core = d.box(3.2, 3.1, t("c19_sand_core"), w=2.8, h=1.0, kind="primary")
d.arrow(web, core)
plugs = [d.box(x, 1.45, t(f"c19_sand_p{i}"), w=1.5, h=0.8, kind="accent") for i, x in enumerate((1.2, 3.2, 5.2))]
for p in plugs:
    d.arrow(core, p, src="bottom", dst="top")
d.note(3.2, 0.4, t("c19_sand_note_b"))
d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# Les deux options répondent au besoin, avec des compromis opposés :
#
# | | Monolithe modulaire | Micronoyau |
# |---|---|---|
# | Personnalisation | à construire : un module de règles que chaque domaine interroge | offerte par la forme |
# | Risque principal | un domaine oublie d'interroger les règles (à vérifier par une fonction d'aptitude) | un noyau qui change force à revoir les greffons |
# | Simplicité (notes) | 5 | 4 |
# | Migration vers des services | facile si les tables suivent les domaines | possible pour le noyau, greffon par greffon |
# | À préférer si | les différences entre boutiques sont rares et petites | les différences sont nombreuses et changent souvent |
#
# Côté communication, la question se règle vite : rien n'est long ni massif, donc tout reste synchrone. Le livre
# ajoute au micronoyau des adaptateurs par type d'appareil (téléphone, site), le patron *Backend for Frontend*, qui
# reprend la même idée de greffon côté affichage.
#
# ## 4. Étude de cas distribuée
#
# Le second cas du livre, *Going, Going, Gone*, est une salle de ventes qui ouvre ses enchères au public en ligne, en
# direct. Tout y est contradictoire : une foule d'enchérisseurs, **un seul** commissaire-priseur, un ordre des offres à
# respecter, une vidéo à diffuser, un prestataire de paiement plus lent que les clôtures.

# %%
d = Diagram(13, 6.6, title=t("c19_auc_title"), subtitle=t("c19_auc_sub"))
d.zone(3.9, 5.0, 2.7, 2.2, t("c19_auc_z0"), kind="accent", ls="-")
d.zone(3.9, 1.6, 2.7, 2.2, t("c19_auc_z1"), kind="primary", ls="-")
d.zone(7.6, 3.3, 2.7, 2.4, t("c19_auc_z2"), kind="blue", ls="-")
d.zone(11.3, 5.0, 2.7, 2.2, t("c19_auc_z3"), kind="teal", ls="-")
d.zone(11.3, 1.6, 2.7, 2.2, t("c19_auc_z4"), kind="plum", ls="-")
bidder, host = d.person(0.95, 4.95, t("c19_auc_bidder")), d.person(0.95, 1.6, t("c19_auc_host"))
cap = d.box(3.9, 4.85, t("c19_auc_cap"), w=2.1, h=1.0, kind="accent")
hall = d.box(3.9, 1.45, t("c19_auc_hall"), w=2.1, h=1.0, kind="primary")
track = d.box(7.6, 3.1, t("c19_auc_track"), w=2.1, h=1.1, kind="blue")
stream = d.box(11.3, 4.85, t("c19_auc_stream"), w=2.1, h=1.0, kind="teal")
pay = d.box(11.3, 1.45, t("c19_auc_pay"), w=2.1, h=1.0, kind="plum")
d.arrow(bidder, cap)
d.arrow(host, hall)
d.arrow(cap, track, src="right", dst="left", ls="--")
d.arrow(hall, track, src="right", dst="left", ls="--")
d.arrow(track, stream, src="right", dst="left", ls="--")
d.arrow(track, pay, src="right", dst="left", ls="--")
d.show()

# %% [markdown]
# Ce schéma est notre version simplifiée ; celui du livre détaille huit services. Le raisonnement compte plus que le
# dessin :
#
# - la saisie en ligne et la saisie en salle font « la même chose », mais l'une doit absorber une foule et l'autre ne
#   doit **jamais** perdre une offre : les séparer évite de payer deux fois le niveau maximal ;
# - des files relient les zones, car les débits diffèrent. Si le paiement accepte une transaction toutes les 500 ms et
#   que cent ventes se terminent ensemble, un appel synchrone expirerait ; la file absorbe ;
# - deux styles arrivent en finale : événements et microservices. Les auteurs retiennent les microservices, car ils
#   permettent de donner des qualités différentes à **chaque** service, puis y ajoutent des messages. Le point faible
#   des microservices, la performance, n'est pas nié : il est **traité** (peu d'appels en chaîne, flux en lecture seule).
#
# > **Une phrase à retenir.** Les auteurs précisent que ce n'est ni la « bonne » solution, ni la seule. On cherche
# > l'ensemble de compromis **le moins mauvais**.
#
# ## 5. Le choix de Backbeat
#
# Appliquons la méthode de la partie 2. D'abord en cherchant un style unique pour tout Backbeat, puis pour chaque
# groupe du cours 1, avec ses propres besoins moteurs.

# %%
rows = list(c19.QUANTA)
all_drivers = sorted({c for v in c19.DRIVERS.values() for c in v}, key=c19.CHARS.index)
needs = [({c: c19.merged_needs(c19.PARTS)[c] for c in all_drivers}, t("c19_fit_all"))]
needs += [({c: c19.merged_needs(c19.QUANTA[q])[c] for c in c19.DRIVERS[q]}, t(f"c19_group_{q}")) for q in rows]
gaps = np.array([[c19.missing(need, styles.ratings(s)) for s in styles.STYLES] for need, _ in needs])
fig, ax = plt.subplots(figsize=(11.5, 4))
ax.imshow(-np.minimum(gaps, 9), cmap=SEQ, vmin=-10, vmax=4, aspect="auto")
for (i, j), v in np.ndenumerate(gaps):
    ax.text(j, i, v, ha="center", va="center", color=BG if v <= 2 else INK, fontweight="bold" if v == 0 else "normal")
for i, q in enumerate(rows, start=1):
    j = styles.STYLES.index(c19.choose_quantum(q).style)
    ax.add_patch(plt.Rectangle((j - 0.47, i - 0.46), 0.94, 0.92, fc="none", ec=AMBER, lw=3))
ax.axhline(0.5, color=BG, lw=6)
ax.set_xticks(range(len(styles.STYLES)), [t(f"style_{s}") + "\n" + "€" * styles.cost(s) for s in styles.STYLES], rotation=25, ha="right")
ax.set_yticks(range(len(needs)), [name for _, name in needs])
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c19_fit_title"), t("c19_fit_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Première ligne : aucun zéro. Même les microservices laissent 4 étoiles manquantes si l'on veut tout,
# partout. Les trois lignes suivantes contiennent des zéros, et le moins cher de chaque ligne donne la réponse :
#
# - **socle** : basé sur des services. Les microservices conviendraient aussi, pour un coût de 5 au lieu de 2 ;
# - **ouverture** : basé sur l'espace, le seul à atteindre 5 sur les trois besoins ;
# - **après-achat** : piloté par les événements.

# %%
d = Diagram(13, 7.4, title=t("c19_final_title"), subtitle=t("c19_final_sub"))
c19.draw_final(d, t)
d.show()

# %% [markdown]
# **Comment lire ce schéma.** Pendant une ouverture, le spectateur choisit son siège dans la grille : plusieurs unités
# de placement gardent les sièges en mémoire et se copient leurs changements. La base partagée reçoit ces changements
# plus tard, sans ralentir personne. Au moment de payer, Ventes demande à la grille de confirmer le siège, puis publie
# « achat confirmé ». Billets, Notifications, Rapports et Reversements réagissent chacun à leur rythme.
#
# Ce que ce choix **coûte**, et qu'il faut écrire noir sur blanc :
#
# | Ce qui reste insuffisant | D'où cela vient | Ce que l'on prévoit |
# |---|---|---|
# | La grille est fragile en cas de panne (2 étoiles pour 3 souhaitées) | style basé sur l'espace | copies sur plusieurs machines, analyse de risque (chapitre 22) |
# | Elle est difficile à tester (1 pour 2) | idem | des essais de charge avant chaque grande ouverture |
# | Les événements se testent mal (2 pour 3) | style événementiel | des tests de contrat sur « achat confirmé » |
# | Trois styles à connaître au lieu d'un | l'hybride | une équipe par quantum, des décisions écrites (chapitre 21) |
#
# ## 6. Mettre le choix à l'épreuve
#
# Les notes sont des jugements d'experts. Que devient le choix si certaines sont fausses ? Donnons à **chaque** note une
# chance sur cinq d'être décalée d'une étoile, et refaisons le choix 4 000 fois.

# %%
fig, ax = plt.subplots(figsize=(10, 3.2))
for row, q in enumerate(rows):
    left = 0.0
    for style, share in c19.stability(q, 0.2).items():
        ax.barh(row, share, left=left, color=STYLE_COLOR.get(style, NEUTRAL[400]), height=0.66)
        name = t(f"style_{style}") if style else t("c19_none")
        if share > 0.1:
            ax.text(left + share / 2, row, f"{name}  {fmt(share, 0, pct=True)}", color=BG, ha="center", va="center", fontsize=9.5)
        left += share
ax.set_yticks(range(3), [t(f"c19_group_{q}") for q in rows])
ax.set_xticks([])
ax.invert_yaxis()
ax.set_xlim(0, 1)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c19_stab_title"), t("c19_stab_sub"))
fig.tight_layout()
plt.show()
for q in rows:
    changes = c19.tipping_points(q)
    for char, delta, style in changes:
        print(t("c19_tip", group=t(f"c19_group_{q}"), char=t(f"char_{char}"), delta=f"{delta:+d}", style=t(f"style_{style}")))
    if not changes:
        print(t("c19_tip_none", group=t(f"c19_group_{q}")))

# %% [markdown]
# **Lecture.**
#
# - **Ouverture.** La grille gagne ou *rien* ne convient (27 % des tirages). Le doute ne porte pas sur le style, mais sur
#   la possibilité d'atteindre l'exigence. Si elle bouge, ce sera pour la réduire : une salle d'attente virtuelle qui
#   laisse entrer les spectateurs par vagues, par exemple.
# - **Après-achat.** Solide : 82 % des tirages.
# - **Socle.** C'est le choix le plus fragile. Une seule étoile de plus sur **l'un quelconque** de ses quatre besoins
#   moteurs, et les microservices l'emportent. Leur coût supérieur est le seul argument qui les retient aujourd'hui.
#
# Une direction qui lit seulement « nous choisissons des services » croit la question réglée. La vraie réponse est :
# « **des services, tant que quatre livraisons par semaine nous suffisent. Le jour où chaque équipe devra livrer
# plusieurs fois par jour, il faudra rouvrir la question.** » Voilà ce qu'il faut écrire dans la décision. (Les quatre
# livraisons sont notre traduction du niveau 4, à fixer avec l'entreprise.)
#
# > **Limite de l'épreuve.** Nous avons secoué les notes, pas la liste des besoins ni la méthode. Un besoin oublié
# > (une loi sur la localisation des données, par exemple) ferait plus de dégâts que vingt étoiles fausses.
#
# ## 7. Y aller par étapes
#
# Un schéma cible n'est pas un plan. Backbeat part d'un monolithe modulaire (chapitre 11) et avance par étapes, dont
# chacune apporte un gain à elle seule.

# %%
d = Diagram(12.6, 3.4, title=t("c19_move_title"), subtitle=t("c19_move_sub"))
previous = None
for i, kind in enumerate(("neutral", "primary", "blue", "accent")):
    x = 1.6 + 3.13 * i
    box = d.box(x, 2.6, t(f"c19_move_{i}"), w=2.5, h=1.1, kind=kind, bold=True)
    d.text(x, 1.15, t(f"c19_move_g{i}"), fontsize=9.5)
    if previous:
        d.arrow(previous, box)
    previous = box
d.show()

# %% [markdown]
# L'ordre va du plus fondateur au plus risqué : des frontières nettes d'abord, car les deux autres étapes s'appuient
# dessus ; la grille en dernier, car c'est la pièce la plus chère et la plus difficile à tester. Si l'entreprise manque
# d'argent après l'étape 1, elle garde un système cohérent.
#
# **Ce que l'on livre à la fin** : la topologie (le schéma de la partie 5), des **décisions écrites** pour les points
# difficiles (chapitre 21) et des **fonctions d'aptitude** pour ceux qui doivent durer (chapitre 6). Pour Backbeat :
# « seul Ventes publie *achat confirmé* », « aucun service ne lit les tables d'un autre », « retenir un siège prend
# moins de 200 ms à 6 000 requêtes par seconde ».
#
# **Alternatives et perspectives.** On peut choisir par prototype (essayer deux options sur un vrai parcours) plutôt que
# par tableau : plus cher, mais les surprises arrivent plus tôt. On peut aussi viser une architecture **évolutive**, où
# chaque frontière est préparée mais pas encore coupée. Les frontières entre styles s'estompent d'ailleurs : bien des
# systèmes sont des hybrides, et les noms servent surtout à raisonner sur les morceaux.
#
# > **À retenir.** Une moyenne pondérée a des favoris ; un seuil suivi du prix montre les compromis. On choisit **par
# > groupe de besoins**, pas pour tout le système. Un choix n'est complet qu'avec son point de bascule : ce qui, demain,
# > nous ferait changer d'avis.
#
# **Suite :** [exercices](19_exercises.ipynb), puis [chapitre 20, les patrons d'architecture](../20_architectural_patterns/README.md).
