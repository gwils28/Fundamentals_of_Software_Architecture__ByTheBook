# %% [markdown]
# # Chapitre 25 - Cours 2 : entraîner une équipe
#
# [English version](../../en/25_negotiation_and_leadership/25_lecture_2_leadership.ipynb)
#
# Un architecte dirige rarement les gens au sens hiérarchique. On le suit parce que ses idées sont claires, parce qu'il
# aide, parce qu'il est là. Ce cours passe en revue ce qui construit cette confiance : parler simplement, viser loin en
# avançant à petits pas, choisir ses mots, protéger le temps de l'équipe.
#
# Plan :
# 1. Les 4 C
# 2. La complexité accidentelle
# 3. Pragmatique et visionnaire
# 4. L'exemple plutôt que le titre
# 5. Réunions : filtrer
# 6. Réunions : regrouper
# 7. Être présent
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 25. Les
# textes, dialogues, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch25_negotiation as c25
from archkit.plotting import set_style, title, BLUE, GREEN, RED, INK2, NEUTRAL
set_style()

# %% [markdown]
# ## 1. Les 4 C
#
# Le livre résume le comportement attendu en quatre mots anglais : *communication, collaboration, clear, concise*.
# (Rien à voir avec les quatre niveaux du modèle C4, chapitre 23.)

# %%
c25.draw_four_cs()

# %% [markdown]
# Les symptômes du bas sont utiles : on repère plus facilement une phrase entendue dans un couloir qu'une qualité
# absente. Si l'on parle de « **son** architecture », c'est la collaboration qui manque, pas le schéma.
#
# ## 2. La complexité accidentelle
#
# On distingue deux complexités. L'**essentielle** vient du problème : absorber 6 000 requêtes par seconde sans vendre
# deux fois un siège est difficile, quoi que l'on fasse. L'**accidentelle** vient de nous : nous avons rendu difficile un problème qui ne l'était
# pas. (La distinction est due à Fred Brooks.)
#
# Voici deux architectures qui rendent exactement le même service. Supposons 8 ms par étape et 99,9 % de disponibilité pour
# chacune.

# %%
c25.draw_complexity()

# %% [markdown]
# **Lecture.** Les six boîtes rouges n'apportent rien au spectateur. Elles coûtent 48 ms par achat et une cinquantaine
# d'heures d'arrêt par an, sans parler du temps passé à les comprendre. Pourquoi existent-elles ? Rarement par
# incompétence : pour « être prêt au cas où », pour essayer un outil, parfois pour prouver sa valeur ou rester
# indispensable.
#
# **Trois questions pour l'éviter** : quel besoin d'aujourd'hui cette boîte sert-elle ? Que se passe-t-il si on la retire ?
# Puis-je l'expliquer à un nouvel arrivant en deux phrases ? La contrepartie existe : retirer une couche d'isolation utile
# (un adaptateur devant la banque, si l'on compte vraiment en changer) serait une simplification trop hâtive.
#
# ## 3. Pragmatique et visionnaire
#
# Le trafic monte sans raison claire, et les pages rament. Un architecte seulement **visionnaire** propose un *data mesh* :
# des données réparties par domaine, avec leurs propres équipes. Un architecte seulement **pragmatique** ajoute un serveur
# et passe à autre chose. L'architecte efficace commence par une question : **où est le goulot d'étranglement ?**
#
# Modèle de l'étape « réseau » : les serveurs web tiennent 700 requêtes par seconde ; la base traite 1 000 requêtes SQL par
# seconde ; chaque page fait 3 lectures (le programme) et 1 écriture (un siège). La plus petite limite gagne.

# %%
names = list(c25.OPTIONS)
fig, ax = plt.subplots(figsize=(9.4, 4))
for y, name in enumerate(names):
    load, limit = c25.max_load(name)
    ax.barh(y, load, color=GREEN if load >= 600 else NEUTRAL[400], height=0.6)
    ax.text(load + 8, y, t("c25_opt_row", w=c25.OPTIONS[name][-1], b=t("c25_opt_" + limit)), va="center", fontsize=9,
            color=INK2, bbox=dict(fc="#F7F8F6", ec="none", pad=1), zorder=4)
ax.axvline(600, color=RED, ls="--", lw=1.6)
ax.text(596, -0.62, t("c25_opt_peak"), color=RED, ha="right", va="center", fontsize=9.5)
ax.set_yticks(range(len(names)), [t("c25_opt_" + n) for n in names])
ax.set(xlabel=t("c25_opt_x"), xlim=(0, 880), ylim=(4.6, -0.95))
title(ax, t("c25_opt_title"), t("c25_opt_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Aujourd'hui, la base sature à 250 requêtes par seconde. Le *data mesh* déplace les analyses, qui ne pèsent que
# 10 % de la base : quarante semaines pour 25 requêtes de mieux. Une base par service double la capacité sans atteindre
# le pic. Un simple **cache du programme**, deux semaines de travail, répond au besoin et déplace le goulot vers les
# serveurs web, faciles à multiplier.
#
# Le *data mesh* n'est pas une mauvaise idée : c'est une bonne idée **pour un autre problème**. Le pragmatisme consiste à
# regarder le budget, le délai, les compétences de l'équipe, les compromis et les limites techniques avant de s'enthousiasmer.
# (Le modèle est grossier : il ignore les verrous de la base, les réponses lentes et la fraîcheur du cache.)
#
# Et la vision ? On la garde, sous forme d'une route avec des **déclencheurs**.

# %%
c25.draw_roadmap()

# %% [markdown]
# Chaque étape résout un problème présent *et* va dans la bonne direction. Écrire le déclencheur à l'avance évite deux
# erreurs : construire trop tôt, et découvrir trop tard. La direction y voit un budget maîtrisé, l'équipe un travail
# réalisable, et tous savent où l'on va.
#
# ## 4. L'exemple plutôt que le titre
#
# « Fais-le, je suis l'architecte. » Cela fonctionne une fois. Le respect vient d'ailleurs : du travail fait ensemble, de
# l'écoute, et des **mots**. Comparez.

# %%
who = (t("c25_lea"), t("c25_you"))
fig, axes = plt.subplots(2, 1, figsize=(10.8, 7.6), height_ratios=[1, 1.08])
c25.dialogue([(0, "c25_a1", None, None), (1, "c25_a2", "c25_a2n", "-"), (0, "c25_a3", "c25_a3n", "-")], who,
             t("c25_ask_bad"), ax=axes[0])
c25.dialogue([(0, "c25_a1", None, None), (1, "c25_b2", "c25_b2n", "+"), (0, "c25_b3", "c25_b3n", "+")], who,
             t("c25_ask_good"), ax=axes[1])
fig.tight_layout()
plt.show()

# %% [markdown]
# Le conseil technique est le même. Mais la question a fait sortir ce que seule Léa savait : on ne met pas les sièges en
# cache. **« As-tu envisagé... » n'est pas une politesse, c'est une façon d'obtenir de l'information.**
#
# Autres gestes simples, et leurs limites :
#
# | Geste | Pourquoi il marche | Attention |
# |---|---|---|
# | Appeler les gens par leur nom, bien prononcé | reconnaît la personne | sincère, sinon cela sonne faux |
# | Demander un service plutôt qu'exiger : « j'ai attendu trop longtemps, peux-tu m'aider ? » | on aime aider, on déteste obéir | seulement si c'est vrai, et rarement : le crédit s'épuise ; accepter un « non » |
# | Reprendre en privé, féliciter en public | protège la face | ne pas laisser passer un comportement blessant |
# | Aider sur un problème avant qu'on le demande | fait de vous la personne vers qui l'on va | aider n'est pas faire à la place |
# | Animer un déjeuner technique | partage, visibilité | volontaire, et pas toujours vous |
#
# Une réplique comme « c'est idiot » coûte bien plus que l'idée écartée : plus personne ne proposera rien, et l'on retrouve
# l'ignorance pluraliste du chapitre 24. Gerald Weinberg le disait en une formule : quel que soit le problème, c'est
# toujours un problème humain. C'est exagéré, et c'est un excellent réflexe.
#
# Le livre insiste aussi sur le respect des distances : une poignée de main suffit, en tenant compte des cultures et des
# personnes, et l'on sait se retirer quand quelqu'un n'a pas envie de parler.
#
# ## 5. Réunions : filtrer
#
# L'agenda d'un architecte se remplit tout seul. Or une heure en réunion est une heure loin de l'équipe. Il y a deux sortes de
# réunions : celles que l'on **subit** et celles que l'on **impose**. Pour les premières, filtrez.

# %%
c25.draw_filter()

# %% [markdown]
# Deux conséquences utiles : si l'architecte *et* un développeur sont invités, l'architecte peut y aller seul et protéger le
# travail de l'équipe. Et demander l'ordre du jour n'a rien d'impoli : c'est ce qui permet de venir préparé.
#
# Pour les réunions que l'on impose, la question est inverse : ce que j'ai à dire vaut-il le temps cumulé de tous les
# présents ? Une heure à huit, c'est une journée de travail. Un message suffit souvent.
#
# ## 6. Réunions : regrouper
#
# Écrire du code demande une concentration longue, que Csikszentmihalyi a nommée le **flux** (*flow*). Paul Graham oppose
# l'emploi du temps du *manager*, découpé en heures, à celui du *maker*, qui a besoin de demi-journées. Une réunion au milieu
# de l'après-midi ne coûte pas une demi-heure : elle coupe l'après-midi en deux.
#
# Voici la semaine de l'équipe Placement. À droite, on a retiré les réunions où l'architecte peut représenter l'équipe (ambre)
# et groupé les autres juste après le déjeuner.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 5))
c25.draw_week(c25.WEEK, axes[0], t("c25_week_before"))
c25.draw_week(c25.tidy_week(), axes[1], t("c25_week_after"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Aucun jour n'était « plein », et deux heures et demie de réunions seulement ont été retirées sur neuf. Pourtant le
# travail profond passe de moins de 10 heures à plus de 30.
#
# Est-ce un exemple choisi pour convaincre ? Généralisons : des réunions de 30 minutes placées **au hasard** dans la journée,
# comparées aux mêmes réunions groupées, et au calcul naïf « 8 heures moins les réunions ».

# %%
counts = np.arange(0, 9)
rng = np.random.default_rng(3)
at_random = [np.mean([c25.focus_hours(c25.random_day(n, rng)) for _ in range(1500)]) for n in counts]
grouped = [c25.focus_hours(c25.group(c25.random_day(n, rng))) for n in counts]
fig, ax = plt.subplots(figsize=(8.8, 4.2))
ax.plot(counts, 8 - 0.5 * counts, color=INK2, ls="--", lw=1.4)
ax.plot(counts, grouped, color=GREEN, marker="o")
ax.plot(counts, at_random, color=BLUE, marker="o")
ax.text(5.5, 5.6, t("c25_focus_naive"), color=INK2)
ax.text(3.0, 5.15, t("c25_focus_group"), color=GREEN, ha="left")
ax.text(1.2, 2.9, t("c25_focus_random"), color=BLUE, ha="left")
ax.set(xlabel=t("c25_focus_x"), ylabel=t("c25_focus_y"), ylim=(0, 8.6))
title(ax, t("c25_focus_title"), t("c25_focus_sub"))
fig.tight_layout()
plt.show()
print({int(n): (round(float(a), 1), float(g)) for n, a, g in zip(counts, at_random, grouped)})

# %% [markdown]
# **Lecture.** Quatre réunions d'une demi-heure retirent 2 heures sur le papier. Placées au hasard, elles laissent environ
# 3 heures de travail profond ; groupées, 5,5. À partir de six réunions, même le regroupement ne sauve plus la journée : il
# faut en supprimer.
#
# **Ce que le modèle ignore** : le seuil de 2 heures et les 15 minutes de remise en route sont des hypothèses, certaines
# tâches tiennent en une heure, et certaines personnes supportent bien les coupures. Regrouper a aussi un coût : après deux
# heures de réunions d'affilée, plus personne n'écoute. Le bon horaire se décide **avec** l'équipe, souvent en début de
# matinée, après le déjeuner ou en fin de journée.
#
# ## 7. Être présent
#
# | Situation | Ce qui aide | Ce qui éloigne |
# |---|---|---|
# | Même bureau | s'asseoir avec l'équipe | un bureau fermé à un autre étage |
# | Même site | circuler, réserver un moment fixe pour les questions | n'apparaître qu'aux revues |
# | À distance | un canal ouvert, des heures de disponibilité affichées, l'écrit soigné | multiplier les visioconférences pour « rester en contact » |
#
# À distance, la clarté de l'écrit devient la première qualité de l'architecte : une décision bien rédigée (chapitre 21)
# travaille pendant que tout le monde dort.
#
# **Avantages et limites du leadership sans autorité.** Il crée de l'adhésion, fait remonter les problèmes et survit à
# l'absence du chef. Mais il est lent à construire, facile à perdre, et ne remplace pas une décision nette en pleine panne.
# Un bon architecte sait dire « là, c'est moi qui tranche, et voici pourquoi », et le dire rarement.
#
# > **À retenir.** Communiquer, collaborer, clair, concis. Traquez la complexité que vous avez créée vous-même. Cherchez le
# > goulot avant la solution, et gardez la vision sous forme d'étapes avec déclencheurs. Préférez la question à l'ordre.
# > Filtrez les réunions, puis groupez-les : le temps de l'équipe se compte en blocs, pas en minutes.
#
# **Suite :** [exercices](25_exercises.ipynb), puis [chapitre 26, les intersections](../26_architectural_intersections/README.md).
