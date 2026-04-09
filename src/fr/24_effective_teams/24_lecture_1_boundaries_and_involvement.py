# %% [markdown]
# # Chapitre 24 - Cours 1 : la juste liberté, la juste présence
#
# [English version](../../en/24_effective_teams/24_lecture_1_boundaries_and_involvement.ipynb)
#
# Une architecture n'existe que si une équipe la construit. L'architecte influence donc le résultat autant par la
# façon dont il travaille avec les développeurs que par ses choix techniques. Deux dosages décident de presque
# tout : **combien de liberté** laisser à l'équipe, et **combien de présence** lui offrir.
#
# Plan :
# 1. Abattre le mur
# 2. Les contraintes forment une pièce
# 3. Quelle est la bonne taille ? Un petit calcul
# 4. Trois façons d'être architecte
# 5. Mesurer l'implication nécessaire
# 6. L'implication change avec le temps
# 7. Dire qui décide de quoi
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 24. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch24_teams as c24
from archkit.plotting import set_style, title, BLUE, GREEN, AMBER, INK2
set_style()

# %% [markdown]
# ## 1. Abattre le mur
#
# Dans l'organisation traditionnelle, l'architecte analyse, dessine, puis transmet. L'équipe code. Entre les deux,
# un mur : un autre étage, un autre service, une autre réunion.

# %%
c24.draw_collaboration()

# %% [markdown]
# Le mur de gauche ne bloque pas les plans : ils passent très bien. Il bloque **le retour**. L'équipe découvre que
# la grille de sièges ne tient pas en mémoire, contourne le problème, et l'architecte continue de raisonner sur un
# système qui n'existe plus. À droite, l'architecte fait partie de l'équipe, même à distance et même s'il en suit
# plusieurs : il explique, il aide, et il **apprend** ce qui ne marche pas.
#
# ## 2. Les contraintes forment une pièce
#
# L'architecte pose des contraintes : « les modules se parlent par événements », « une seule base relationnelle ».
# Le livre propose une image très parlante : ces contraintes sont les **murs d'une pièce** dans laquelle l'équipe
# travaille. Les points ambre ci-dessous sont les outils et solutions utilisables ; les gris sont hors de portée.

# %%
c24.draw_rooms()

# %% [markdown]
# - **Trop étroite** : l'équipe ne peut plus prendre la bonne bibliothèque. Elle contourne, se décourage, et les
#   meilleurs partent.
# - **Trop vaste** : tout est possible, donc tout se discute. L'équipe multiplie les essais et finit par faire le
#   travail de l'architecte, sans le mandat.
# - **Ajustée** : assez de choix pour bien faire, assez de murs pour avancer.
#
# ## 3. Quelle est la bonne taille ? Un petit calcul
#
# Traduisons l'image. Pour chaque choix technique, l'architecte autorise $k$ solutions. Chacune convient plus ou
# moins au problème (une note au hasard entre 0 et 1). L'équipe les étudie toutes, ce qui coûte $a$ heures par
# solution, garde la meilleure, et paie des contournements proportionnels à ce qui lui manque. En moyenne :
#
# $$\text{heures perdues}(k) = a\,k + \frac{b}{k+1}$$
#
# Le premier terme est le prix d'une pièce trop vaste, le second celui d'une pièce trop étroite. Prenons $b = 40$ h
# et trois équipes qui étudient une solution plus ou moins vite.

# %%
fig, ax = plt.subplots(figsize=(8.8, 4.6))
ks = np.arange(1, 17)
line = np.linspace(1, 16, 200)
for key, browse, color, xy in (("junior", 4, AMBER, (2.6, 49)), ("mixed", 1.5, BLUE, (10.4, 25.5)),
                               ("senior", 0.6, GREEN, (10.0, 6.3))):
    ax.plot(line, browse * line + 40 / (line + 1), color=color, lw=1.6)
    ax.scatter(ks, [c24.choice_cost(k, browse, 40, np.random.default_rng(k)) for k in ks], color=color, s=26)
    k = c24.best_room(browse, 40)
    ax.scatter([k], [browse * k + 40 / (k + 1)], marker="D", s=95, color=color, zorder=4)
    ax.text(*xy, t("c24_u_" + key), color=color, fontsize=9.5)
    print(t("c24_u_" + key), "->", fmt(k, 1))
ax.set(xlabel=t("c24_u_x"), ylabel=t("c24_u_y"), ylim=(0, 60), xlim=(0.5, 16.5))
title(ax, t("c24_u_title"), t("c24_u_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Les trois courbes ont un creux, et ce creux **se déplace**. Une équipe débutante, qui met longtemps
# à évaluer une solution, gagne à n'en recevoir que deux. Une équipe expérimentée profite de sept. Le même jeu de
# contraintes protège la première et étouffe la seconde.
#
# Remarquez aussi la forme : à gauche du creux, la courbe monte brutalement ; à droite, doucement. Pour l'équipe
# expérimentée, se tromper vers « un peu trop de liberté » coûte bien moins que l'inverse. Pour l'équipe
# débutante, l'excès de choix coûte vite très cher.
#
# **Ce que le modèle ignore** : des développeurs qui choisissent chacun leur solution (la cohérence se perd), la
# motivation, l'apprentissage, et le fait que l'on peut élargir la pièce avec le temps.
#
# ## 4. Trois façons d'être architecte
#
# Les contraintes trop serrées ou trop lâches viennent souvent d'une posture. Le livre force le trait et en
# décrit trois. Voici ce que chacune remet à l'équipe pour le même besoin : *bloquer un siège pendant dix minutes*.

# %%
c24.draw_personalities()

# %% [markdown]
# | | Le contrôleur | L'absent | L'architecte efficace |
# |---|---|---|---|
# | Il décide | de tout, jusqu'aux classes | de presque rien | du composant, de ses opérations, de ses limites |
# | La pièce est | trop étroite | trop vaste | ajustée |
# | L'équipe | obéit, puis s'ennuie | tâtonne, fait son travail à lui | conçoit et décide |
# | Comment on le devient | promu développeur, il regrette son métier | dispersé entre trop de projets, éloigné du code | en travaillant avec l'équipe |
# | Signal d'alarme | « utilise ce patron-ci » | « c'est un détail d'implémentation » | - |
#
# Le premier piège guette surtout les nouveaux architectes : concevoir des classes, c'est ce qu'ils savaient faire
# de mieux. Le second arrive sans prévenir, à force de réunions. Dans les deux cas, le remède est le même : rester
# **assez proche du code pour savoir**, et assez loin pour laisser faire.
#
# Notez que le contrôleur n'a pas toujours tort. Une équipe débutante, sur un problème difficile, a besoin de
# consignes précises. La question n'est donc pas « quel architecte suis-je ? » mais « **lequel faut-il ici ?** »
#
# ## 5. Mesurer l'implication nécessaire
#
# Le livre adapte une idée de Roy Osherove, le **leadership élastique** : la présence de l'architecte s'étire ou se
# contracte selon l'équipe. Cinq facteurs, chacun noté de -20 (l'équipe se débrouille) à +20 (elle a besoin de
# vous) :
#
# | Facteur | Vers -20 | Vers +20 | Pourquoi |
# |---|---|---|---|
# | Familiarité | ils ont déjà travaillé ensemble | ils se découvrent | une équipe soudée s'organise seule |
# | Taille | 5 personnes ou moins | 12 ou plus | la coordination explose (cours 2) |
# | Expérience | surtout des confirmés | surtout des débutants | besoin de formation |
# | Complexité | projet simple | projet très complexe | plus de décisions délicates |
# | Durée | 2 mois | 2 ans | l'élan retombe, les reports s'accumulent |
#
# Le dernier surprend. Sur un projet court, l'urgence suffit à garder le cap ; sur un projet long, les sujets difficiles
# glissent de mois en mois, et il faut quelqu'un pour les ramener.
#
# Notre version est graduée : entre les deux bornes, la note varie en ligne droite. Appliquons-la à trois équipes de
# Backbeat : **Contrôle d'accès** (4 confirmés qui se connaissent peu, projet simple de 2 mois), **Grille de sièges**
# (5 personnes soudées, projet très complexe de 5 mois) et **Reversements** (10 personnes, surtout débutantes, 14 mois).

# %%
c24.draw_scores()

# %% [markdown]
# **Lecture.** Le contrôle d'accès demande une présence légère : répondre aux questions, vérifier le cap. Les
# reversements demandent un vrai accompagnement au quotidien.
#
# La **grille de sièges** mérite que l'on s'arrête. Son total conseille de rester en retrait, alors que c'est le
# projet le plus risqué de l'entreprise. L'addition a noyé le +20 de la complexité sous quatre notes négatives. Le
# score dit : « cette équipe n'a pas besoin d'aide pour *s'organiser* ». Il ne dit pas que l'architecte peut ignorer
# ses *décisions*. **Un total ne remplace pas la lecture des lignes.**
#
# Le total est-il au moins solide ? Les cinq facteurs n'ont aucune raison de peser autant. Tirons 5 000 fois leur
# importance au hasard.

# %%
fig, ax = plt.subplots(figsize=(9, 4))
weights = c24.random_weights(5000, np.random.default_rng(2))
spots = {"gates": (-78, 480), "grid": (-10, 330), "settlement": (66, 900)}
for (name, team), color in zip(c24.TEAMS.items(), (BLUE, GREEN, AMBER)):
    scores = c24.involvement(team)
    totals = np.array([sum(scores[f] * w[f] for f in scores) for w in weights])
    ax.hist(totals, bins=np.arange(-100, 101, 4), color=color, alpha=0.65)
    ax.text(*spots[name], t("c24_team_" + name), color=color, ha="center", fontweight="bold")
    same = np.mean([c24.posture(x) == c24.posture(sum(scores.values())) for x in totals])
    print(t("c24_sens_share", name=t("c24_team_" + name), p=fmt(same, 0, pct=True)))
for x in (-33, 33):
    ax.axvline(x, color=INK2, lw=1, ls="--")
ax.set(xlabel=t("c24_sens_x"), yticks=[], xlim=(-100, 100), ylim=(0, 1450))
title(ax, t("c24_sens_title"), t("c24_sens_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Pour le contrôle d'accès, la conclusion résiste à presque toutes les pondérations. Pour la grille de sièges, près d'un
# tirage sur trois change la posture, et un sur cinq pour les reversements, tout près d'une limite : le chiffre est une invitation à discuter, pas une réponse. C'est le bon usage de
# ce genre de grille : **structurer la conversation**, puis décider avec ce que l'on sait de l'équipe.
#
# ## 6. L'implication change avec le temps
#
# On calcule souvent ce score au lancement, puis on l'oublie. Refaisons le calcul chaque mois pour l'équipe
# Reversements : les gens apprennent à se connaître, les débutants progressent, la fin approche. Au huitième mois, trois
# personnes partent et sont remplacées.

# %%
fig, ax = plt.subplots(figsize=(8.8, 4.2))
path = c24.settlement_path()
for lo, hi, key in ((-60, -33, "step_back"), (-33, 33, "facilitate"), (33, 60, "guide")):
    ax.axhspan(lo, hi, color=c24.POSTURE_COLORS[key], alpha=0.12, lw=0)
    ax.text(14.35, (max(lo, -52) + min(hi, 52)) / 2, t("c24_p_" + key), ha="right", va="center",
            color=c24.POSTURE_COLORS[key], fontweight="bold")
ax.plot(range(len(path)), path, color=INK2, marker="o")
ax.annotate(t("c24_path_leave"), (8, path[8]), xytext=(8.3, 38), fontsize=9.5, color=INK2, ha="center",
            arrowprops=dict(arrowstyle="->", color=INK2))
ax.set(xlabel=t("c24_path_x"), ylabel=t("c24_path_y"), xlim=(-0.4, 14.5), ylim=(-60, 60))
title(ax, t("c24_path_title"), t("c24_path_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Un architecte qui garderait en juin la posture de janvier deviendrait, sans avoir changé, un contrôleur. Et un départ
# groupé remet le besoin à la hausse du jour au lendemain. Refaites le calcul **à chaque événement** : arrivée, départ,
# changement de périmètre.
#
# ## 7. Dire qui décide de quoi
#
# Reste à rendre les murs de la pièce **visibles**. L'exemple classique est l'ajout d'une bibliothèque. Sans règle, l'un
# demande la permission pour tout, l'autre pour rien. Un dessin suffit.

# %%
c24.draw_rights()

# %% [markdown]
# Le critère n'est pas la taille de la bibliothèque, mais **le coût d'un retour en arrière**. Un générateur de PDF se
# remplace en une journée. Un accès à la base de données traverse tout le code.
#
# Avant de proposer une bibliothèque, l'équipe répond à deux questions :
#
# 1. **Fait-elle double emploi** avec ce que nous avons déjà ?
# 2. **Qu'est-ce qui la justifie**, techniquement *et pour l'entreprise* ?
#
# La seconde moitié de la question 2 est un outil redoutable de douceur. À un développeur qui veut réécrire les
# reversements dans son langage préféré, on ne répond pas « non » mais « d'accord, si tu montres ce que Backbeat y
# gagne, formation et réécriture comprises ». Soit il trouve, et l'on apprend quelque chose ; soit il conclut lui-même.
#
# | Façon de guider | Avantage | Inconvénient | À choisir si |
# |---|---|---|---|
# | Tout valider soi-même | cohérence | goulet d'étranglement, équipe infantilisée | débutants, enjeu critique, durée courte |
# | Principes et droits de décision | rapide, responsabilise | demande de la confiance et une relecture de temps en temps | la plupart des cas |
# | Laisser faire | vitesse immédiate | dérive, doublons | prototype jetable |
# | Contrôles automatiques (chapitre 6) | impartial, permanent | ne couvre que le mesurable | en complément, dès que possible |
#
# **Perspective.** Quand les équipes deviennent nombreuses, cette carte des droits devient un sujet d'entreprise : chaque
# équipe décide dans son périmètre, et l'on ne remonte que ce qui engage les autres (chapitre 26). Le risque inverse
# existe : une carte de cinquante cases redevient une pièce trop étroite.
#
# > **À retenir.** Les contraintes forment une pièce : trop étroite, elle étouffe ; trop vaste, elle égare ; sa bonne
# > taille dépend de l'équipe. Cinq facteurs (familiarité, taille, expérience, complexité, durée) aident à doser sa
# > présence ; le total ouvre la discussion, il ne la clôt pas, et il se recalcule. Enfin, dites clairement qui décide
# > de quoi, selon le coût d'un retour en arrière.
#
# **Suite :** [cours 2, taille d'équipe et listes de contrôle](24_lecture_2_team_size_and_checklists.ipynb).
