# %% [markdown]
# # Chapitre 4 - Cours 2 : les conflits, et l'architecture la moins mauvaise
#
# [English version](../../en/04_characteristics_defined/04_lecture_2_conflicts_and_least_worst.ipynb)
#
# Réunion de lancement chez Backbeat. On demande au directeur quelles qualités il veut. Sa réponse : « Toutes. » Rapide, sûr,
# toujours disponible, facile à changer, et pas cher. Qui voudrait un site lent et fragile ?
#
# Ce cours montre pourquoi cette réponse est impossible, non par manque de talent ou de budget, mais parce que les
# qualités **se tiennent entre elles**. Puis il propose une façon de choisir.
#
# Plan :
# 1. Le nombre de conflits grandit vite
# 2. Une qualité ne bouge jamais seule
# 3. Un bouton, deux intérêts : la sécurité contre l'attente
# 4. Choisir un point sur la courbe : le cache
# 5. Viser la moins mauvaise
# 6. Garder le droit de se tromper
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 4. Les textes, figures,
# code et données de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch04_characteristics as c4
from archkit.plotting import set_style, title, GREEN, AMBER, RED, INK2
set_style()

# %% [markdown]
# ## 1. Le nombre de conflits grandit vite
#
# Chaque caractéristique retenue coûte deux fois. D'abord **pour elle-même** : il faut la concevoir, la construire, la
# mesurer, la maintenir. Ensuite **à cause des autres** : il faut vérifier qu'elle s'accorde avec chacune. Avec $n$
# caractéristiques, le nombre de paires vaut $n(n-1)/2$.

# %%
c4.pairs_figure()

# %% [markdown]
# **Lecture.** Chaque trait est une discussion possible. Avec 3 caractéristiques, une équipe garde les 3 conflits en tête. Avec
# 10, il y en a 45, et personne ne sait plus dire pourquoi une décision a été prise. Toutes les paires ne sont pas en conflit,
# mais il faut les examiner pour le savoir.
#
# Un système qui veut tout faire bien finit aussi par devenir **générique** : des options, des couches et des réglages pour
# des besoins que personne n'a. D'où la règle du livre : retenir *le moins possible* de caractéristiques, et non le plus.
#
# ## 2. Une qualité ne bouge jamais seule
#
# Piloter un hélicoptère demande les deux mains et les deux pieds, et agir sur une commande oblige à corriger les autres.
# Richards et Ford comparent l'architecture à cet exercice. Voici une carte de ces commandes liées.

# %%
c4.synergy_figure()

# %% [markdown]
# **Lecture.** On choisit une ligne, on lit ce qu'elle entraîne. Ces signes sont **notre jugement**, sur des cas courants : à
# discuter, pas à appliquer.
#
# - La ligne **Sécurité** est presque toute ambre. Chiffrer, contrôler, journaliser, isoler : chaque protection ajoute du
#   travail, des étapes et des pannes possibles.
# - La ligne **Disponibilité** se paie surtout en simplicité et en coût : il faut des machines en double, et savoir basculer
#   de l'une à l'autre.
# - Les lignes **Maintenabilité** et **Simplicité** sont presque toutes vertes. Ce sont de bonnes alliées, et elles ne
#   figurent pourtant dans presque aucun cahier des charges.
# - La carte **n'est pas symétrique**. Plus de sécurité ralentit beaucoup ; plus de performance ne nuit qu'un peu à la
#   sécurité (on est tenté de sauter un contrôle).
#
# Les signes dépendent aussi de *la façon* de s'y prendre. Un cache améliore la performance en ajoutant de la complexité ;
# supprimer une requête inutile l'améliore en en retirant. Regardons donc deux conflits de près, avec des chiffres.
#
# ## 3. Un bouton, deux intérêts : la sécurité contre l'attente
#
# Backbeat garde les mots de passe sous forme d'empreintes, calculées par une fonction **volontairement lente**. Si la table
# est volée, un pirate doit refaire ce calcul pour chaque mot de passe essayé. Plus la fonction est lente, plus il perd de
# temps. Mais Backbeat la calcule aussi, à chaque connexion.
#
# Hypothèses inventées : le pirate loue 1 000 processeurs et essaie un milliard de mots de passe sur un compte. Backbeat a 32
# processeurs, et une ouverture provoque 100 connexions par seconde. Notons $h$ le coût d'une empreinte :
#
# $$\text{attaque} = \frac{10^9 \times h}{1000} \qquad\qquad \text{occupation} = \frac{100 \times h}{32}$$

# %%
c4.hash_figure(np.random.default_rng(1))

# %%
rng = np.random.default_rng(1)
for h in (10, 100, 250, 310):
    print(t("c4_p_hash", h=h, d=fmt(c4.attack_days(h), 1), u=fmt(c4.login_load(h), 0, pct=True),
            w=fmt(c4.login_p95(h, rng), 2)))

# %% [markdown]
# **Lecture.** À gauche, la protection grandit **en ligne droite** : dix fois plus lent, dix fois plus sûr. À droite, l'attente
# grandit aussi en douceur, puis **s'envole** en approchant de 320 ms, là où les 32 processeurs ne suffisent plus.
#
# Le conflit n'est donc pas le même partout. Entre 10 et 100 ms, on multiplie la protection par dix pour un dixième de seconde
# d'attente : un très bon échange. De 250 à 310 ms, on gagne un quart de protection et l'attente fait plus que doubler. Au-delà, plus
# personne n'entre, et une sécurité parfaite n'a plus rien à protéger.
#
# **Peut-on sortir du conflit ?** En partie, en changeant la structure : isoler la connexion dans un service avec ses propres
# processeurs, ou la faire passer *avant* l'ouverture. On ne supprime pas l'échange, on le déplace : vers le coût dans le premier
# cas, vers le confort du client dans le second.
#
# *Ce que le modèle ignore :* un vrai pirate commence par les mots de passe les plus courants, et peut disposer de matériel
# spécialisé. L'exercice B3 reprend ce calcul pour choisir une valeur.
#
# ## 4. Choisir un point sur la courbe : le cache
#
# Second conflit, entre **performance** et **justesse**. Le plan de salle est consulté 200 fois par seconde. Le lire en base à chaque
# fois la fatigue ; le garder en mémoire quelques secondes la soulage, mais certains clients voient libre un siège déjà
# vendu.

# %%
fig, ax = plt.subplots(figsize=(10.5, 5.2))
for sales, key, color in ((0.1, "quiet", GREEN), (5, "open", RED)):
    rng = np.random.default_rng(1)
    durations = (0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10)
    points = np.array([c4.cache_tradeoff(ttl, sales, rng) for ttl in durations])
    ax.plot(*points.T, color=color, lw=2.4, marker="o", ms=7, label=t(f"c4_ttl_{key}"))
    for ttl, (x, y) in zip(durations, points):
        ax.annotate(fmt(ttl, 0 if ttl >= 1 else 2 if ttl < 0.1 else 1), (x, y), xytext=(6, 7),
                    textcoords="offset points", fontsize=9, color=INK2)
ax.set_xscale("log")
ax.set_xticks([0.1, 1, 10], [fmt(v, 1) for v in (0.1, 1, 10)])
ax.set_yticks(np.arange(0, 1.1, 0.25), [fmt(v, 0, pct=True) for v in np.arange(0, 1.1, 0.25)])
ax.set_ylim(-0.02, 1.1)
ax.set_xlabel(t("c4_ttl_x"))
ax.set_ylabel(t("c4_ttl_y"))
ax.legend(loc="center right")
title(ax, t("c4_ttl_title"), t("c4_ttl_sub"))
plt.show()

# %% [markdown]
# **Lecture.** Aller vers la gauche soulage la base, descendre rend les pages plus justes. On voudrait le coin en bas à gauche, et
# **aucun réglage n'y mène**.
#
# - **Jour calme** (vert) : un cache d'une seconde ramène la base de 200 lectures à une seule par seconde, pour environ 5 % de pages
#   périmées. Excellente affaire.
# - **Ouverture** (rouge) : le même réglage donne environ 80 % de pages périmées. Même code, même bouton, verdict inverse. À ce rythme, une
#   page est de toute façon vieille avant que le client ait choisi.
#
# « Périmé » veut dire ici qu'au moins une vente manque sur la page, pas que le siège visé est déjà pris. Le client perd un clic,
# pas son argent, tant que la réservation elle-même vérifie le siège en base.
#
# Une courbe comme celle-ci s'appelle un **front de Pareto** : chaque point est le meilleur possible *pour un certain compromis*.
# L'architecte ne cherche pas le bon point tout seul. Il dessine la courbe, puis demande au métier où se placer.
#
# ## 5. Viser la moins mauvaise
#
# Prenons un peu de hauteur, avec six qualités et cinq leviers à la fois : cache, chiffrement, copies, découpage,
# automatisation. Chaque levier a trois niveaux (rien, un peu, beaucoup), et améliore certaines qualités en dégradant
# d'autres. Cela fait $3^5 = 243$ architectures possibles. Les effets sont **inventés pour l'exemple**, dans l'esprit de la carte
# de la section 2.

# %%
c4.least_worst_figure()

# %%
combos, scores, chosen = c4.picks()
for name, i in chosen.items():
    levers = ", ".join(f"{t('c4_lv_' + lever)} {level}" for lever, level in zip(c4.LEVERS, combos[i]) if level)
    print(t("c4_p_pick", name=t(f"c4_lw_{name}"), m=fmt(scores[i].mean(), 1), w=fmt(scores[i].min(), 1), levers=levers))

# %% [markdown]
# **Lecture.** À gauche, chaque croix est une architecture. Le coin en haut à droite est vide : **aucune** des 243 n'obtient au
# moins 6 partout.
#
# - **La plus sûre** (rouge) a 10 en sécurité, et 1 en simplicité. Personne ne saura la faire évoluer.
# - **La meilleure moyenne** (bleu) brille en performance et en disponibilité. Mais elle tombe à 4,5 en sécurité et en économie. Une
#   moyenne élevée peut cacher un trou, et c'est dans le trou qu'on tombe.
# - **La moins mauvaise** (vert) ne dépasse jamais 6,5. Mais sa plus mauvaise note est 5,5 : la plus haute de toutes les plus
#   mauvaises notes.
#
# C'est le conseil le plus connu de ce chapitre : ne visez pas la *meilleure* architecture, visez la **moins mauvaise**. Ce n'est pas
# de la résignation. Un système tombe par son point le plus faible, rarement par manque d'excellence ailleurs.
#
# | Règle de choix | Avantage | Inconvénient | Quand |
# |---|---|---|---|
# | Maximiser une qualité | clair, facile à défendre | crée des trous | une qualité décide de la survie |
# | Maximiser la moyenne | simple à calculer | cache les trous, suppose les notes comparables | premier tri |
# | Éviter le pire | robuste | peut brider une vraie force | besoins équilibrés ou mal connus |
# | Seuils, puis préférence | proche du raisonnement humain | demande des seuils honnêtes | cas général (exercice B4) |
#
# **Nuance.** « Moins mauvaise » ne veut pas dire « moyenne partout ». Si Backbeat signe un festival, l'élasticité devient vitale : on lui
# fixe un seuil élevé, et on cherche la moins mauvaise *parmi celles qui le tiennent*. Le choix part toujours des priorités de
# l'entreprise, sujet du chapitre 5.
#
# ## 6. Garder le droit de se tromper
#
# Le besoin de demain n'est pas celui d'aujourd'hui. Comparons deux équipes, sur 16 trimestres et 4 000 futurs tirés au hasard.
#
# - La première devine **parfaitement** le besoin de départ, mais son architecture est rigide : elle rattrape 8 % de l'écart par
#   trimestre.
# - La seconde se trompe nettement au départ (écart de 3), mais son architecture se modifie bien : elle rattrape 45 % de l'écart.

# %%
hard, easy = c4.adaptation(0.08, 0), c4.adaptation(0.45, 3)
fig, ax = plt.subplots(figsize=(10.5, 4.6))
ax.plot(hard, color=AMBER, lw=2.8, label=t("c4_ad_hard"))
ax.plot(easy, color=GREEN, lw=2.8, label=t("c4_ad_easy"))
ax.set_xlabel(t("c4_ad_x"))
ax.set_ylabel(t("c4_ad_y"))
ax.set_xlim(0, 16)
ax.set_ylim(0, 3.2)
ax.legend(loc="upper right")
title(ax, t("c4_ad_title"), t("c4_ad_sub"))
plt.show()

# %% [markdown]
# **Lecture.** La seconde équipe passe devant dès le troisième trimestre. Après quatre ans, son écart est environ cinq fois plus petit
# (0,4 contre 2,2). Le premier trait monte parce que le besoin s'éloigne plus vite que l'architecture ne le suit.
#
# **Les limites du modèle.** Il suppose un besoin qui dérive toujours, et il ne fait pas payer la facilité de changement. Or elle a
# un prix : des tests, des frontières nettes, de l'automatisation. Pour un outil qui vivra six mois, la première équipe a raison.
#
# La conclusion reste précieuse : **si l'on peut changer d'avis à bon compte, il n'est plus nécessaire d'avoir raison du premier
# coup.** Une architecture se construit par itérations, comme le reste du logiciel. L'alternative, tout prévoir avant de commencer, se
# défend quand l'erreur est irréversible : du matériel embarqué, une norme de sécurité, un contrat figé.
#
# | Ce qu'il faut retenir pour choisir | Question à poser |
# |---|---|
# | Peu de caractéristiques | « Si nous ne pouvions en garder que trois ? » |
# | Des conflits visibles | « Que perd-on si l'on pousse celle-ci ? » |
# | Pas de trou | « Quelle est notre plus mauvaise note ? » |
# | Le droit de changer | « Combien coûterait de revenir en arrière ? » |
#
# **Perspectives.** Le chapitre 5 extrait les caractéristiques d'un besoin réel, le 6 les mesure et les surveille, le 7 montre qu'elles
# peuvent différer d'une partie du système à l'autre. Cette dernière idée desserre l'étau : on n'a pas toujours à trouver *un*
# compromis pour tout. Le chapitre 19 s'en servira pour choisir un style.
#
# > **À retenir.** Chaque caractéristique coûte pour elle-même et pour ses effets sur les autres. On ne les maximise pas toutes : on
# > choisit un compromis avec le métier, on surveille la plus mauvaise note, et l'on garde une architecture facile à modifier. *Viser la
# > moins mauvaise*, puis l'améliorer.
#
# **Suite :** [exercices](04_exercises.ipynb), puis [chapitre 5, identifier les caractéristiques](../05_identifying_characteristics/README.md).
