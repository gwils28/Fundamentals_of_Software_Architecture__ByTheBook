# %% [markdown]
# # Chapitre 24 - Cours 2 : taille d'équipe, signaux d'alerte, listes de contrôle
#
# [English version](../../en/24_effective_teams/24_lecture_2_team_size_and_checklists.ipynb)
#
# « Nous sommes en retard, ajoutons des développeurs. » La phrase paraît de bon sens. Ce cours montre pourquoi elle
# échoue souvent, comment reconnaître une équipe devenue trop grande, et comment de simples listes évitent des erreurs
# que même les experts commettent.
#
# Plan :
# 1. Le nombre de liens
# 2. Premier signal : la perte de processus
# 3. Le renfort tardif
# 4. Travailler en parallèle
# 5. Deuxième signal : l'ignorance pluraliste
# 6. Troisième signal : la responsabilité diluée
# 7. Listes de contrôle : lesquelles, et de quelle longueur ?
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 24. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch24_teams as c24
from archkit.plotting import set_style, title, BLUE, GREEN, AMBER, RED, INK2
set_style()

# %% [markdown]
# ## 1. Le nombre de liens
#
# Dans une équipe, chaque personne peut avoir besoin de parler à chaque autre. Avec $n$ personnes, cela fait
# $\frac{n(n-1)}{2}$ liens.

# %%
c24.draw_channels()

# %% [markdown]
# De 4 à 18 personnes, l'effectif est multiplié par 4,5 et le nombre de liens par plus de 25. Chaque lien ne coûte
# pas grand-chose : une question, une relecture, un malentendu à dissiper. C'est leur nombre qui épuise.
#
# ## 2. Premier signal : la perte de processus
#
# Une équipe de dix ne produit jamais dix fois ce que produit une personne. L'écart entre le potentiel et le réel
# s'appelle la **perte de processus**. Le livre la rattache à Fred Brooks et à son *Mythical Man-Month* ; en
# psychologie sociale, le terme est associé aux travaux d'Ivan Steiner.
#
# Un modèle minimal : chacun dispose de 30 heures utiles par semaine et consacre 1 heure à chaque collègue de son
# équipe. À partir de quand une personne de plus coûte-t-elle plus qu'elle n'apporte ?

# %%
n = np.arange(1, 31)
one = np.array([c24.weekly_output(k) for k in n])
split = np.array([c24.weekly_output(k, team=6) for k in n])
fig, ax = plt.subplots(figsize=(8.8, 4.6))
ax.plot(n, 30 * n, color=INK2, ls="--", lw=1.4)
ax.fill_between(n, one, 30 * n, color=RED, alpha=0.08, lw=0)
ax.plot(n, split, color=GREEN)
ax.plot(n, one, color=BLUE)
ax.scatter([n[one.argmax()]], [one.max()], s=90, color=BLUE, marker="D", zorder=4)
ax.text(14.2, 560, t("c24_loss_potential"), color=INK2, ha="right")
ax.text(24.6, 505, t("c24_loss_teams"), color=GREEN, ha="left")
ax.text(17, 262, t("c24_loss_one"), color=BLUE)
ax.text(28, 330, t("c24_loss_gap"), color=RED, ha="center")
ax.set(xlabel=t("c24_loss_x"), ylabel=t("c24_loss_y"), xlim=(1, 30.5), ylim=(0, 920))
title(ax, t("c24_loss_title"), t("c24_loss_sub"))
fig.tight_layout()
plt.show()
print({int(k): round(float(c24.weekly_output(k))) for k in (6, 10, 15, 20, 30)})

# %% [markdown]
# **Lecture.** Passer de 6 à 10 personnes ajoute 60 heures utiles au lieu de 120. Vers 15, l'équipe plafonne. Au-delà,
# chaque arrivée **retire** des heures. Découpés en équipes de 6 au plus, les mêmes gens gardent l'essentiel de leur
# potentiel (courbe verte), à une condition : que ces équipes aient peu à se dire. C'est exactement ce que doit
# permettre l'architecture (section 4).
#
# **Ce que le modèle ignore.** À 30 personnes, il prédit une production presque nulle : en réalité, les gens cessent de
# se parler ou se regroupent entre eux. L'heure par lien est inventée. Retenez la forme, un sommet puis une chute, pas
# le chiffre 15.
#
# ## 3. Le renfort tardif
#
# La **loi de Brooks** est plus précise que « trop de monde nuit ». Elle dit : ajouter des personnes à un projet
# *en retard* le retarde encore. Car un nouveau venu coûte avant de rapporter : il apprend, et quelqu'un doit lui
# apprendre.
#
# Une équipe de 6 finirait seule en semaine 24. On lui ajoute 4 personnes en semaine $s$. Pendant 8 semaines, elles ne
# produisent rien et prennent chacune 40 % du temps d'un ancien. Ensuite, elles rejoignent l'équipe (bleu) ou forment
# une équipe sur un travail séparé (vert).

# %%
weeks = np.arange(0, 25)
fig, ax = plt.subplots(figsize=(8.8, 4.4))
same = [c24.finish_week(s, 4) for s in weeks]
apart = [c24.finish_week(s, 4, separate=True) for s in weeks]
ax.axhline(24, color=INK2, ls="--", lw=1.4)
ax.plot(weeks, same, color=BLUE, marker="o")
ax.plot(weeks, apart, color=GREEN, marker="o")
ax.fill_between(weeks, 24, np.maximum(same, 24), color=RED, alpha=0.12, lw=0)
ax.text(24.4, 23.7, t("c24_brooks_none"), color=INK2, ha="right", va="top")
ax.text(4.0, 22.9, t("c24_brooks_same"), color=BLUE, ha="right")
ax.text(5.5, 20.1, t("c24_brooks_sep"), color=GREEN)
ax.set(xlabel=t("c24_brooks_x"), ylabel=t("c24_brooks_y"), xlim=(-0.5, 24.5), ylim=(18, 27))
title(ax, t("c24_brooks_title"), t("c24_brooks_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Un renfort n'est pas toujours une erreur. Arrivé au premier tiers du projet, il fait gagner du temps. Après
# la mi-parcours, il en fait perdre (zone rouge), et le pire moment est la semaine 18, précisément quand la panique
# pousse à recruter. Sur un travail **séparé**, le gain est nettement plus grand et le renfort reste utile plus longtemps.
#
# D'où le réflexe à avoir quand un chef de projet propose du monde : « **quel morceau peuvent-ils prendre seuls ?** »
# S'il n'y en a pas, il faut le dire, chiffres à l'appui.
#
# ## 4. Travailler en parallèle
#
# Comment savoir si une équipe se marche dessus, sans attendre le retard ? L'historique du code le dit. Comptons qui a
# modifié quoi pendant un mois, dans deux équipes de neuf personnes qui font le même nombre de modifications.

# %%
c24.draw_streams(np.random.default_rng(1))

# %% [markdown]
# À gauche, presque tout le monde touche à tout : conflits de fusion, relectures croisées, surprises. À droite, trois flux
# se dessinent ; les cases isolées en dehors des blocs sont les vrais besoins de coordination. Même effectif, même
# travail, mais une architecture découpée par domaine rend la seconde image possible (chapitres 11 et 14).
#
# > **Intuition.** Dix musiciens peuvent jouer ensemble s'ils ont une partition, ou en trois formations sur trois scènes.
# > Dix musiciens qui improvisent sur la même scène ne font plus de musique.
#
# ## 5. Deuxième signal : l'ignorance pluraliste
#
# En réunion, l'architecte propose un appel direct à la banque depuis le site. Six personnes sur dix trouvent l'idée
# mauvaise. Personne ne dit rien, car chacun pense : « ils ont l'air d'accord, quelque chose m'échappe. » C'est
# l'**ignorance pluraliste** : tout le monde rejette en privé ce que tout le monde approuve en public. Andersen en a fait
# un conte, *Les Habits neufs de l'empereur*.
#
# Simulons-la. Chacun parle à son tour. Celui qui doute ose le dire avec 60 % de chances si personne n'a encore
# approuvé, et cette audace fond à chaque approbation entendue. En comparaison : chacun **écrit** son avis avant que
# quiconque ne parle.

# %%
sizes = np.arange(2, 21)
turn = np.array([c24.silence(k, np.random.default_rng(k)) for k in sizes])
written = np.array([c24.silence(k, np.random.default_rng(k), written=True) for k in sizes])
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
for k, (ax, key) in enumerate(zip(axes, ("pi", "pi2"))):
    ax.plot(sizes, 100 * turn[:, k], color=BLUE, marker="o")
    ax.plot(sizes, 100 * written[:, k], color=GREEN, marker="o")
    ax.set(xlabel=t("c24_pi_x"), ylabel="%", ylim=(0, 72), xticks=range(2, 21, 3))
    title(ax, t(f"c24_{key}_title"), t(f"c24_{key}_sub"))
axes[0].text(12, 23, t("c24_pi_turn"), color=BLUE)
axes[0].text(12, 63, t("c24_pi_written"), color=GREEN)
axes[1].text(12, 39, t("c24_pi_turn"), color=BLUE)
axes[1].text(10, 4, t("c24_pi_written"), color=GREEN)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, l'intuition du livre se confirme : plus le groupe est grand, moins chacun ose. À droite, une
# nuance : le risque d'un silence *total* ne grandit pas avec la taille, dans ce modèle, car il y a aussi plus de
# sceptiques. Mais il reste bloqué vers 36 %, alors qu'il devrait s'effondrer. **La taille n'est donc pas la seule
# coupable : l'ordre de parole l'est aussi.** Et cela, on peut le changer dès demain :
#
# - faire écrire les avis avant le tour de table ;
# - donner la parole à la personne la plus silencieuse, ou la plus jeune, en premier ;
# - demander « qu'est-ce qui pourrait faire échouer cette idée ? » plutôt que « tout le monde est d'accord ? » ;
# - remercier celui qui objecte, *même quand il a tort*.
#
# ## 6. Troisième signal : la responsabilité diluée
#
# Une voiture en panne sur une route de campagne : le premier passant s'arrête. La même sur une autoroute : des milliers de
# voitures passent, chacune persuadée qu'une autre a appelé. Chez Backbeat, l'autoroute s'appelle « canal d'alerte », et
# trente personnes y lisent *file des reversements bloquée*.
#
# Seul, un développeur réagit avec 90 % de chances. À $n$, sa probabilité est divisée par $n$ (forte dilution) ou baisse
# moins vite (dilution modérée).

# %%
sizes = np.arange(1, 31)
fig, ax = plt.subplots(figsize=(8.8, 4))
for values, color, key, xy in ((c24.nobody_acts(sizes), RED, "strong", (13, 42.5)),
                               (c24.nobody_acts(sizes, dilution=0.6), AMBER, "mild", (3.4, 15.6)),
                               (np.full(30, 0.1), GREEN, "owner", (21, 11.5))):
    ax.plot(sizes, 100 * values, color=color, marker="o", ms=4)
    ax.text(*xy, t("c24_dr_" + key), color=color)
ax.set(xlabel=t("c24_dr_x"), ylabel="%", ylim=(0, 50), xlim=(0.5, 30.5))
title(ax, t("c24_dr_title"), t("c24_dr_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Avec une forte dilution, prévenir dix personnes au lieu d'une fait passer le risque d'oubli de 10 % à près de
# 40 %. Avec une dilution modérée, le nombre finit par l'emporter : au-delà d'une dizaine de destinataires, il y a presque
# toujours quelqu'un. **Tout dépend donc de l'ampleur du « quelqu'un d'autre s'en charge »**, que l'on ne connaît pas à l'avance.
# Un responsable nommé supprime cette inconnue. S'il faut descendre sous 10 %, on nomme un suppléant : 1 % si les deux
# sont indépendants.
#
# | Signal | Ce que l'on observe | Ce que l'architecte peut faire |
# |---|---|---|
# | Perte de processus | conflits de fusion, relectures qui traînent | découper le travail, donc le code |
# | Ignorance pluraliste | réunions unanimes, critiques dans le couloir | avis écrits, objections remerciées |
# | Responsabilité diluée | « je croyais que tu t'en occupais » | un nom par composant, par alerte, par tâche |
#
# ## 7. Listes de contrôle
#
# Les pilotes, même chevronnés, suivent une liste avant chaque décollage. Atul Gawande a popularisé la méthode en
# chirurgie avec *The Checklist Manifesto*. Le point commun : des experts, qui savent parfaitement quoi faire, et qui
# **oublient** une fois sur cent.
#
# Encore faut-il une vraie liste de contrôle. Comparez :

# %%
c24.draw_lists()

# %% [markdown]
# À gauche, chaque étape dépend de la précédente : c'est une **procédure**. Cocher des cases n'y ajoute rien ; il vaut mieux
# l'automatiser. À droite, les points sont indépendants, faciles à oublier, et lourds de conséquences : c'est une **liste
# de contrôle**.
#
# Le livre en recommande trois : **code terminé** (ce que « fini » veut dire), **tests** (cas limites souvent oubliés),
# **mise en production** (configuration, bibliothèques, migrations). Chaque incident y ajoute un point.
#
# Et c'est ainsi que les listes meurent : à force d'ajouts, plus personne ne les lit. Modélisons cette tension. Chaque point
# supplémentaire rattrape un oubli possible, mais **dilue l'attention** portée à tous les autres.

# %%
lengths = np.arange(0, 36)
fig, ax = plt.subplots(figsize=(8.8, 4.2))
for automated, color, key, xy in ((0, BLUE, "manual", (17.5, 1.62)), (5, GREEN, "auto", (17.5, 0.95))):
    risk = np.array([c24.residual_risk(k, automated) for k in lengths])
    ax.plot(lengths, risk, color=color)
    ax.scatter([risk.argmin()], [risk.min()], marker="D", s=80, color=color, zorder=4)
    ax.text(*xy, t("c24_len_" + key), color=color, ha="right")
    print(t("c24_len_" + key), int(risk.argmin()), round(float(risk.min()), 2))
ax.set(xlabel=t("c24_len_x"), ylabel=t("c24_len_y"), ylim=(0, 2.7), xlim=(0, 35))
title(ax, t("c24_len_title"), t("c24_len_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Une dizaine de points réduit les oublis de plus de moitié. À trente, la liste ne protège presque plus. La
# courbe verte montre le meilleur levier : **confier à la machine tout ce qu'elle peut vérifier** baisse le risque à toutes
# les longueurs. (Les chiffres sont inventés ; un outil imparfait donnerait un gain plus faible.)
#
# Un exemple réel. Trois points d'une liste « code terminé », vérifiés en quelques lignes d'analyse de code :

# %%
print(c24.SAMPLE)
for line, rule in c24.code_problems(c24.SAMPLE):
    print(t("c24_cp", n=line, what=t("c24_cp_" + rule)))

# %% [markdown]
# Ces trois points quittent la liste : ils n'ont plus besoin de l'attention de personne. Restent ceux qui demandent un
# jugement : « le message d'erreur est-il compréhensible par un spectateur ? »
#
# **Et si l'équipe coche sans lire ?** Trois leviers, du meilleur au dernier recours : écrire la liste *avec* elle ;
# expliquer quel incident a motivé chaque point ; faire de temps en temps une vérification au hasard, car on agit
# mieux quand on se sait observé (l'**effet Hawthorne**). Ce dernier levier est à manier avec prudence : l'ampleur réelle
# de l'effet est discutée par les chercheurs, et une surveillance trop visible détruit la confiance.
#
# **Une nuance de taille.** Les listes chirurgicales ont montré des effets spectaculaires dans les hôpitaux qui se les
# étaient appropriées, et bien plus modestes là où elles ont été imposées d'en haut. La liste n'est qu'un support : c'est
# l'adhésion qui protège.
#
# > **À retenir.** Les liens croissent comme $n^2$ : une équipe a un sommet de production, puis redescend. Un renfort aide
# > s'il arrive tôt et sur un travail séparé. Surveillez trois signaux : perte de processus, ignorance pluraliste,
# > responsabilité diluée. Une bonne liste de contrôle est courte, sans ordre imposé, écrite avec l'équipe, et perd ses
# > points au profit de la machine dès que possible.
#
# **Suite :** [exercices](24_exercises.ipynb), puis [chapitre 25, négocier et entraîner](../25_negotiation_and_leadership/README.md).
