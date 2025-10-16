# %% [markdown]
# # Chapitre 12 - Cours 1 : tuyaux et filtres
#
# [English version](../../en/12_pipeline/12_lecture_1_pipes_and_filters.ipynb)
#
# Chaque nuit, Backbeat doit reverser aux salles l'argent des billets vendus dans la journée : lire les ventes, écarter
# les lignes abîmées, retrouver le contrat de la salle, calculer la commission et la taxe, faire le total. Une suite
# d'étapes, toujours dans le même ordre, toujours dans le même sens. C'est exactement la forme du style **pipeline**, aussi
# appelé **tuyaux et filtres** (*pipes and filters*).
#
# Dans ce cours, le pipeline n'est pas seulement dessiné : nous le construisons et nous le faisons tourner.
#
# Plan :
# 1. Des filtres et des tuyaux
# 2. L'ancêtre : la ligne de commande
# 3. Le reversement de la nuit
# 4. Par lots ou au fil de l'eau
# 5. Réutiliser les filtres
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 12. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import subprocess
import tempfile
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch12_pipeline as c12
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, INK2
set_style()

# %% [markdown]
# ## 1. Des filtres et des tuyaux
#
# Le style n'a que deux sortes de pièces :
#
# - un **filtre** fait une seule chose sur les données qu'il reçoit. Il ne connaît ni celui d'avant, ni celui d'après. En
#   général, il ne garde aucune mémoire d'un enregistrement à l'autre ;
# - un **tuyau** transporte les données d'un filtre au suivant, **dans un seul sens**.
#
# Il existe quatre types de filtres.

# %%
d = Diagram(12.6, 3.2, title=t("c12_roles_title"), subtitle=t("c12_roles_sub"))
for i, role in enumerate(c12.ROLES):
    x = 1.65 + 3.1 * i
    b = d.box(x, 2.3, t(f"c12_r_{role}"), w=1.8, h=1.0, kind=c12.KIND[role], bold=True)
    if role != "producer":
        d.arrow((x - 1.5, 2.3), b, lw=2)
    if role != "consumer":
        d.arrow(b, (x + 1.5, 2.3), lw=2, ls=":" if role == "tester" else "-")
    d.text(x, 1.15, t(f"c12_role_{role}"), fontsize=10)
d.show()

# %% [markdown]
# - Le **producteur** est le point de départ : il lit un fichier, une base, ou reçoit une demande. Rien n'entre chez lui par
#   un tuyau.
# - Le **transformateur** change chaque enregistrement : il découpe, calcule, enrichit. Les langages fonctionnels
#   appellent cela `map`.
# - Le **testeur** pose une question et laisse passer, ou non. Il ressemble au `filter` des langages fonctionnels (le livre,
#   lui, le rapproche de *reduce*).
# - Le **consommateur** termine : il enregistre ou affiche.
#
# > **Intuition.** Une station d'épuration : l'eau arrive, traverse des bassins qui font chacun une seule chose, et ne
# > remonte jamais. On peut remplacer un bassin sans toucher aux autres, pourvu que les raccords gardent le même diamètre.
# > Ce diamètre, dans un logiciel, s'appelle un **contrat**.
#
# Où s'arrête un filtre ? À une tâche. S'il faut le mot « et » pour le décrire (« valide *et* calcule la taxe »), il
# en faut deux.
#
# ## 2. L'ancêtre : la ligne de commande
#
# Ce style est plus ancien que la plupart des autres. Sous Unix, le caractère `|` relie la sortie d'un programme à
# l'entrée du suivant. Une anecdote célèbre, reprise par le livre, oppose Donald Knuth, qui écrit une dizaine de pages
# pour compter les mots les plus fréquents d'un texte, et Doug McIlroy, qui obtient le même résultat avec six commandes
# enchaînées.
#
# Essayons sur nos données : quelles sont les trois salles les plus vendues ?

# %%
command = "cut -d ';' -f 2 sales.csv | sort | uniq -c | sort -rn | head -n 3"
print(t("c12_shell_cmd", cmd=command))
with tempfile.TemporaryDirectory() as folder:
    Path(folder, "sales.csv").write_text("\n".join(c12.sales_lines(10_000)) + "\n")
    print(subprocess.run(command, shell=True, cwd=folder, capture_output=True, text=True).stdout)

# %% [markdown]
# Cinq programmes, dont aucun ne sait ce qu'est une salle de jazz. `sort` ne sait même pas que `uniq` existe. Leur force
# vient d'un contrat minuscule, partagé par tous : *des lignes de texte*. C'est la **composition** : quelques pièces simples,
# d'innombrables assemblages.
#
# ## 3. Le reversement de la nuit

# %%
c12.draw_settlement()

# %% [markdown]
# En Python, chaque filtre est une fonction de quelques lignes, et un signe `|` les relie comme dans un terminal.
#
# ```python
# @tester(needs=["venue", "amount"])
# def is_valid(r):
#     return r["amount"] is not None and r["venue"] in TERMS
#
# settlement = read_sales | parse | is_valid | is_paid | add_terms | compute_share | total_by_venue
# ```
#
# Remarquez ce que la forme interdit : un testeur renvoie *oui* ou *non*, il ne peut donc pas renvoyer autre chose à la
# place de l'enregistrement. Lançons une nuit de 10 000 ventes et regardons ce qui passe dans chaque tuyau.

# %%
result = c12.settlement.run(c12.sales_lines(10_000))
counts = {k: v for k, v in c12.settlement.counts.items() if k != "total_by_venue"}
fig, ax = plt.subplots(figsize=(8.8, 4))
roles = {f.name: f.role for f in c12.settlement.filters}
ax.barh(range(len(counts)), list(counts.values()), color=[c12.ROLE_COLOR[roles[n]] for n in counts])
for i, v in enumerate(counts.values()):
    ax.text(v + 80, i, fmt(v, 0), va="center", fontsize=9.5, color=INK2)
ax.set_yticks(range(len(counts)), [t(f"c12_f_{n}").replace("\n", " ") for n in counts])
ax.invert_yaxis()
ax.set_xlim(0, 11_200)
ax.set_xlabel(t("c12_records"))
ax.grid(axis="y", visible=False)
title(ax, t("c12_count_title"), t("c12_count_sub"))
fig.tight_layout()
plt.show()
for name, rejected in c12.settlement.rejected.items():
    print(t("c12_rejects", name=name, n=len(rejected)))

# %% [markdown]
# **Lecture.** Les barres ambre sont les testeurs : 208 lignes abîmées, puis 526 invitations gratuites. Les
# transformateurs, eux, ne perdent jamais rien : la barre garde la même longueur. Si demain « Valide ? » écarte 3 000
# lignes au lieu de 208, on saura tout de suite **où** regarder.
#
# Les lignes écartées ne sont pas effacées : elles partent dans une file « à vérifier ». Un testeur silencieux est l'une
# des fautes les plus coûteuses de ce style, car personne ne remarque ce qui n'arrive pas.

# %%
fig, ax = plt.subplots(figsize=(8.8, 4))
left = np.zeros(len(result))
for key, color in (("due", GREEN), ("fee", BLUE), ("tax", AMBER)):
    values = np.array([line[key] for line in result.values()]) / 100_000
    ax.barh(list(result), values, left=left, color=color, label=t(f"c12_{key}"))
    left += values
ax.invert_yaxis()
ax.grid(axis="y", visible=False)
ax.set_xlabel(t("c12_keuro"))
ax.set_xlim(0, 135)
ax.legend(loc="center right")
title(ax, t("c12_settle_title"), t("c12_settle_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Les montants sont calculés en **centimes entiers**, et la part de la salle est obtenue par soustraction. Ainsi, les trois
# morceaux redonnent toujours exactement le prix payé : pas un centime perdu dans les arrondis. Un test le vérifie.
#
# ## 4. Par lots ou au fil de l'eau
#
# On peut faire tourner les mêmes filtres de deux façons. **Par lots**, chaque filtre traite tout, puis passe l'ensemble
# au suivant. **Au fil de l'eau**, chaque enregistrement avance seul jusqu'au bout. Voici l'ordre réel des opérations,
# enregistré pendant l'exécution, pour quatre enregistrements et trois filtres.

# %%
c12.draw_trace()

# %% [markdown]
# **Lecture.** Le nombre dans chaque case est celui de l'enregistrement. Le travail total est le même : 12 opérations. Mais au
# fil de l'eau, le premier résultat sort après 3 opérations au lieu de 9. Et surtout, un seul enregistrement est en vie à
# un instant donné, ce qui change tout pour la mémoire.

# %%
sizes = [300, 1000, 3000, 10_000, 30_000]
fig, ax = plt.subplots(figsize=(8.4, 4.2))
for batch, color, key in ((True, BLUE, "batch"), (False, GREEN, "stream")):
    peak = [c12.peak_memory_kb(n, batch) for n in sizes]
    ax.plot(sizes, peak, color=color, marker="o", label=t(f"c12_{key}"))
ax.set(xscale="log", yscale="log", ylim=(1, 60_000), xlabel=t("c12_mem_x"), ylabel=t("c12_mem_y"))
ax.set_xticks(sizes, [fmt(n, 0) for n in sizes])
ax.set_yticks([1, 10, 100, 1000, 10_000], [fmt(n, 0) for n in (1, 10, 100, 1000, 10_000)])
ax.minorticks_off()
ax.legend(loc="center right", bbox_to_anchor=(1, 0.45))
title(ax, t("c12_mem_title"), t("c12_mem_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Par lots, la mémoire est proportionnelle au nombre de ventes : une grosse soirée de festival peut faire tomber le
# programme. Au fil de l'eau, elle reste de l'ordre de quelques kilo-octets, quel que soit le volume.
#
# | | Par lots | Au fil de l'eau |
# |---|---|---|
# | Mémoire | croît avec le volume | constante |
# | Premier résultat | à la fin | presque tout de suite |
# | Trier, comparer à la moyenne | naturel | impossible sans tout garder |
# | Reprendre après une erreur | relancer une étape, ses données sont là | il faut savoir où l'on en était |
#
# En pratique, on mélange : des lots de quelques centaines d'enregistrements, traités au fil de l'eau.
#
# ## 5. Réutiliser les filtres
#
# Le service commercial demande chaque matin les ventes par canal (web, mobile, guichet). Les quatre premiers filtres
# existent déjà et ne savent pas à quoi ils servent. Il n'en manque qu'un.

# %%
c12.draw_reuse()
for name, n in c12.report.run(c12.sales_lines(10_000)).items():
    print(t("c12_report_row", name=t(f"c12_{name}"), n=fmt(n, 0)))

# %% [markdown]
# ```python
# report = read_sales | parse | is_valid | is_paid | count_by_channel
# ```
#
# C'est la **modularité** propre à ce style : on ajoute, on retire, on remplace un filtre sans toucher aux autres. Pour
# comparer deux façons de calculer la taxe, il suffit de placer l'une à la place de l'autre.
#
# Cette liberté a un prix, celui de tout code partagé (chapitre 3). Si « Valide ? » devient plus strict pour les
# reversements, le rapport des ventes change aussi. Un filtre réutilisé a **plusieurs clients** : on le modifie avec les
# mêmes précautions qu'une porte publique de module.
#
# > **À retenir.** Un pipeline est une suite de filtres à tâche unique, reliés par des tuyaux à sens unique. Producteur,
# > transformateur, testeur, consommateur : le type d'un filtre se lit à ses flèches. Chaque tuyau est un point de mesure
# > gratuit. Au fil de l'eau, la mémoire ne dépend plus du volume. Et des contrats simples permettent de recomposer les
# > mêmes pièces pour un nouveau besoin.
#
# **Suite :** [cours 2, le goulet, les pannes et la gouvernance](12_lecture_2_bottleneck_and_governance.ipynb).
