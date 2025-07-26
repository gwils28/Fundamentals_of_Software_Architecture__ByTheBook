# %% [markdown]
# # Chapitre 5 - Cours 2 : scalabilité, élasticité et priorités
#
# [English version](../../en/05_identifying_characteristics/05_lecture_2_elasticity_and_priorities.ipynb)
#
# Le [cours 1](05_lecture_1_from_business_words.ipynb) a appris à trouver des candidates. Il en trouve toujours
# trop. Ce cours commence par séparer deux caractéristiques que l'on confond sans cesse, parce que Backbeat vit de
# l'une et croit parler de l'autre. Puis il s'attaque à la question qui fâche : **lesquelles abandonner ?**
#
# Plan :
# 1. Scalabilité et élasticité : la quantité et la vitesse
# 2. L'expérience : la même arrivée, deux montées
# 3. Cinq façons d'encaisser une ouverture
# 4. Pourquoi une longue liste coûte cher
# 5. Choisir ensemble : une page et trois voix
# 6. Architecture ou conception ?
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 5. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch05_identifying as c5
from archkit.backbeat import sale_opening
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, suptitle, GREEN, BLUE, AMBER, RED, GRAY, INK, INK2, BG, DIV, PRIMARY, SECONDARY
set_style()

# %% [markdown]
# ## 1. Scalabilité et élasticité : la quantité et la vitesse
#
# - **Scalabilité** : la capacité de servir *beaucoup* d'utilisateurs sans dégradation sérieuse. La question est
#   « **combien ?** ».
# - **Élasticité** : la capacité d'absorber une hausse *soudaine*. La question est « **en combien de temps ?** ».
#
# > **Intuition.** Un restaurant qui passe de 20 à 200 couverts en trois ans est scalable : il a déménagé, embauché,
# > réorganisé sa cuisine. Un car de 180 touristes qui se gare devant la porte sans prévenir teste son élasticité.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
months = np.arange(37)
axes[0].plot(months, 40 * 15 ** (months / 36), color=GREEN)
axes[0].set_xlabel(t("c5_months"))
axes[0].set_ylabel(t("c5_rps"))
minutes = np.linspace(-20, 40, 1200)
axes[1].plot(minutes, sale_opening(40, 600, opens_at=0)(minutes * 60), color=AMBER)
axes[1].set_xlabel(t("c5_minutes"))
for i, ax in enumerate(axes):
    ax.set_ylim(0, 660)
    title(ax, t(f"c5_two_t{i}"), t(f"c5_two_s{i}"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Les deux courbes vont de 40 à 600 requêtes par seconde. À gauche, on a trois ans pour acheter des machines, revoir
# une requête, découper une table. À droite, on a quelques secondes. **Le même chiffre dans le cahier des charges
# (« 600 requêtes par seconde ») recouvre deux problèmes d'architecture différents.**
#
# Les deux sont indépendants :
#
# | | Peu élastique | Élastique |
# |---|---|---|
# | **Peu scalable** | outil interne d'une salle | petit site qui double vite mais bute sur sa base unique |
# | **Scalable** | réservation d'hôtels : beaucoup de monde, saisons prévisibles | billetterie de concerts |
#
# ## 2. L'expérience : la même arrivée, deux montées
#
# Prenons un groupe de machines identiques, 50 requêtes par seconde chacune, et un automate qui en ajoute quand la
# charge monte. Il vise des machines occupées à 70 %. Une machine commandée met **2 minutes** à démarrer. Un
# visiteur qui devrait attendre plus de 10 secondes s'en va : sa requête est perdue. Tous ces nombres sont inventés,
# mais plausibles.

# %%
slow, fast = c5.scale(c5.ramp(40, 600, 7200)), c5.scale(c5.ramp(40, 600, 60))
heads = [t("c5_auto_slow"), t("c5_auto_fast", p=fmt(c5.lost_after_ramp(60, 120), 0, pct=True))]
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
for ax, run, head in zip(axes, (slow, fast), heads):
    x = (np.arange(len(run.load)) - 300) / 60
    ax.fill_between(x, run.capacity, run.load, where=run.load > run.capacity, color=RED, alpha=0.25, lw=0)
    ax.plot(x, run.capacity, color=BLUE, drawstyle="steps-post", label=t("c5_capacity"))
    ax.plot(x, run.load, color=AMBER, label=t("c5_load"))
    ax.set_xlabel(t("c5_minutes"))
    title(ax, head, t("c5_auto_sub"))
axes[0].set_ylabel(t("c5_rps"))
axes[0].legend(loc="upper left")
fig.tight_layout()
plt.show()
print(fmt(fast.lost.sum(), 0), "|", fmt(slow.lost.sum(), 0))

# %% [markdown]
# **Lecture.** À gauche, les marches bleues restent au-dessus de la charge : l'automate a le temps. À droite, il réagit
# aussi vite, mais les machines arrivent après la foule ; la zone rouge est ce que le système n'a pas pu servir, soit
# environ 56 000 requêtes perdues. Notez aussi que l'automate dépasse les 600 : il garde une marge, qui se paie.
#
# Ce système est donc **scalable sans être élastique**. Tout se joue entre deux durées : celle de la montée, et celle
# de la réaction.

# %%
rises, boots = [10, 60, 120, 300, 600, 1800, 3600], [480, 240, 120, 60, 30, 0]
lost = np.array([[100 * c5.lost_after_ramp(r, b) for r in rises] for b in boots])


def duration(s):
    return t("c5_sec", n=s) if s < 60 else t("c5_min", n=s // 60)


fig, ax = plt.subplots(figsize=(9, 4.6))
ax.imshow(lost, cmap=c5.LOSS_MAP, vmin=0, vmax=36, aspect="auto")
for (i, j), v in np.ndenumerate(lost):
    ax.text(j, i, fmt(v, 0) if v >= 0.05 else "0", ha="center", va="center", color=BG if v > 25 else INK, fontsize=10)
ax.set_xticks(range(len(rises)), [duration(r) for r in rises])
ax.set_yticks(range(len(boots)), [duration(b) for b in boots])
ax.set_xlabel(t("c5_heat_x"))
ax.set_ylabel(t("c5_heat_y"))
ax.grid(False)
title(ax, t("c5_heat_title"), t("c5_heat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** En bas à droite, tout va bien : la montée est plus lente que la réaction. En haut à gauche, un tiers des
# requêtes disparaît. La frontière suit la diagonale : **ce n'est pas la hauteur du pic qui rend un système fragile,
# c'est le rapport entre la vitesse de la foule et la vitesse de la réaction.**
#
# Deux leviers en découlent : réagir plus vite (démarrer en 30 secondes plutôt qu'en 2 minutes), ou étaler la montée.
# Le modèle ignore la base de données, qui ne se duplique pas en deux minutes : dans la réalité, elle est souvent le
# vrai plafond (nous y revenons au [chapitre 7](../07_scope_of_characteristics/README.md)).
#
# ## 3. Cinq façons d'encaisser une ouverture
#
# L'ouverture de Backbeat a un avantage immense : **on connaît son heure**. Comparons cinq stratégies sur une journée
# complète, avec une ouverture à midi. La *salle d'attente* fait patienter les visiteurs en trop sur une page légère au
# lieu de les perdre. La *montée planifiée* démarre les machines un quart d'heure avant.

# %%
runs = c5.strategies(c5.opening_day())
values = [[100 * r.lost_share for r in runs.values()], [r.worst_wait for r in runs.values()],
          [r.machine_hours for r in runs.values()]]
colors = [GRAY, BLUE, GREEN, AMBER, RED]
fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.3), sharey=True)
for i, (ax, v) in enumerate(zip(axes, values)):
    ax.barh(range(5), v, color=colors, height=0.62)
    for y, x in enumerate(v):
        ax.text(x + max(v) * 0.02, y, fmt(x, 1 if i == 0 else 0), va="center", fontweight="bold")
    ax.set_xlim(0, max(v) * 1.18)
    ax.set_title(t(f"c5_str_t{i}"), fontsize=10.5)
    ax.grid(axis="y", visible=False)
axes[0].set_yticks(range(5), [t(f"c5_str_{k}") for k in runs])
axes[0].invert_yaxis()
suptitle(fig, t("c5_str_title"), t("c5_str_sub"))
fig.tight_layout(rect=(0, 0, 1, 0.9))
plt.show()

# %% [markdown]
# | Stratégie | Avantage | Inconvénient | À choisir si |
# |---|---|---|---|
# | 2 machines fixes | rien à régler | perd le plus de monde | trafic plat |
# | Automate seul | suit les hausses lentes | arrive trop tard à l'ouverture | trafic variable sans rafale |
# | Automate et montée planifiée | aucune perte, coût proche du minimum | suppose que l'heure et l'ampleur sont connues | rafales prévues |
# | Automate et salle d'attente | aucune perte, même si l'on s'est trompé d'ampleur | jusqu'à 8 minutes d'attente, une pièce de plus | rafales imprévues, stock limité |
# | 12 machines fixes | simple, toujours prêt | près de 6 fois plus cher | rafales incessantes, ou calcul très bon marché |
#
# **Attention à la première colonne.** Une perte de 1,3 % paraît modeste ; elle est concentrée sur les minutes qui
# suivent l'ouverture, c'est-à-dire sur le chiffre d'affaires de la journée. Une moyenne sur 24 heures cache le seul
# moment qui compte (chapitre 6).
#
# Backbeat combinera la montée planifiée (le cas normal) et la salle d'attente (le filet de sécurité). Remarquez
# que la solution ne vient pas de l'automate, mais d'une connaissance du **métier** : l'heure de l'ouverture.
#
# ## 4. Pourquoi une longue liste coûte cher
#
# Présentez à un comité une liste de vingt caractéristiques et demandez lesquelles il veut. La réponse sera toujours
# « toutes ». Or une caractéristique ne s'ajoute pas comme un ingrédient dans un panier : elle agit sur les autres.
# Chiffrer les échanges renforce la sécurité et ralentit les réponses ; exiger une double validation aide l'audit et
# freine les livraisons.

# %%
m = c5.tension_matrix()
n = len(m)
fig, ax = plt.subplots(figsize=(8.2, 6.4))
shown = np.ma.masked_where(np.triu(np.ones_like(m, bool)), m)
ax.imshow(shown, cmap=DIV, vmin=-1.9, vmax=1.9)
for i in range(n):
    for j in range(i):
        if m[i, j]:
            ax.text(j, i, "+" if m[i, j] > 0 else "−", ha="center", va="center", fontsize=14, color=INK)
names = [c5.cname(c) for c in c5.TENSION_CHARS]
ax.set_xticks(range(n - 1), names[:-1], rotation=40, ha="right")
ax.set_yticks(range(1, n), names[1:])
ax.set_ylim(n - 0.5, 0.5)
ax.set_xlim(-0.5, n - 1.5)
ax.grid(False)
ax.tick_params(length=0)
ax.spines[:].set_visible(False)
title(ax, t("c5_ten_title"), t("c5_ten_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# La dernière ligne est la plus parlante : la **simplicité** souffre de presque tout, et n'est aidée que par la
# testabilité et la déployabilité. Chaque qualité ajoutée se paie d'abord en simplicité.
#
# Combien de tensions faut-il arbitrer quand la liste s'allonge ? Avec $k$ caractéristiques, il y a $k(k-1)/2$ paires,
# donc le nombre de tensions augmente à peu près comme le **carré** de $k$. Vérifions en comptant toutes les listes
# possibles.

# %%
sizes = c5.tensions_by_size()
k = np.array(list(sizes))
low, mean, high = (np.array([f(v) for v in sizes.values()]) for f in (min, np.mean, max))
ours = c5.count_tensions(c5.DRIVING)
fig, ax = plt.subplots(figsize=(8.6, 4.5))
ax.fill_between(k, low, high, color=SECONDARY[200], alpha=0.6, lw=0)
ax.plot(k, mean, color=AMBER, marker="o")
ax.text(9.1, 9.6, t("c5_cnt_mean"), color=SECONDARY[700])
ax.scatter([7], [ours], s=110, color=GREEN, zorder=5)
ax.annotate(t("c5_cnt_us") + f" ({ours})", (7, ours), xytext=(7.6, 1.2), color=PRIMARY[700],
            arrowprops=dict(arrowstyle="-", color=GREEN))
ax.set_xticks(k)
ax.set_xlabel(t("c5_cnt_x"))
ax.set_ylabel(t("c5_cnt_y"))
title(ax, t("c5_cnt_title"), t("c5_cnt_sub"))
fig.tight_layout()
plt.show()
print(" ".join(f"{a}:{fmt(b, 1)}" for a, b in zip(k, mean)))

# %% [markdown]
# **Lecture.** Trois caractéristiques posent en moyenne moins d'un arbitrage ; sept en posent plus de six ; onze,
# dix-sept. La bande large dit autre chose d'utile : à longueur égale, **le choix compte autant que le nombre**. Une
# liste de quatre caractéristiques bien assorties peut ne contenir aucune tension.
#
# Vouloir tout satisfaire porte un nom dans le livre : l'architecture *générique*, bonne à tout et donc à rien. Les
# auteurs racontent à ce propos l'histoire du **Vasa**, navire de guerre suédois du XVIIe siècle auquel le roi voulait
# ajouter toujours plus de canons et de ponts. Trop lourd dans les hauts, il chavira lors de sa toute première
# sortie, dans le port de Stockholm. Chaque ajout, pris seul, paraissait raisonnable.
#
# **Et trop peu ?** Une liste trop courte est dangereuse aussi : l'oubli de l'intégrité des données chez un vendeur de
# billets se paie en procès. L'objectif n'est pas la liste minimale, c'est la liste *défendable* : pour chaque ligne,
# quelqu'un sait dire ce qui se passerait sans elle.
#
# ## 5. Choisir ensemble : une page et trois voix
#
# Le livre propose une fiche d'une page. Voici la nôtre, remplie pour l'étape « Réseau » de Backbeat. Sept lignes au
# plus pour les déterminantes ; les implicites restent à part, sauf si elles exigent un effort particulier ; les
# candidates écartées sont **conservées**, pour ne pas refaire le débat dans six mois.

# %%
c5.draw_worksheet()

# %% [markdown]
# D'où viennent les trois lignes ambre ? Classer sept caractéristiques, c'est choisir entre $7! = 5\,040$ ordres
# possibles : la réunion n'en sortira pas. Choisir **trois priorités sans les ordonner**, c'est choisir entre 35
# possibilités, et chacun peut le faire en deux minutes.

# %%
count = c5.tally()
grid = np.array([[c in v for c in count] for v in c5.VOTES.values()], float)
fig, ax = plt.subplots(figsize=(10, 4.1))
for (i, j), v in np.ndenumerate(grid):
    ax.scatter(j, i, s=330, color=AMBER if v and j < 3 else (BLUE if v else "#E6EAE4"))
for j, total in enumerate(count.values()):
    ax.text(j, len(grid) + 0.05, total, ha="center", va="center", fontsize=15, fontweight="bold",
            color=SECONDARY[700] if j < 3 else INK2)
ax.axhline(len(grid) - 0.45, color=GRAY, lw=1)
ax.set_yticks(range(len(grid) + 1), [t(f"c5_vote_{v}") for v in c5.VOTES] + [t("c5_vote_total")])
ax.set_xticks(range(len(count)), [c5.cname(c).replace(" ", "\n", 1) for c in count])
ax.set_ylim(len(grid) + 0.5, -0.6)
ax.set_xlim(-0.6, len(count) - 0.4)
ax.grid(False)
ax.tick_params(length=0)
ax.spines[:].set_visible(False)
title(ax, t("c5_vote_title"), t("c5_vote_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** La disponibilité, l'élasticité et l'intégrité des données se dégagent. Mais regardez aussi ce que le
# total ne dit pas : la déployabilité n'a qu'une voix, celle du produit. Elle reste sur la fiche, hors du trio, et il
# faut **le dire tout haut** à la responsable du produit : les nouveautés iront un peu moins vite, et voici pourquoi.
#
# | | Avantages | Limites |
# |---|---|---|
# | Vote à trois voix | rapide, chacun s'exprime, le désaccord devient visible | le nombre de voix dépend de qui est invité |
# | Classement complet | très précis | interminable, faux sentiment d'exactitude |
# | L'architecte décide seul | immédiat | personne ne défendra la liste |
#
# L'architecte n'est pas un simple scrutateur : si aucune voix ne va à la sécurité alors que la loi l'exige, c'est à
# lui de la remettre sur la table. Un exercice complémentaire, tiré du livre : demander **laquelle on sacrifierait**.
# La question réveille les convictions mieux qu'un vote.
#
# ## 6. Architecture ou conception ?
#
# Dernier filtre. Un besoin réel n'exige pas toujours une structure d'architecture. Les règles propres à chaque salle
# (taxes, plans, contrôle d'accès) peuvent vivre dans le code, avec une classe de base et des variantes, ou dans la
# structure, avec un noyau et des plug-ins.

# %%
d = Diagram(12.5, 5.2, title=t("c5_ad_title"), subtitle=t("c5_ad_sub"))
q0 = d.box(2.2, 4.0, t("c5_ad_q0"), w=2.9, h=1.1, kind="accent")
q1 = d.box(6.3, 4.0, t("c5_ad_q1"), w=2.9, h=1.1, kind="accent")
none = d.box(2.2, 1.1, t("c5_ad_none"), w=2.9, h=1.4)
design = d.box(6.3, 1.1, t("c5_ad_design"), w=3.3, h=1.4, kind="blue")
arch = d.box(10.6, 4.0, t("c5_ad_arch"), w=3.2, h=1.4, kind="primary")
d.arrow(q0, q1, t("c5_yes"))
d.arrow(q1, arch, t("c5_yes"))
d.arrow(q0, none, t("c5_no"), text_offset=(0.4, -0.1))
d.arrow(q1, design, t("c5_no"), text_offset=(0.4, -0.1))
d.show()

# %% [markdown]
# À l'étape « Club », douze salles et deux variantes : la conception suffit. À l'étape « Festival », neuf cents salles et
# des dizaines de matériels de contrôle d'accès : la même exigence devient structurelle. **Une caractéristique peut donc
# entrer dans l'architecture en cours de route**, et la question se repose à chaque changement d'échelle. Elle se
# décide avec les développeurs, qui savent ce que coûte chaque option.
#
# **Alternatives et perspectives.** D'autres approches structurent la même recherche : les *scénarios de qualité*
# (source, stimulus, réponse, mesure) et la méthode ATAM du Software Engineering Institute, plus complètes et plus
# lourdes. Elles conviennent aux systèmes critiques. Pour la plupart des équipes, une page tenue à jour bat un dossier
# de cent pages que personne ne rouvre.
#
# > **À retenir.** La scalabilité répond à « combien ? », l'élasticité à « en combien de temps ? » ; un automate assure la
# > première, pas toujours la seconde, et connaître l'heure du pic vaut mieux que réagir vite. Chaque caractéristique
# > ajoutée tire sur les autres : les tensions augmentent comme le carré de la liste. On garde sept lignes au plus,
# > on choisit trois priorités ensemble, sans les ordonner, et on écrit ce que l'on a écarté.
#
# **Suite :** [exercices](05_exercises.ipynb), puis [chapitre 6, mesurer et gouverner](../06_measuring_and_governing/README.md).
