# %% [markdown]
# # Chapitre 21 - Cours 1 : décider, et faire vivre la décision
#
# [English version](../../en/21_architectural_decisions/21_lecture_1_deciding.ipynb)
#
# Un architecte est attendu sur ses décisions. Bien décider ne suffit pourtant pas. Une décision peut arriver trop
# tard, être rediscutée sans fin, ou se perdre dans une boîte aux lettres. Ce cours étudie ces trois pannes, avec de
# petits modèles pour en mesurer le coût. Le [cours 2](21_lecture_2_decision_records.ipynb) construit l'outil qui les évite :
# le registre des décisions.
#
# Plan :
# 1. Trois pièges qui s'enchaînent
# 2. Se couvrir, ou le dernier moment raisonnable
# 3. Le jour sans fin, ou l'importance du pourquoi
# 4. L'architecture par e-mail
# 5. Quelles décisions sont vraiment d'architecture ?
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 21. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch21_decisions as c21
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, label_line, GREEN, BLUE, AMBER, RED, BG, INK, INK2, NEUTRAL, SEQ
set_style()

# %% [markdown]
# ## 1. Trois pièges qui s'enchaînent
#
# Un **antipattern** est une façon de faire qui semble bonne au départ et qui finit mal, de façon répétée. Le livre en
# décrit trois autour des décisions. Leur particularité : on tombe dans le deuxième *parce que* l'on est sorti du premier.

# %%
d = Diagram(12.4, 4.6, title=t("c21_anti_title"), subtitle=t("c21_anti_sub"))
previous = None
for i in range(3):
    x = 2.1 + 4.1 * i
    trap = d.box(x, 3.6, t(f"c21_anti_{i}"), w=3.5, h=1.1, kind="danger")
    cure = d.box(x, 1.2, t(f"c21_anti_c{i}"), w=2.9, h=1.3, kind="primary")
    d.arrow(trap, cure)
    if previous:
        d.arrow(previous, trap, src="right", dst="left")
    previous = cure
d.show()

# %% [markdown]
# Tant que l'on ne décide pas, personne ne conteste. Dès que l'on décide, on demande « pourquoi ? ». Et quand le pourquoi
# est enfin écrit, encore faut-il que les gens sachent où le lire.
#
# ## 2. Se couvrir, ou le dernier moment raisonnable
#
# Le premier piège s'appelle *Covering Your Assets*, « se couvrir » : par peur de se tromper, on repousse la
# décision. À l'opposé, décider dès le premier jour, c'est décider sans rien savoir. Entre les deux, il existe un **dernier
# moment raisonnable** : assez tard pour avoir appris, assez tôt pour ne bloquer personne.
#
# **Un petit modèle.** Backbeat hésite entre deux options. L'une est meilleure, mais on ne sait pas laquelle ; l'écart
# entre elles est de l'ordre de 200 k€. Chaque semaine d'étude apporte une mesure, très imprécise, de cet écart. On
# choisira l'option qui paraît la meilleure. Deux quantités s'opposent :
#
# - le **risque**, c'est-à-dire la perte moyenne due à un mauvais choix. Il baisse avec le temps, vite puis lentement ;
# - le **coût de l'attente**, 4 k€ par semaine : du travail bloqué, ou refait.

# %%
weeks = np.linspace(0, 24, 241)
risk, wait, total = c21.expected_regret(weeks), 4 * weeks, c21.total_cost(weeks)
low, cross = c21.best_week(), c21.crossing_week()
fig, ax = plt.subplots(figsize=(9.6, 4.8))
for y, color, key, ls in ((risk, RED, "risk", "-"), (wait, BLUE, "wait", "-"), (total, INK2, "sum", "--")):
    ax.plot(weeks, y, color=color, ls=ls)
    label_line(ax, weeks[-1], y[-1], t(f"c21_lrm_{key}"), color=color)
for w, y, key, dy in ((low, c21.total_cost(low), "min", 24), (cross, 4 * cross, "cross", -44)):
    ax.scatter([w], [y], s=80, color=AMBER, zorder=5)
    ax.annotate(t(f"c21_lrm_{key}", w=fmt(w, 1)), (w, y), xytext=(6, dy), textcoords="offset points", color=AMBER, fontsize=9.5)
ax.set_xlim(0, 29)
ax.set_ylim(0, 115)
ax.set_xlabel(t("c21_lrm_x"))
ax.set_ylabel(t("c21_lrm_y"))
title(ax, t("c21_lrm_title"), t("c21_lrm_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Le livre place le bon moment au **croisement** des deux courbes, ici vers 6,8 semaines. Notre modèle
# montre une nuance : le total le plus bas arrive un peu plus tôt, à 3,8 semaines. En ce point, une semaine de plus rapporte
# exactement ce qu'elle coûte. Le croisement reste un bon repère, facile à expliquer, et l'erreur est faible : 55 k€ au lieu de
# 52. L'essentiel est ailleurs : **décider tout de suite coûte 80 k€, attendre vingt semaines en coûte 94**. Les deux
# excès se valent.
#
# Le nombre de semaines n'a rien d'universel. Il dépend de ce que l'on risque et du prix de l'attente.

# %%
stakes, delays = [25, 50, 100, 200, 400, 800], [1, 2, 4, 8, 16]
m = np.array([[c21.best_week(stakes=s, delay=c) for s in stakes] for c in delays])
fig, ax = plt.subplots(figsize=(8.6, 4.4))
ax.imshow(np.sqrt(m), cmap=SEQ, vmin=0, vmax=7, aspect="auto", origin="lower")
for (i, j), v in np.ndenumerate(m):
    ax.text(j, i, fmt(v, 1), ha="center", va="center", color=BG if v > 9 else INK)
ax.set_xticks(range(len(stakes)), stakes)
ax.set_yticks(range(len(delays)), delays)
ax.set_xlabel(t("c21_heat_x"))
ax.set_ylabel(t("c21_heat_y"))
ax.grid(False)
ax.spines[:].set_visible(False)
ax.tick_params(length=0)
title(ax, t("c21_heat_title"), t("c21_heat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** En bas à droite, l'enjeu est lourd et l'attente ne gêne personne : on peut étudier des mois. En haut à gauche,
# hésiter coûte plus cher que se tromper : on décide dans la journée. Entre 25 et 800 k€ d'enjeu, pour un même coût d'attente
# de 4 k€, le délai passe d'une journée à trois mois.
#
# > **Deux leviers, pas un seul.** On peut attendre, mais on peut aussi **réduire l'enjeu** (rendre la décision réversible :
# > une interface devant la base de données) ou **apprendre plus vite** (un prototype, l'avis de l'équipe qui codera). Ces deux
# > leviers déplacent la courbe rouge au lieu de la subir. L'exercice B4 chiffre un prototype.
#
# Travailler avec les équipes n'est pas une politesse : elles savent des choses que l'architecte ignore. Exemple chez
# Backbeat : « chaque service gardera une copie du catalogue en mémoire ». Belle idée, jusqu'à ce que l'équipe Billets signale
# que ses vingt instances n'ont que 256 Mo chacune. Dite le deuxième jour, la remarque change une phrase ; dite au bout de
# trois mois, elle change le code.
#
# ## 3. Le jour sans fin, ou l'importance du pourquoi
#
# Dans le film *Un jour sans fin* (*Groundhog Day*, 1993), le héros revit la même journée. En architecture, c'est la même
# **réunion** qui revient : personne ne sait plus pourquoi la décision a été prise, donc on la rediscute.
#
# **Un petit modèle.** Backbeat prend une décision par mois. Chaque mois, chaque décision a 5 % de chances d'être remise en
# question sur le plan technique, et 3 % sur le plan métier (« pourquoi payons-nous cela ? »). Si la réponse est écrite,
# il faut une demi-heure pour la lire. Sinon, il faut une réunion de six personnes pendant une heure et demie. Écrire une
# décision prend trois heures.

# %%
months = np.arange(1, 37)
fig, ax = plt.subplots(figsize=(9.6, 4.4))
for written, key, color in (((), "none", RED), (("technical",), "tech", AMBER), (("technical", "business"), "both", GREEN)):
    hours = c21.groundhog(written)
    ax.plot(months, hours, color=color)
    label_line(ax, 36, hours[-1], f"{t(f'c21_ground_{key}')} ({fmt(hours[-1], 0)})", color=color)
ax.set_xlim(0, 50)
ax.set_xticks(range(0, 37, 6))
ax.set_xlabel(t("c21_ground_x"))
ax.set_ylabel(t("c21_ground_y"))
title(ax, t("c21_ground_title"), t("c21_ground_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Au début, écrire coûte *plus* : la courbe rouge est en dessous pendant les premiers mois. C'est pourquoi la
# pratique est si souvent abandonnée. Puis les questions s'accumulent avec le nombre de décisions. Au bout de trois ans :
# 484 heures sans rien écrire, 307 avec la seule raison technique, 135 avec les deux raisons.
#
# Le modèle est prudent : il ne compte pas le cas le plus cher, celui où l'on **annule** une décision parce que l'on ignorait
# sa raison d'être. Il est aussi un peu optimiste : il suppose que l'on trouve et que l'on croit ce qui est écrit.
#
# ### Deux raisons, pas une seule
#
# Une raison technique ne suffit pas. « Les services seront découplés » ne dit pas pourquoi l'entreprise devrait payer.

# %%
d = Diagram(11, 5.6, title=t("c21_why_title"), subtitle=t("c21_why_sub"))
previous = None
for i, kind in enumerate(("neutral", "blue", "blue", "primary", "dark")):
    box = d.box(4.6, 0.55 + 1.1 * i, t(f"c21_why_{i}"), w=6.6, h=0.7, kind=kind, bold=i == 4)
    if previous:
        d.arrow(previous, box)
    previous = box
for key, y in (("l0", 0.55), ("l1", 2.2), ("l2", 4.4)):
    d.text(8.3, y, t(f"c21_why_{key}"), ha="left", fontsize=10.5, fontweight="bold")
d.show()

# %% [markdown]
# On remonte marche après marche jusqu'à une valeur que l'entreprise reconnaît. Quatre reviennent sans cesse :
#
# | Valeur métier | Exemple chez Backbeat |
# |---|---|
# | Le coût | la grille en mémoire n'est louée que les jours d'ouverture |
# | Le délai de mise sur le marché | une salle ouverte en deux jours au lieu de trois semaines |
# | La satisfaction des clients | la page de placement ne se bloque plus |
# | Le positionnement | être le seul à garantir une ouverture de festival sans panne |
#
# **Choisir la bonne valeur pour le bon public.** Un argument d'économie laisse froide une direction qui se bat pour ouvrir
# avant un concurrent. Et si aucune marche ne mène à une valeur métier, la conclusion n'est pas « il faut mieux argumenter »
# mais : **faut-il vraiment prendre cette décision ?**
#
# ## 4. L'architecture par e-mail
#
# Troisième piège : la décision est prise, justifiée... et envoyée dans un e-mail. L'e-mail est un excellent moyen de
# **prévenir** et un très mauvais moyen de **conserver**.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.6))
for ax, register, key in zip(axes, (False, True), ("a", "b")):
    d = Diagram(6.6, 4.5, title=t(f"c21_mail_{key}"), ax=ax)
    d.ax.title.set_fontsize(11)
    c21.draw_mail(d, register)
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# À gauche, le texte est copié dans chaque boîte. Quand la décision change, une personne garde l'ancienne version, une autre
# reçoit la nouvelle, et celle qui vient d'arriver n'a rien. À droite, l'e-mail ne contient qu'un **lien** : tout le monde lit
# le même document, toujours à jour.
#
# Simulons 40 personnes pendant deux ans. Huit sur dix lisent un e-mail d'annonce. Chaque mois, 3 % des personnes sont
# remplacées et 10 % recherchent la décision : dans leur boîte (où elles trouvent l'un des e-mails, au hasard) ou dans le
# registre. Au mois 10, la décision est remplacée.

# %%
fig, ax = plt.subplots(figsize=(9.6, 4.3))
x = np.arange(24)
for register, key, color in ((True, "reg", GREEN), (False, "mail", RED)):
    y = 100 * c21.spread(register)
    ax.plot(x, y, color=color, marker="o", ms=4)
    label_line(ax, x[-1], y[-1], f"{t(f'c21_spread_{key}')} ({fmt(y[-1], 0)})", color=color, dx=8)
ax.axvline(10, color=NEUTRAL[400], ls="--", lw=1.2)
ax.text(10.2, 97, t("c21_spread_change"), color=INK2, fontsize=9, va="top")
ax.set_xlim(-0.5, 31)
ax.set_ylim(40, 100)
ax.set_xticks(range(0, 25, 4))
ax.set_xlabel(t("c21_ground_x"))
ax.set_ylabel(t("c21_spread_y"))
title(ax, t("c21_spread_title"), t("c21_spread_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Les dix premiers mois, les deux méthodes se ressemblent : c'est ce qui rend le piège discret. Après le
# changement, la courbe rouge s'enfonce jusqu'à 52 %, car des gens de bonne foi retrouvent **le vieil e-mail**. Avec un registre,
# on reste autour de 79 %. Pas 100 % : un registre que personne ne consulte ne prévient personne. Il faut encore rendre la
# lecture naturelle (un lien depuis le code, une vérification automatique).
#
# **Rédiger l'annonce.** Trois éléments suffisent : le sujet, pourquoi cela concerne le destinataire, et le lien.
#
# > *Bonjour Tom, une décision vient de changer la façon dont l'application mobile reçoit le catalogue, et elle touche ton
# > équipe. Tout est ici : [lien]. Dis-moi avant jeudi si quelque chose te bloque.*
#
# Le contenu de la décision n'y figure **pas**, volontairement. Et si l'on n'arrive pas à écrire « elle touche ton équipe
# parce que... », c'est que cette personne n'a pas besoin du message.
#
# ## 5. Quelles décisions sont vraiment d'architecture ?
#
# On entend souvent : « choisir un produit est une décision technique, pas une décision d'architecture ». C'est faux dès que
# le produit porte une caractéristique importante. Michael Nygard propose un test : une décision est **significative pour
# l'architecture** si elle touche au moins un de ces cinq facteurs.
#
# | Facteur | Question | Exemple |
# |---|---|---|
# | Structure | change-t-elle la forme du système ? | partager du code entre deux services |
# | Caractéristiques | change-t-elle une qualité qui compte ? | un protocole plus rapide, si la vitesse compte |
# | Dépendances | crée-t-elle ou retire-t-elle un lien ? | appeler Paiements depuis un nouveau service |
# | Interfaces | change-t-elle la façon de se parler ? | politique de retrait d'un champ d'API |
# | Techniques de construction | change-t-elle la façon de bâtir et de livrer ? | un essai de charge obligatoire |

# %%
names = list(c21.DECISIONS)
fig, ax = plt.subplots(figsize=(10.6, 5))
for i, name in enumerate(names):
    for j, factor in enumerate(c21.FACTORS):
        hit = factor in c21.DECISIONS[name]
        ax.scatter(j, i, s=190, color=GREEN if hit else BG, edgecolors=GREEN if hit else NEUTRAL[300], lw=1.4, zorder=3)
ax.axhline(6.5, color=NEUTRAL[400], ls="--", lw=1.2)
ax.set_yticks(range(len(names)), [t(f"c21_d_{n}") for n in names])
ax.set_xticks(range(5), [t(f"c21_f_{f}") for f in c21.FACTORS])
ax.set_xlim(-0.5, 4.5)
ax.set_ylim(len(names) - 0.4, -0.6)
ax.tick_params(length=0)
ax.spines[:].set_visible(False)
title(ax, t("c21_sig_title"), t("c21_sig_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Le contexte peut tout renverser.** « Changer de bibliothèque JSON » n'a ici aucun point. Mais si Backbeat traitait un
# million de messages par minute, cette bibliothèque toucherait la performance, donc une caractéristique qui compte. Même
# choix, autre contexte, autre réponse.
#
# **Avantage du test** : il évite deux excès, l'architecte qui choisit la couleur des boutons et celui qui laisse passer un
# contrat d'API. **Limite** : il dit *si* la décision mérite l'attention de l'architecte, pas *combien*. Pour cela, on revient à
# l'enjeu et à la réversibilité (partie 2).
#
# > **À retenir.** Une bonne décision est prise **au bon moment** (quand attendre coûte plus que ce que l'on apprend),
# > **justifiée deux fois** (technique et métier), **rangée à un seul endroit** et annoncée par un lien à ceux qu'elle touche.
# > Une décision est d'architecture quand elle touche la structure, une caractéristique, une dépendance, une interface ou la
# > façon de construire.
#
# **Suite :** [cours 2, le registre des décisions](21_lecture_2_decision_records.ipynb).
