# %% [markdown]
# # Chapitre 6 - Exercices
#
# [English version](../../en/06_measuring_and_governing/06_exercises.ipynb)
#
# La partie A répond aux questions de discussion que le livre pose pour ce chapitre (reformulées ici). La partie
# B propose des exercices originaux sur Backbeat, qui suivent le plan **énoncé, rappels, solution,
# vérification, à retenir**. Cherchez d'abord seul, puis poursuivez la lecture.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A4 | Questions du livre | complexité, fonctions d'aptitude, scalabilité, objectivité |
# | B1 | Compter les chemins à la main | complexité cyclomatique |
# | B2 | Le tableau de bord qui se trompe | centiles |
# | B3 | Écrire un contrôle de scalabilité | fonction d'aptitude |
# | B4 | Gouverner un vieux code | cliquet |
# | B5 | Démasquer les tests qui ne testent rien | mesure détournée |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch06_measuring as c6
from archkit.metrics import cyclomatic_complexity
from archkit.plotting import set_style, title, GREEN, RED, INK2, PRIMARY
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Pourquoi la complexité cyclomatique est-elle une mesure si importante pour l'architecture ?**
#
# Parce qu'un code embrouillé abîme presque toutes les autres qualités : il est plus dur à tester, donc plus risqué à livrer,
# donc plus lent à faire évoluer. C'est aussi une mesure objective, bon marché et disponible pour tous les langages, ce qui en
# fait une bonne candidate au contrôle automatique. Sa limite : elle ne dit pas si la complexité vient du problème ou d'une
# solution maladroite.
#
# **A2. Qu'est-ce qu'une fonction d'aptitude d'architecture ? Comment sert-elle à analyser une architecture ?**
#
# C'est **tout mécanisme qui juge objectivement** une ou plusieurs caractéristiques d'architecture : un test, une mesure, une
# alarme, une panne provoquée. On traduit une décision (« pas de cycle entre modules ») en vérification répétée à chaque
# changement. On sait alors en permanence si l'architecture *réelle* respecte l'architecture *voulue*, au lieu de le découvrir
# lors d'un audit.
#
# **A3. Donnez un exemple de fonction d'aptitude qui mesure la scalabilité.**
#
# « Quand on double la charge **et** les serveurs, le 95e centile du temps de réponse ne doit pas augmenter de plus de 25 %. »
# L'exercice B3 la programme. Remarquez les trois ingrédients : une grandeur, une condition, une limite.
#
# **A4. Quel est le critère le plus important pour qu'une caractéristique se prête aux fonctions d'aptitude ?**
#
# Elle doit être **mesurable objectivement**. « Agile » ne l'est pas ; « livraison en moins d'une heure, moins de 5 % d'échecs »
# l'est. Si la caractéristique est composite, on la décompose jusqu'à trouver des mesures. Si aucune mesure n'existe, on n'a pas
# encore défini ce que l'on veut.
#
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - Compter les chemins à la main
#
# **Énoncé.** Calculez la complexité cyclomatique de cette fonction, qui écrit le nom d'un siège sur le billet. Combien de tests
# faut-il au minimum pour emprunter chaque chemin indépendant ? Le code est-il trop complexe ?
#
# **Rappels.** Un, plus le nombre de points de décision. `or` et `and` cachent une question. Une expression
# `x if condition else y` en est une aussi.

# %%
print(c6.SEAT_LABEL)

# %% [markdown]
# **Solution.** Quatre décisions : le premier `if`, le second `if`, le `or` qu'il contient, et le `if ... else` de la dernière
# ligne. Donc $CC = 1 + 4 = 5$. Une base de cinq tests suffit :
#
# | Test | Placement libre | Rang | Numéro | Résultat |
# |---|---|---|---|---|
# | 1 | oui | - | - | `free` |
# | 2 | non | absent | - | erreur |
# | 3 | non | C | absent | erreur |
# | 4 | non | C | 7 | `C7L` |
# | 5 | non | C | 8 | `C8R` |
#
# Avec 5, la fonction est à la limite que préfèrent Richards et Ford. Ici, la complexité est essentielle : un siège peut
# vraiment être libre, incomplet, à gauche ou à droite. On n'y touche pas.

# %%
for name, value in cyclomatic_complexity(c6.SEAT_LABEL).items():
    print(t("c6_cc_line", name=name, c=value))

# %% [markdown]
# **Vérification.** L'outil trouve la même valeur.
#
# > **À retenir.** La complexité donne aussi le nombre de tests d'une base de chemins : c'est un budget de tests, pas seulement
# > une note.
#
# ### Exercice B2 - Le tableau de bord qui se trompe
#
# **Énoncé.** Trois serveurs vendent des billets. A et B vont bien et reçoivent 47,5 % du trafic chacun. C est trois fois plus lent,
# et le répartiteur ne lui envoie que 5 % des requêtes. Le tableau de bord affiche « 95e centile du site » en faisant la **moyenne
# des trois 95es centiles**. Quelle erreur commet-il ? Dans quel sens ?
#
# **Rappels.** Un centile se calcule sur l'ensemble des requêtes. Il ne se moyenne pas.

# %%
rng = np.random.default_rng(1)
servers = {"A": c6.response_times(47_500, rng), "B": c6.response_times(47_500, rng), "C": 3 * c6.response_times(5_000, rng)}
p95 = [np.percentile(x, 95) for x in servers.values()]
values = [*p95, np.mean(p95), np.percentile(np.concatenate(list(servers.values())), 95)]
labels = [t("c6_x_srv", s=s) for s in servers] + [t("c6_x_avg"), t("c6_x_true")]
fig, ax = plt.subplots(figsize=(9, 4.1))
bars = ax.bar(labels, values, width=0.6, color=[PRIMARY[300]] * 3 + [RED, GREEN])
for bar, v in zip(bars, values):
    ax.text(bar.get_x() + 0.3, v + 7, fmt(v, 0), ha="center", fontweight="bold")
ax.grid(axis="x", visible=False)
ax.set_ylim(0, 530)
title(ax, t("c6_x_avg_title"), t("c6_x_avg_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Le tableau de bord annonce environ 260 ms, alors que la vraie valeur est proche de 200 ms : il se trompe d'à peu
# près 30 %, ici par excès, parce qu'il donne à C un tiers du poids alors qu'il reçoit 5 % du trafic. Avec un serveur lent *et*
# très fréquenté, l'erreur irait dans l'autre sens.
#
# La bonne méthode : garder des **histogrammes** par serveur (le nombre de requêtes par tranche de durée), les additionner, puis
# calculer le centile. Et afficher aussi chaque serveur : la valeur globale cache que C est malade.
#
# **Vérification.** Donnez à C un tiers du trafic : la vraie valeur monte vers 390 ms, et la moyenne ne bouge pas.
#
# > **À retenir.** Les moyennes s'agrègent (en les pondérant), les centiles non. Demandez toujours comment un chiffre a été
# > calculé avant de prendre une décision avec lui.
#
# ### Exercice B3 - Écrire un contrôle de scalabilité
#
# **Énoncé.** Programmez la fonction d'aptitude de la question A3 : multiplier ensemble la charge et les serveurs par 1, 2, 3... et
# refuser si le 95e centile dépasse 1,25 fois celui de départ. Comparez deux versions du module Placement : dans la première, chaque
# achat tient un **verrou partagé** pendant 8 ms (un seul à la fois, pour éviter de vendre deux fois un siège) ; dans la seconde, le
# verrou est limité à la rangée et ne bloque plus que 1 ms en moyenne.
#
# **Rappels.** `c6.scaled_p95(facteur, verrou_ms, rng)` simule 5 minutes, en partant de 40 achats par seconde et 6 serveurs.

# %%
def scales(lock_ms, factors=(1, 2, 3, 4, 5), tolerance=1.25):
    """Fitness function: does the response time hold when load and servers grow together?"""
    p95 = [c6.scaled_p95(f, lock_ms, np.random.default_rng(1)) for f in factors]
    return p95, all(x <= tolerance * p95[0] for x in p95)


fig, ax = plt.subplots(figsize=(8.8, 4.3))
for lock_ms, color in ((8, RED), (1, GREEN)):
    p95, ok = scales(lock_ms)
    ax.plot(range(1, 6), p95, color=color, marker="o", label=t("c6_x_sca_lock", v=lock_ms))
    print(t("c6_x_sca_lock", v=lock_ms), "|", " ".join(fmt(x, 0) for x in p95), "|", t("c6_x_pass" if ok else "c6_x_refused"))
ax.axhline(1.25 * scales(1)[0][0], color=INK2, ls="--", lw=1, label=t("c6_x_sca_limit"))
ax.set_ylim(0, 700)
ax.set_xticks(range(1, 6))
ax.legend(loc="lower right")
ax.set_xlabel(t("c6_x_sca_x"))
ax.set_ylabel(t("c6_ms"))
title(ax, t("c6_x_sca_title"), t("c6_x_sca_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** La version à 8 ms passe à 2, échoue à 3 et s'effondre à 4 (la courbe sort du cadre : l'attente dépasse la minute).
# La version à 1 ms reste plate jusqu'à 5.
#
# L'explication tient en une division : un verrou tenu 8 ms ne laisse passer que $1\,000 / 8 = 125$ achats par seconde, **quel que
# soit le nombre de serveurs**. À 160 par seconde (facteur 4), c'est perdu d'avance. C'est l'idée de la loi d'Amdahl : la partie que
# l'on ne peut pas partager finit par fixer la limite.
#
# **Vérification.** Jusqu'à quel facteur la version à 1 ms peut-elle aller ? $1\,000 / 40 = 25$. Elle n'est pas scalable à l'infini
# non plus ; elle l'est assez pour le pic prévu.
#
# > **À retenir.** Un contrôle de scalabilité ne mesure pas une vitesse, mais une **évolution**. Et il doit aller plus loin que la
# > charge d'aujourd'hui : à 2, les deux versions semblaient équivalentes.
#
# ### Exercice B4 - Gouverner un vieux code
#
# **Énoncé.** Backbeat rachète un petit concurrent. Son code viole la règle des couches à cinq endroits. Tout corriger prendrait un
# mois ; ne rien faire laisserait la liste s'allonger. Écrivez un contrôle qui accepte les violations **connues**, refuse les
# **nouvelles**, et signale celles qui ont disparu.
#
# **Rappels.** Deux ensembles et deux différences.

# %%
known = ["ui.home -> data.sql", "ui.search -> data.sql", "ui.cart -> data.sql", "ui.stats -> data.sql", "data.sql -> biz.tax"]
today = ["ui.home -> data.sql", "ui.search -> data.sql", "ui.stats -> data.sql", "data.sql -> biz.tax", "ui.login -> data.sql"]
new, fixed = c6.ratchet(known, today)
print(len(known), "->", len(today))
print(t("c6_x_new", v=", ".join(new) or t("c6_x_none")))
print(t("c6_x_gone", v=", ".join(fixed) or t("c6_x_none")))

# %% [markdown]
# **Solution.** Le total n'a pas bougé (5 et 5). Un contrôle qui se contenterait de **compter** aurait laissé passer
# `ui.login -> data.sql`. En comparant les listes, on refuse la nouvelle violation et l'on retire `ui.cart` de la liste des
# exceptions : elle ne pourra plus revenir. C'est un **cliquet** : on n'avance que dans un sens.
#
# **Vérification.** Faites passer deux fois la même liste : aucune nouvelle, aucune disparue, le contrôle est vert.
#
# | | Avantage | Risque |
# |---|---|---|
# | Tout corriger d'abord | code propre | un mois sans nouveauté, projet souvent abandonné |
# | Cliquet | effet immédiat, effort étalé | la liste peut rester là des années |
# | Simple compteur | très facile à écrire | échange une ancienne violation contre une nouvelle |
#
# > **À retenir.** Sur un vieux code, on ne vise pas la perfection mais la **direction**. Ajoutez une date ou un responsable à chaque
# > exception, sinon le provisoire s'installe.
#
# ### Exercice B5 - Démasquer les tests qui ne testent rien
#
# **Énoncé.** La direction a exigé 80 % de couverture. La couverture monte, les défauts aussi. Écrivez une fonction d'aptitude qui
# trouve les tests sans aucune vérification. Lesquels de ces quatre tests sont concernés ?
#
# **Rappels.** Python sait lire son propre code : `ast.parse(source)` donne un arbre où chaque `assert` est un nœud. Un test qui
# attend une exception (`pytest.raises`) vérifie aussi quelque chose.

# %%
print(c6.SAMPLE_TESTS)
print(t("c6_x_empty", v=", ".join(c6.tests_without_check(c6.SAMPLE_TESTS))))

# %% [markdown]
# **Solution.** Deux tests sur quatre : `test_refund_member` appelle la fonction et oublie la réponse ; `test_refund_late` l'affiche, ce
# que personne ne lira. Le dernier est valable malgré l'absence d'`assert`.
#
# **Vérification.** Le contrôle peut-il être trompé ? Oui : `assert True` suffit. On arrête l'étourderie, pas la mauvaise foi. Pour aller
# plus loin, il faut le test par mutation du cours 1.
#
# > **À retenir.** Quand la réalité se dégrade alors que l'objectif est atteint, l'objectif est mal choisi. Une seconde mesure qui
# > surveille la première corrige l'accident ; pour le reste, il faut une conversation.
#
# **Retour au** [cours 1](06_lecture_1_measuring.ipynb) **ou au** [cours 2](06_lecture_2_fitness_functions.ipynb).
