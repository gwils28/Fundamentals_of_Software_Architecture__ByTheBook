# %% [markdown]
# # Chapitre 22 - Cours 1 : mesurer le risque
#
# [English version](../../en/22_analyzing_risk/22_lecture_1_measuring_risk.ipynb)
#
# Toute architecture contient des risques. Certains se voient en production : une base en panne, une foule trop grande.
# D'autres sont dans la structure : un service dont tout le monde dépend. Les chercher n'est pas du pessimisme. C'est
# choisir **où dépenser** un budget qui ne suffira jamais à tout protéger.
#
# Ce cours construit un instrument de mesure, puis en montre les défauts. Le [cours 2](22_lecture_2_risk_storming.ipynb)
# l'utilise à plusieurs.
#
# Plan :
# 1. La matrice des risques
# 2. Ce que la matrice cache
# 3. L'évaluation d'un système entier
# 4. Montrer moins pour être compris
# 5. La direction : ce qui s'aggrave, ce qui s'améliore
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 22. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch22_risk as c22
from archkit.plotting import set_style, title, GREEN, BLUE, RED, INK2, NEUTRAL
set_style()

# %% [markdown]
# ## 1. La matrice des risques
#
# « C'est risqué. » « Mais non. » Sans règle commune, une discussion sur les risques oppose des tempéraments. La matrice
# remplace un adjectif par deux questions :
#
# 1. **Gravité** : si cela arrive, à quel point est-ce grave ? 1, 2 ou 3.
# 2. **Probabilité** : quelles sont les chances que cela arrive ? 1, 2 ou 3.
#
# On multiplie les deux.

# %%
c22.draw_matrix([(3, 1, t("c22_m_db")), (3, 3, t("c22_m_opening")), (1, 1, t("c22_m_typo")), (1, 2, t("c22_m_mail")),
                 (3, 2, t("c22_m_grid"))])

# %% [markdown]
# **Un exemple.** Que vaut le risque « la base de données tombe » ? Gravité : plus aucune vente, donc 3. Probabilité : la base a
# un secours qui prend le relais, donc 1. Total : 3, un risque moyen. Sans secours, la probabilité passerait à 2 et le
# risque à 6. La matrice montre **ce qu'une décision d'architecture a acheté**.
#
# Deux règles d'usage :
#
# - **la gravité d'abord.** On la connaît mieux : elle dépend du métier. Une gravité de 1 clôt la discussion ;
# - **dans le doute sur la probabilité, mettre 3**, jusqu'à preuve du contraire. « Je ne sais pas » n'est pas « peu probable ».
#   Et pour une technologie que l'équipe ne connaît pas du tout, on note **9 d'office** : la matrice ne peut pas servir quand on
#   ignore à la fois comment la chose casse et à quelle fréquence.
#
# Notez que 5, 7 et 8 n'existent pas : ce ne sont pas des mesures fines, mais trois paniers.
#
# ## 2. Ce que la matrice cache
#
# Multiplier des rangs est pratique, mais ce n'est pas un vrai calcul. Entre une gravité 2 et une gravité 3, il peut y
# avoir un facteur dix. Donnons une valeur, inventée mais plausible, à chaque niveau : une gravité 1, 2 ou 3 coûte 5, 50 ou
# 500 k€ ; une probabilité 1, 2 ou 3 veut dire 5, 30 ou 80 % de chances par an. Comparons alors la note et la perte moyenne.

# %%
fig, ax = plt.subplots(figsize=(9.4, 4.8))
for i in (1, 2, 3):
    for p in (1, 2, 3):
        x, y = i * p, c22.expected_loss(i, p)
        ax.scatter([x], [y], s=110, color=c22.LEVEL_COLOR[c22.level(x)], edgecolors=INK2, zorder=3)
        dx, ha = (10, "left") if x < 9 else (-10, "right")
        ax.annotate(t("c22_eur_cell", i=i, p=p), (x, y), xytext=(dx, 0), textcoords="offset points", ha=ha, va="center", fontsize=8.8, color=INK2)
ax.set_yscale("log")
ax.set_yticks([0.1, 1, 10, 100, 1000], [fmt(0.1, 1), "1", "10", "100", fmt(1000, 0)])
ax.set_xticks([1, 2, 3, 4, 6, 9])
ax.set_xlim(0.5, 9.6)
ax.set_xlabel(t("c22_eur_x"))
ax.set_ylabel(t("c22_eur_y"))
title(ax, t("c22_eur_title"), t("c22_eur_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Regardez la colonne 3. Une catastrophe rare (gravité 3, probabilité 1) coûte 25 k€ par an en moyenne ; un
# désagrément fréquent (1 et 3) en coûte 4. Même note, six fois plus cher. Pire : la catastrophe rare, notée 3, pèse plus que
# le risque « moyen partout », noté 4 (15 k€).
#
# Il ne faut pas jeter la matrice pour autant. Elle sert à **parler et à trier vite**, et elle y réussit : tous les risques rouges
# sont bien au-dessus des verts. Mais :
#
# | Usage | Matrice de 1 à 9 | Estimation en euros |
# |---|---|---|
# | Trier vingt risques en une heure | excellente | trop lente |
# | Comparer deux risques de même note | aveugle : revenir à la gravité | utile |
# | Justifier une dépense de 100 k€ | insuffisante | nécessaire |
# | Précision affichée | modeste, et cela se voit | trompeuse si les chiffres sont devinés |
#
# > **Conseil.** À note égale, traitez d'abord la plus grande **gravité**.
#
# ## 3. L'évaluation d'un système entier
#
# Une note isolée ne dit pas par où commencer. L'**évaluation des risques** croise deux axes :
#
# - en lignes, les **critères** : les caractéristiques d'architecture qui comptent pour ce système, et elles seules ;
# - en colonnes, le **contexte** : les domaines métier.
#
# Pourquoi des domaines plutôt que des services ? Parce que bien des risques vivent **entre** les services : une vente coupée
# en deux, un message perdu. Service par service, on ne les verrait pas.

# %%
c22.draw_assessment(t("c22_ass_title"), t("c22_ass_sub"))

# %% [markdown]
# **Lecture.** Les totaux se lisent dans les deux sens :
#
# - **par colonne** : l'ouverture des ventes concentre le risque (31 points sur 93). C'est là que doit aller l'attention, et c'est
#   cohérent avec le [chapitre 19](../19_choosing_a_style/README.md), où ce domaine demandait une architecture à part ;
# - **par ligne** : l'intégrité des données arrive en tête (22), devant la disponibilité (20). Personne ne l'aurait dit
#   spontanément : une panne fait du bruit, un reversement faux n'en fait pas.
#
# Le total a pourtant un angle mort.

# %%
m = c22.scores()
order = np.argsort(m.sum(axis=1))
fig, ax = plt.subplots(figsize=(9, 3.4))
ax.barh(range(5), m.sum(axis=1)[order], color=NEUTRAL[300], height=0.62)
for row, i in enumerate(order):
    ax.text(m[i].sum() + 0.3, row, m[i].sum(), va="center", color=INK2)
    ax.scatter([m[i].max()], [row], s=230, color=RED, zorder=3)
    ax.text(m[i].max(), row, m[i].max(), ha="center", va="center", color="white", fontweight="bold", zorder=4)
ax.scatter([], [], s=80, color=RED, label=t("c22_sum_max"))
ax.scatter([], [], s=80, marker="s", color=NEUTRAL[300], label=t("c22_sum_total"))
ax.legend(loc="lower right")
ax.set_yticks(range(5), [t(f"c22_k_{c22.CRITERIA[i]}") for i in order])
ax.set_xlim(0, 27)
ax.set_xlabel(t("c22_sum_x"))
ax.grid(axis="y", visible=False)
title(ax, t("c22_sum_title"), t("c22_sum_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# L'élasticité a l'avant-dernier total (17), et pourtant elle contient **le seul 9** du tableau. Une ligne peut être tranquille
# en moyenne et cacher une bombe. Lisez toujours les totaux **et** les maximums.
#
# ## 4. Montrer moins pour être compris
#
# Vous présentez ce tableau à la direction. Vingt-cinq cases, trois couleurs, dix totaux : chacun regardera la sienne. Gardons
# seulement ce qui demande une décision.

# %%
c22.draw_assessment(t("c22_fil_title"), t("c22_fil_sub"), only_high=True)

# %% [markdown]
# Huit cases. La conversation peut commencer : « voici nos huit risques élevés, dont quatre sur l'ouverture des ventes ».
#
# > **Attention à l'honnêteté du filtre.** On retire des détails, pas des informations gênantes. Dites que les autres cases
# > existent et où les lire. Un filtre qui change de seuil selon la réunion devient de la manipulation.
#
# ## 5. La direction : ce qui s'aggrave, ce qui s'améliore
#
# L'évaluation est une photo. Un 4 qui monte est plus inquiétant qu'un 6 qui descend. Il faut donc une troisième
# information : la **direction**. Où la trouver ? Pas dans les impressions, mais dans des mesures répétées, les fonctions
# d'aptitude du chapitre 6. Chaque cellule du tableau a un indicateur : nombre d'écarts constatés par jour, temps de réponse,
# marge avant saturation...
#
# Voici trois indicateurs simulés sur douze semaines. Pour chacun, on ajuste une droite et l'on se demande si la pente est nette,
# ou si elle peut venir du hasard.

# %%
measured = c22.indicators()
cells = [("integrity", "opening"), ("elasticity", "opening"), ("availability", "purchase")]
fig, axes = plt.subplots(1, 3, figsize=(12, 3.7), sharey=True)
for k, (ax, cell, color) in enumerate(zip(axes, cells, (RED, GREEN, BLUE))):
    y = measured[cell]
    x = np.arange(len(y))
    ax.plot(x, y, "o", color=color)
    ax.plot(x, np.polyval(np.polyfit(x, y, 1), x), color=color, lw=1.6, ls="-" if c22.trend(y) else ":")
    ax.set_xlabel(t("c22_ser_x"))
    ax.set_ylim(25, 75)
    title(ax, t(f"c22_ser_t{k}"), t("c22_ser_sub") if k == 0 else None)
    ax.title.set_fontsize(11)
fig.tight_layout()
plt.show()

# %% [markdown]
# La troisième série semble monter. Pourtant, ses données ont été tirées au hasard, sans aucune tendance : l'œil voit des pentes
# partout. Notre règle : n'annoncer une tendance que si la pente dépasse **trois fois** son incertitude. Un seuil plus bas alarmerait pour rien. Avec deux fois,
# cette série aurait déclenché une alerte, et l'on aurait en moyenne 1,4 fausse tendance parmi
# les 19 cellules stables de Backbeat ; avec trois fois, 0,2. En échange, on repère les vraies
# tendances un peu plus tard. Encore un compromis.

# %%
c22.draw_assessment(t("c22_dir_title"), t("c22_dir_sub"), direction=c22.trends())

# %% [markdown]
# **Lecture.** Le même tableau raconte maintenant une autre histoire.
#
# - **L'intégrité des données** se dégrade dans trois domaines à la fois. Trois symptômes, sans doute une seule cause : la copie
#   différée entre la grille et la base, ou un abonné qui traite deux fois le même événement.
# - **Le 9 de l'élasticité baisse** : les essais de charge portent leurs fruits. Il reste le plus haut, mais il n'est plus le plus
#   pressant.
# - **La performance de la recherche**, un 4 que personne ne regardait, monte. Si rien ne change, il finira par
#   passer au rouge.
#
# Le livre montre la direction par des triangles : pointe vers le haut quand le risque **monte**, vers le bas quand il descend, un
# rond quand il ne bouge pas. Une flèche verte vers le haut signifierait « bonne nouvelle » pour certains : mettez toujours une
# légende.
#
# | | Avantage | Limite |
# |---|---|---|
# | Évaluation simple | se fait en une réunion | périmée dès le mois suivant |
# | Avec direction | montre où agir avant qu'il ne soit trop tard | demande des mesures régulières, donc un investissement |
#
# **Alternatives.** Pour des risques financiers importants, on peut chiffrer des fourchettes et simuler les pertes possibles. Pour des
# systèmes dangereux (médical, transport), des méthodes normalisées examinent chaque défaillance une par une. La matrice reste un bon
# premier pas dans tous les cas : c'est elle qui dit où ces méthodes plus coûteuses se justifient.
#
# > **À retenir.** Risque = gravité × probabilité, en trois paniers. La gravité passe avant, l'inconnu vaut le maximum. On évalue par
# > critère et par **domaine**, on lit les totaux et les maximums, on montre l'essentiel, et l'on suit la **direction** par des mesures.
#
# **Suite :** [cours 2, chercher les risques à plusieurs](22_lecture_2_risk_storming.ipynb).
