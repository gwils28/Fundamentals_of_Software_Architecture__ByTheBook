# %% [markdown]
# # Chapitre 6 - Cours 1 : mesurer une architecture
#
# [English version](../../en/06_measuring_and_governing/06_lecture_1_measuring.ipynb)
#
# Le [chapitre 5](../05_identifying_characteristics/README.md) s'est terminé par trois priorités pour Backbeat :
# disponibilité, élasticité, intégrité des données. Ces mots ne valent rien tant que deux personnes peuvent les
# comprendre différemment. Ce cours les transforme en nombres, et montre que **choisir le nombre est déjà une
# décision** : la mauvaise mesure rassure pendant que le système va mal.
#
# Plan :
# 1. Pourquoi les mots ne suffisent pas
# 2. Mesurer le fonctionnement : la moyenne ment
# 3. Seuil fixe ou modèle ?
# 4. Mesurer la structure : la complexité cyclomatique, à la main
# 5. Mesurer le travail de l'équipe : couverture et livraisons
# 6. Quand la mesure devient un but
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 6. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
from itertools import product
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch06_measuring as c6
from archkit.metrics import cyclomatic_complexity
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, PLUM, GRAY, INK, INK2, BG, PRIMARY
set_style()

# %% [markdown]
# ## 1. Pourquoi les mots ne suffisent pas
#
# « Le site doit être rapide. » Tout le monde approuve. Demandons maintenant à quatre personnes de chronométrer
# **la même** ouverture de la page d'achat.

# %%
stops = [220, 450, 1100, 1900]
fig, ax = plt.subplots(figsize=(10, 3.8))
for i, (ms, color) in enumerate(zip(stops, (BLUE, GREEN, PLUM, AMBER))):
    ax.barh(i, ms, color=color, height=0.55)
    ax.text(ms + 25, i, f"{fmt(ms, 0)} ms", va="center", fontweight="bold")
ax.set_yticks(range(4), [t(f"c6_fast_{i}") for i in range(4)])
ax.invert_yaxis()
ax.set_xlim(0, 2200)
ax.grid(axis="y", visible=False)
ax.set_xlabel(t("c6_ms"))
title(ax, t("c6_fast_title"), t("c6_fast_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Personne ne ment, et l'écart est d'un facteur neuf. Les caractéristiques résistent à la mesure pour trois raisons :
#
# | Obstacle | Exemple | Remède |
# |---|---|---|
# | **Le mot est vague** | « agile », « moderne » | exiger une unité (secondes, jours, pourcentage) |
# | **Chacun a sa définition** | les quatre chronomètres ci-dessus | écrire *où commence* et *où s'arrête* la mesure |
# | **Le mot est composite** | « fiable » | décomposer jusqu'aux morceaux mesurables (chapitre 5) |
#
# Une définition partagée est un vocabulaire commun entre les équipes. Celle de Backbeat : « *95 % des pages d'achat
# répondent à un clic en moins de 2 secondes, sur un téléphone moyen, pendant une ouverture* ». Quatre précisions :
# quoi, quelle part, sur quoi, quand.
#
# ## 2. Mesurer le fonctionnement : la moyenne ment
#
# Prenons 100 000 requêtes d'une journée normale, puis la même journée avec un défaut : 2 % des requêtes tombent sur
# une machine malade et prennent dix fois plus de temps.

# %%
healthy = c6.response_times(100_000, np.random.default_rng(1))
sick = c6.response_times(100_000, np.random.default_rng(1), c6.SLOW_SHARE)
bins = np.geomspace(30, 3000, 70)
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4), sharey=True)
for i, (ax, x) in enumerate(zip(axes, (healthy, sick))):
    ax.hist(x, bins, weights=np.full(len(x), 100 / len(x)), color=PRIMARY[300], edgecolor=BG, lw=0.3)
    marks = [("c6_mean", None, x.mean(), BLUE, 7.6), ("c6_pct", 95, np.percentile(x, 95), GREEN, 6.4),
             ("c6_pct", 99, np.percentile(x, 99), AMBER, 5.2)]
    for key, p, v, color, y in marks:
        ax.axvline(v, color=color, lw=1.8)
        ax.text(v * 1.04, y, t(key, p=p, v=fmt(v, 0)), color=color, fontweight="bold", fontsize=9.5,
                bbox=dict(fc=BG, ec="none", pad=0.6, alpha=0.8))
    ax.set_xscale("log")
    ax.set_xticks([50, 100, 200, 500, 1000, 2000], ["50", "100", "200", "500", fmt(1000, 0), fmt(2000, 0)])
    ax.minorticks_off()
    ax.set_xlabel(t("c6_ms"))
    title(ax, t(f"c6_hist_t{i}"), t("c6_hist_sub"))
axes[0].set_ylabel(t("c6_share_req"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** La moyenne passe de 100 à 118 ms : personne ne s'alarme. Le **95e centile** (le temps sous lequel se
# trouvent 95 % des requêtes) passe de 155 à 166 ms : presque rien. Le **99e centile** bondit de 189 à 952 ms. Le défaut
# est là depuis le début, mais seule une des trois mesures le voit.
#
# Quelle mesure choisir ?
#
# | Mesure | Ce qu'elle dit | Son angle mort |
# |---|---|---|
# | Moyenne | le coût total, utile pour dimensionner | les cas rares et graves |
# | Médiane (50e centile) | l'expérience d'une personne ordinaire | la moitié la plus lente |
# | 95e ou 99e centile | l'expérience des moins chanceux | ce qui est plus rare encore |
# | Maximum | le pire cas | dominé par le hasard, instable |
#
# « 2 % des requêtes, c'est peu. » Oui, mais une page n'est pas une requête. Celle de Backbeat fait une trentaine
# d'appels : images, plan de salle, prix, disponibilités.

# %%
calls = np.arange(1, 101)
hit = 100 * c6.page_hit(calls)
fig, ax = plt.subplots(figsize=(8.6, 4.2))
ax.plot(calls, hit, color=AMBER)
for n in (1, 30, 100):
    ax.scatter([n], [hit[n - 1]], color=AMBER, s=55, zorder=5)
    ax.annotate(fmt(hit[n - 1] / 100, 0, pct=True), (n, hit[n - 1]), xytext=(8, -14), textcoords="offset points",
                fontweight="bold", color=INK, annotation_clip=False)
ax.set_xlim(0, 108)
ax.set_ylim(0, 100)
ax.set_xlabel(t("c6_page_x"))
ax.set_ylabel(t("c6_page_y"))
title(ax, t("c6_page_title"), t("c6_page_sub", p=fmt(c6.SLOW_SHARE, 0, pct=True)))
fig.tight_layout()
plt.show()

# %% [markdown]
# Avec 30 appels, **45 % des pages** rencontrent au moins un appel lent ($1 - 0{,}98^{30}$). Plus un système est
# découpé, plus il a d'occasions de tomber sur un cas rare : c'est l'un des prix cachés des architectures distribuées
# (chapitres 9 et 18). Le calcul suppose que les lenteurs sont indépendantes ; si elles viennent toutes du même moment,
# moins de pages sont touchées, mais plus gravement.
#
# ## 3. Seuil fixe ou modèle ?
#
# Une mesure n'a d'intérêt que si quelqu'un réagit. Quand faut-il sonner l'alarme ? Le réflexe est de choisir un
# nombre : « alerte si moins de 20 commandes en dix minutes ». Regardons une journée où, de 20 h à 21 h 30, une commande
# sur deux disparaît (une panne chez l'un des deux prestataires de paiement).

# %%
history = c6.orders_history(np.random.default_rng(1))
low, middle, high = c6.model_band(history)
today, hour = history[-1], np.arange(c6.SLOTS) / 6
odd = (today < low) | (today > high)
fig, ax = plt.subplots(figsize=(11, 4.4))
ax.fill_between(hour, low, high, color=PRIMARY[200], lw=0, label=t("c6_band_model"))
ax.plot(hour, today, color=BLUE, lw=1.6, label=t("c6_band_seen"))
ax.scatter(hour[odd], today[odd], color=RED, s=42, zorder=5, label=t("c6_band_alarm"))
ax.axhline(20, color=INK2, lw=1, ls="--", label=t("c6_band_fixed"))
ax.set_xlim(0, 24)
ax.set_ylim(0)
ax.set_xticks(range(0, 25, 3))
ax.set_xlabel(t("c6_band_x"))
ax.set_ylabel(t("c6_band_y"))
ax.legend(loc="upper left")
title(ax, t("c6_band_title"), t("c6_band_sub"))
fig.tight_layout()
plt.show()
inside = odd[slice(*c6.INCIDENT)].sum()
print(t("c6_band_print", a=inside, n=c6.INCIDENT[1] - c6.INCIDENT[0], b=odd.sum() - inside))

# %% [markdown]
# **Lecture.** Pendant l'incident, il reste une soixantaine de commandes par tranche : *plus qu'à midi un jour
# ordinaire*. Un seuil fixe à 20 (tirets) ne réagit pas à la panne, et sonne chaque nuit pour rien. Aucun autre nombre ne
# fait mieux : c'est le même niveau qui est normal à 22 h et catastrophique à 20 h 30. La bande verte, elle, sait quelle
# heure il est. Elle est calculée à partir du même jour des quatre semaines précédentes.
#
# Quand le réel sort de la bande, il y a deux explications : le système va mal, **ou le modèle est faux** (jour férié,
# concert exceptionnel). Les deux sont bonnes à savoir.
#
# | | Seuil fixe | Modèle |
# |---|---|---|
# | Avantage | compris en une seconde, rien à entretenir | suit les heures et les saisons, voit les baisses relatives |
# | Inconvénient | aveugle aux variations normales | demande un historique, peut apprendre une panne comme normale |
# | À choisir pour | des limites absolues (disque plein, budget de 2 s) | des volumes qui suivent la vie des gens |
#
# ## 4. Mesurer la structure : la complexité cyclomatique
#
# Le fonctionnement se mesure de l'extérieur. La structure du code se mesure de l'intérieur, avec des outils plus
# grossiers. Le plus connu date de 1976 : la **complexité cyclomatique** (CC) de Thomas McCabe. L'idée tient en une
# phrase : *combien de chemins indépendants traversent cette fonction ?* Chaque chemin est un cas à comprendre, donc à
# tester.
#
# Voici une petite fonction de Backbeat. Les frais sont de 2 €, ou de 4 € pour une ouverture ; un siège au balcon coûte
# 1 € de plus aux non-membres.

# %%
print(c6.FEE)
c6.draw_flow_graph()

# %% [markdown]
# **Le calcul, à la main.** On dessine un nœud par étape ou par condition élémentaire, une arête par passage possible,
# puis on applique la formule $CC = E - N + 2$ :
#
# $$CC = 10 - 7 + 2 = 5$$
#
# **Le raccourci.** Un plus le nombre de points de décision : `if`, `for`, `if`, `and`, soit $1 + 4 = 5$. Notez que le
# `and` compte : il cache une seconde question. (Pour un programme fait de $P$ morceaux séparés, la formule devient
# $E - N + 2P$.)
#
# > **Intuition.** Un labyrinthe sans carrefour a une complexité de 1 : on ne peut pas se tromper. Chaque carrefour en
# > ajoute une. Le nombre ne dit pas si le labyrinthe est *long*, seulement s'il est *embrouillé*.
#
# **Quel seuil ?** On cite souvent 10. Richards et Ford trouvent cela élevé et préfèrent rester sous 5. La bonne question
# est plutôt : cette complexité est-elle **essentielle** (le problème est compliqué) ou **accidentelle** (la solution est
# maladroite) ? Voici deux façons d'écrire la même règle de taxe.

# %%
print(c6.TAX_IFS.split("    elif country")[0] + "    ...")
print(c6.TAX_TABLE)
ifs, table = (c6.load_function(src, "tax_rate") for src in (c6.TAX_IFS, c6.TAX_TABLE))
for key, src in (("c6_cc_ifs", c6.TAX_IFS), ("c6_cc_table", c6.TAX_TABLE)):
    print(t("c6_cc_line", name=t(key), c=cyclomatic_complexity(src)["tax_rate"]))
cases = list(product(["FR", "BE", "CA"], ["concert", "food", "other"]))
print(t("c6_cc_same", n=len(cases), k=sum(ifs(*c) == table(*c) for c in cases)))

# %% [markdown]
# Même comportement, complexité 10 contre 1. La complexité de la première version était accidentelle : elle venait de la
# façon d'écrire, pas de la fiscalité. (Les taux sont simplifiés pour l'exemple.)
#
# Mais soyons honnêtes sur la **limite de la mesure** : la seconde version n'a pas fait disparaître les neuf cas, elle les
# a rangés dans une table. Le nombre ne voit plus les données. Une table de 400 lignes mal relue peut être fausse avec une
# complexité de 1.
#
# La complexité est moins inquiétante si elle est bien testée. L'outil Crap4J combine les deux : avec une complexité $c$
# et une part $p$ de code couvert par les tests,
#
# $$\mathrm{CRAP} = c^2 (1 - p)^3 + c$$

# %%
cover = np.linspace(0, 1, 101)
fig, ax = plt.subplots(figsize=(8.8, 4.5))
for cc, color, y in ((5, GREEN, 9), (15, BLUE, 68), (40, RED, 88)):
    ax.plot(100 * cover, c6.crap(cc, cover), color=color)
    x = {5: 12, 15: 18, 40: 72}[cc]
    ax.text(x, y, t("c6_crap_line", c=cc), color=color, fontweight="bold")
ax.axhline(30, color=INK2, ls="--", lw=1)
ax.text(99, 24.5, t("c6_crap_limit"), ha="right", color=INK2)
ax.set_ylim(0, 120)
ax.set_xlim(0, 100)
ax.set_xlabel(t("c6_crap_x"))
ax.set_ylabel(t("c6_crap_y"))
title(ax, t("c6_crap_title"), t("c6_crap_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Une fonction de complexité 5 reste acceptable même peu testée. À 15, il faut environ 60 % de couverture
# pour repasser sous le seuil. À 40, **aucune** quantité de tests ne suffit : la courbe rouge s'arrête à 40, au-dessus de
# la ligne. Il faut découper.
#
# ## 5. Mesurer le travail de l'équipe
#
# Certaines caractéristiques se lisent dans la façon de travailler. La **testabilité** s'approche par la couverture de
# tests ; la **déployabilité** par la durée d'une livraison, la part de livraisons ratées et le nombre de défauts qu'elles
# provoquent.
#
# La couverture est la plus utilisée, et la plus trompeuse. Elle dit quelles lignes ont été *exécutées*, pas si quelqu'un
# a *vérifié* le résultat. Pour le prouver, prenons une fonction de remboursement et injectons-y toutes les petites erreurs
# possibles : `>=` devient `>`, 30 devient 31, une condition s'inverse... C'est le **test par mutation**. Une bonne suite de
# tests doit échouer sur chaque version abîmée.

# %%
print(c6.REFUND)
names = list(c6.SUITES)
cov = [100 * c6.line_coverage(c6.REFUND, s) for s in c6.SUITES.values()]
kill = [100 * c6.killed_share(s) for s in c6.SUITES.values()]
fig, ax = plt.subplots(figsize=(9.2, 4))
x = np.arange(3)
for dx, values, color, key in ((-0.19, cov, GRAY, "c6_mut_cov"), (0.19, kill, GREEN, "c6_mut_kill")):
    ax.bar(x + dx, values, 0.36, color=color, label=t(key))
    for xi, v in zip(x + dx, values):
        ax.text(xi, v + 2, fmt(v / 100, 0, pct=True), ha="center", fontweight="bold")
ax.set_xticks(x, [t(f"c6_mut_{n}") for n in names])
ax.set_ylim(0, 135)
ax.set_yticks([0, 50, 100])
ax.grid(axis="x", visible=False)
ax.legend(loc="upper left", ncols=2)
title(ax, t("c6_mut_title"), t("c6_mut_sub", n=len(c6.mutants(c6.REFUND))))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Trois fois 100 % de couverture ; 0 %, 50 % et 100 % d'erreurs détectées. La première suite appelle la
# fonction et ne regarde pas la réponse. La troisième vérifie des valeurs exactes **aux limites** (30 jours, 29 jours).
#
# Le test par mutation mesure ce qui nous intéresse vraiment, mais il relance toute la suite pour chaque erreur injectée :
# sur un gros projet, on le réserve aux modules critiques, comme les paiements.
#
# ## 6. Quand la mesure devient un but
#
# On attribue à l'économiste Charles Goodhart l'idée suivante : *quand une mesure devient un objectif, elle cesse d'être
# une bonne mesure.* Exiger « 80 % de couverture » produit des tests qui ne vérifient rien. Exiger « complexité inférieure
# à 5 » produit des fonctions découpées au hasard. Quatre garde-fous :
#
# - **expliquer** ce que la mesure protège avant de l'imposer ;
# - mesurer par **paires** qui se surveillent : vitesse de livraison *et* livraisons ratées, couverture *et* mutants ;
# - regarder la **tendance** plutôt que la valeur ;
# - **retirer** une mesure qui ne déclenche plus jamais de décision.
#
# **Perspectives.** Les mesures vivent : les équipes web suivent désormais le premier affichage ou le poids d'une page, car
# c'est là que se perdent les visiteurs sur mobile. D'autres suivent le coût ou l'énergie par achat. Et le code écrit par
# des assistants d'IA générative rend les mesures de structure plus utiles encore : les auteurs notent que ces outils
# résolvent volontiers les problèmes par la force brute, au prix d'une complexité accidentelle.
#
# > **À retenir.** Une caractéristique sans nombre partagé est une opinion. La moyenne cache les cas rares : regardez les
# > centiles, et comptez en pages, pas en requêtes. La complexité cyclomatique compte les chemins ; elle ne distingue pas
# > l'essentiel de l'accidentel. La couverture dit ce qui est exécuté, pas ce qui est vérifié. Aucune mesure ne remplace le
# > jugement ; elle lui donne un point d'appui.
#
# **Suite :** [cours 2, gouverner avec des fonctions d'aptitude](06_lecture_2_fitness_functions.ipynb).
