# %% [markdown]
# # Chapitre 6 - Cours 2 : gouverner avec des fonctions d'aptitude
#
# [English version](../../en/06_measuring_and_governing/06_lecture_2_fitness_functions.ipynb)
#
# Le [cours 1](06_lecture_1_measuring.ipynb) a donné des mesures. Mais une mesure dans un tableau de bord ne protège
# rien : il faut qu'elle **dise non** au bon moment. Ce cours écrit de vrais contrôles, les fait tourner sur une base de
# code miniature de Backbeat, les regarde échouer, puis corrige le code.
#
# Plan :
# 1. Gouverner, c'est tenir la barre
# 2. La fonction d'aptitude
# 3. Premier contrôle : pas de cycle
# 4. Deuxième contrôle : respecter les couches
# 5. Troisième contrôle : la distance à la séquence principale
# 6. Quatrième contrôle : un budget de temps de réponse
# 7. Cinquième contrôle : casser exprès
# 8. Tout réunir, sans devenir la police
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 6. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch06_measuring as c6
from archkit.metrics import cycles, imports_graph
from archkit.plotting import set_style, title, GREEN, AMBER, RED, INK
set_style()


def show_report(report):
    """Print the verdict of a fitness function."""
    key = "c6_ok" if report.ok else "c6_fail"
    print(t(key, name=report.name, why="; ".join(report.violations)))

# %% [markdown]
# ## 1. Gouverner, c'est tenir la barre
#
# « Gouvernance » vient d'un mot grec qui signifie *piloter un navire*. L'image est juste : on ne corrige pas le cap une
# fois par an, on tient la barre en permanence.
#
# Le problème est que la structure est **importante mais jamais urgente**. Le bouton cassé est urgent ; le cycle entre deux
# modules attendra. Il attend si bien qu'on le découvre deux ans plus tard. Simulons : 30 composants, 4 nouvelles
# dépendances par semaine, dont 15 % vont à contresens parce que quelqu'un était pressé. Trois politiques :
#
# - aucun contrôle ;
# - une **revue** toutes les 8 semaines, qui supprime les 5 plus anciennes mauvaises dépendances ;
# - un **contrôle automatique**, qui refuse immédiatement une dépendance créant un cycle.

# %%
weeks = np.arange(1, 53)
fig, ax = plt.subplots(figsize=(9.5, 4.4))
for mode, color, x, y in (("none", RED, 8, 22), ("review", AMBER, 29.5, 4), ("check", GREEN, 26, 1.1)):
    runs = np.mean([c6.erosion(mode, np.random.default_rng(s)) for s in range(200)], axis=0)
    ax.plot(weeks, runs, color=color)
    ax.text(x, y, t(f"c6_ero_{mode}"), color=color, fontweight="bold")
    print(t(f"c6_ero_{mode}"), "|", fmt(runs[25], 0), "|", fmt(runs[51], 0))
ax.set_ylim(-0.6, 31)
ax.set_xlim(1, 52)
ax.set_xlabel(t("c6_ero_x"))
ax.set_ylabel(t("c6_ero_y"))
title(ax, t("c6_ero_title"), t("c6_ero_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Sans contrôle, presque tous les composants finissent dans un même nœud en un an : modifier l'un oblige à
# penser aux autres. La revue nettoie, puis tout repart (les dents de scie), et chaque nettoyage est plus difficile, car
# d'autres dépendances se sont installées entre-temps. Le contrôle immédiat garde zéro par construction.
#
# Ce dernier résultat n'a rien de magique : le modèle suppose que le développeur trouve toujours une autre solution. En
# réalité, un refus **coûte** du temps, à un moment où l'on n'en a pas. C'est le vrai compromis : payer un peu chaque
# semaine, ou beaucoup un jour.
#
# ## 2. La fonction d'aptitude
#
# Le nom vient des algorithmes génétiques. Pour faire évoluer une population de solutions, il faut une fonction qui dise
# « celle-ci est meilleure que celle-là ». Neal Ford, Rebecca Parsons et Patrick Kua ont repris l'idée dans *Building
# Evolutionary Architectures* : une **fonction d'aptitude d'architecture** est **tout mécanisme** qui évalue objectivement
# une ou plusieurs caractéristiques d'architecture.
#
# *Tout mécanisme* : ce n'est pas un outil à installer, mais une façon de regarder ceux que l'on a déjà.

# %%
c6.draw_check_map()

# %% [markdown]
# Ces deux questions viennent du même livre : le contrôle porte-t-il sur un seul aspect ou sur plusieurs à la fois (la
# sécurité *et* la performance se gênent, il faut les tester ensemble) ? Se déclenche-t-il à un moment donné, ou
# surveille-t-il en permanence ?
#
# Une bonne fonction d'aptitude a trois qualités : elle est **objective** (deux personnes lisent le même verdict),
# **automatique** (personne n'a à y penser) et **expliquée** (le message dit *pourquoi* la règle existe).
#
# ## 3. Premier contrôle : pas de cycle
#
# Notre base de code miniature contient de vrais fichiers Python, en trois couches : `ui` (présentation), `biz` (métier),
# `data` (données). Voici la version 2. Quelqu'un a ajouté un prix de fidélité : le module des prix a besoin des achats
# passés, il importe donc les commandes. Or les commandes importaient déjà les prix.

# %%
v2, v3 = c6.HISTORY[1], c6.HISTORY[2]
print(v2["biz.pricing"])
print(cycles(imports_graph(v2)))      # the check itself: groups of modules that depend on each other
show_report(c6.no_cycles(v2))
show_report(c6.no_cycles(v3))
c6.draw_cycle()

# %% [markdown]
# **Pourquoi un cycle est-il grave ?** On ne peut plus tester, comprendre ni réutiliser l'un sans l'autre. Les deux modules
# n'en font plus qu'un, mais personne ne l'a décidé.
#
# **La correction** : ce que les deux partagent (les achats passés) part dans un troisième module, `biz.loyalty`, dont
# chacun peut dépendre sans dépendre de l'autre. Le contrôle repasse au vert.
#
# Le mécanisme est court : lire les `import` de chaque fichier, construire un graphe, chercher les groupes où chacun peut
# atteindre tous les autres (les *composantes fortement connexes*). JDepend en Java le faisait déjà il y a longtemps.
#
# ## 4. Deuxième contrôle : respecter les couches
#
# La règle de Backbeat : la présentation parle au métier, le métier parle aux données. En version 4, une page de vente
# ouvre directement la base, « parce que c'est plus rapide ».

# %%
for layer, used in c6.ALLOWED_LAYERS.items():
    print(layer, "->", ", ".join(sorted(used)))
v4 = c6.HISTORY[3]
show_report(c6.respects_layers(v4))
c6.draw_modules(v4, head=t("c6_lay_title"), sub=t("c6_lay_sub"), highlight=[("ui.sales", "data.sql")])

# %% [markdown]
# *(Pour alléger le dessin, une seule flèche représente l'accès de tous les modules métier à `data.store`.)*
#
# Toute la règle tient dans un dictionnaire : pour chaque couche, celles qu'elle peut utiliser. C'est le principe
# d'**ArchUnit** (Java) et de **NetArchTest** (.NET) : écrire la règle dans le langage des développeurs, à côté de leurs
# tests. Elle devient une documentation qui ne peut pas mentir.
#
# **Et si le raccourci était justifié ?** Un écran de statistiques peut avoir une bonne raison de lire la base. L'exception
# s'écrit alors *dans la règle*, avec un motif, et se voit en revue de code. Un contrôle sans procédure d'exception finit
# désactivé.
#
# ## 5. Troisième contrôle : la distance à la séquence principale
#
# Le [chapitre 3](../03_modularity/README.md) a présenté deux mesures d'un module : son **instabilité** $I$ (dépend-il
# surtout des autres, ou les autres dépendent-ils de lui ?) et son **abstraction** $A$. Un module dont tout le monde dépend
# devrait être abstrait ; un module dont personne ne dépend peut être concret. L'écart à cet équilibre est la distance
# $D = |A + I - 1|$. En version 7, quelqu'un range des classes techniques (cache, nouvel essai, horloge) dans `data.store`,
# le module le plus utilisé.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.5, 5), sharey=True)
c6.draw_main_sequence(axes[0], c6.HISTORY[6], t("c6_ms_title", v=7), t("c6_ms_sub7"))
c6.draw_main_sequence(axes[1], c6.HISTORY[8], t("c6_ms_title", v=9), t("c6_ms_sub9"))
axes[1].set_ylabel("")
fig.tight_layout()
plt.show()
for v in (7, 8, 9):
    print(f"v{v}", end=" ")
    show_report(c6.near_main_sequence(c6.HISTORY[v - 1]))

# %% [markdown]
# **Lecture.** À gauche, `data.store` tombe en bas à gauche, la « zone de douleur » : très utilisé et très concret, donc
# difficile à changer. La **version 8** est instructive : la première idée de correction a été de créer un module
# `data.tools` pour y mettre les classes. Le contrôle échoue encore ! Le problème a seulement changé d'adresse. La version 9
# place ces classes à l'intérieur du seul module qui s'en sert, et tout rentre dans la bande.
#
# Prudence tout de même : cette mesure est la plus discutable des quatre. Sur de petits modules, une classe de plus fait
# tout basculer, et beaucoup de langages n'utilisent guère de classes abstraites. Backbeat a choisi une tolérance large
# (0,7), pour repérer les cas francs et ne pas embêter les autres.
#
# ## 6. Quatrième contrôle : un budget de temps de réponse
#
# Les trois premiers contrôles lisent le code. Celui-ci **exécute** le système. Backbeat s'accorde 500 ms pour un achat au
# 95e centile, et répartit cette somme entre les étapes, comme un budget de famille. Une nouvelle version calcule le prix
# siège par siège, avec une requête à chaque fois.

# %%
before = c6.within_budget(c6.purchase_steps(20_000, np.random.default_rng(2), grouped=False))
after = c6.within_budget(c6.purchase_steps(20_000, np.random.default_rng(2)))
names, limits = list(c6.BUDGET_MS) + ["total"], list(c6.BUDGET_MS.values()) + [c6.TOTAL_BUDGET_MS]
fig, axes = plt.subplots(1, 2, figsize=(13, 4.5), gridspec_kw={"width_ratios": [1.2, 1]})
for dy, (seen, total, report), color, key in ((-0.2, before, AMBER, "before"), (0.2, after, GREEN, "after")):
    axes[0].barh(np.arange(6) + dy, [*seen.values(), total], 0.36, color=color, label=t(f"c6_lat_{key}"))
    show_report(report)
for y, limit in enumerate(limits):
    axes[0].plot([limit, limit], [y - 0.45, y + 0.45], color=INK, lw=2.4)
axes[0].set_yticks(range(6), [t(f"bb_{n}") for n in names[:-1]] + [t("c6_lat_total")])
axes[0].invert_yaxis()
axes[0].legend(loc="upper right")
axes[0].set_xlabel(t("c6_ms"))
title(axes[0], t("c6_lat_title"), t("c6_lat_sub"))
samples = [20, 50, 100, 200, 500, 1000, 2000]
for limit, color in ((430, RED), (500, GREEN)):
    rate = [100 * c6.false_alarm_rate(n, limit, np.random.default_rng(3), 500) for n in samples]
    axes[1].plot(samples, rate, color=color, marker="o", label=t("c6_fal_limit", v=limit))
    print(limit, "|", " ".join(fmt(r, 1) for r in rate))
axes[1].set_xscale("log")
axes[1].set_xticks(samples, [fmt(n, 0) for n in samples])
axes[1].minorticks_off()
axes[1].legend()
axes[1].set_xlabel(t("c6_fal_x"))
axes[1].set_ylabel(t("c6_fal_y"))
title(axes[1], t("c6_fal_title"), t("c6_fal_sub"))
fig.tight_layout()
plt.show()
print(fmt(sum(after[0].values()), 0), "|", fmt(after[1], 0))

# %% [markdown]
# **Lecture, à gauche.** Le total dépasse (523 ms), et le détail désigne aussitôt le coupable : les prix, 176 ms pour un
# budget de 40. Avec une seule requête groupée, tout repasse sous les traits. Sans budget par étape, on aurait seulement su
# que « c'est lent ».
#
# Un piège de calcul : les 95es centiles **ne s'additionnent pas**. La somme des étapes donne 486 ms, le total mesuré
# 419 ms, car il est rare que toutes les étapes soient lentes en même temps. On peut donc distribuer un peu plus que le
# total.
#
# **Lecture, à droite.** Une version saine peut échouer par malchance. Avec un seuil à 430 ms, tout près de la vraie valeur,
# un contrôle sur cinq échoue sans raison ; même avec 1 000 mesures, il reste environ 5 % de fausses alarmes. Avec un seuil à
# 500 ms, elles sont déjà rares avec 50 mesures. Une équipe qui reçoit trop de fausses alarmes relance le contrôle « jusqu'à
# ce qu'il passe », et la règle est morte.
#
# ## 7. Cinquième contrôle : casser exprès
#
# Quand Netflix a déménagé dans le cloud d'Amazon, ses architectes ont perdu la maîtrise des machines. Leur réponse a été
# le **Chaos Monkey** : un programme qui arrête des machines au hasard, *en production*, pour que les pannes deviennent une
# routine et non une surprise. D'autres « singes » ont suivi, pour ralentir les réponses, simuler la perte d'une région,
# chercher des failles, éteindre des services oubliés. La discipline s'appelle désormais le **génie du chaos**.
#
# Faisons-le sur le papier : arrêtons chaque module de Backbeat, l'un après l'autre, et testons quatre parcours.

# %%
plain, soft = c6.chaos_matrix(), c6.chaos_matrix(fallbacks=True)
fig, axes = plt.subplots(1, 2, figsize=(12.5, 5), sharey=True)
c6.draw_chaos(axes[0], plain, t("c6_cha_t0"))
c6.draw_chaos(axes[1], soft, t("c6_cha_t1"))
fig.tight_layout()
plt.show()
print((plain == 0).sum(), (soft == 0).sum())

# %% [markdown]
# **Lecture.** À gauche, une panne du service d'**e-mails** empêche d'acheter un billet. Personne ne l'avait voulu ;
# l'expérience le révèle. À droite, quelques solutions de repli : catalogue et prix gardés en mémoire quelques minutes, billets
# et e-mails envoyés plus tard, contrôle des entrées possible sans réseau. Les cases rouges passent de 12 à 6. Les six
# restantes sont le cœur du métier : sans paiement ni placement, vendre n'a pas de sens.
#
# **Précautions.** Une expérience de chaos commence hors production, avec une hypothèse écrite (« l'achat continue sans les
# e-mails »), une petite portée et un bouton d'arrêt. Provoquer une panne sans savoir l'observer n'apprend rien. Et le repli a
# son propre risque : vendre à un prix périmé, donc une décision à prendre **avec le métier**.
#
# ## 8. Tout réunir, sans devenir la police
#
# Rejouons toute l'histoire de la base de code. À chaque version, les quatre contrôles statiques tournent.

# %%
c6.draw_history()

# %% [markdown]
# **Lecture.** Quatre erreurs différentes, quatre contrôles différents : aucun ne remplace les autres. Chaque rouge a été
# corrigé **dans l'heure**, quand l'auteur avait encore le code en tête. Et la version 8 montre qu'un contrôle peut refuser
# une correction de façade.
#
# | | Avantages | Inconvénients |
# |---|---|---|
# | **Fonctions d'aptitude** | immédiates, impartiales, documentent la règle | coût d'écriture, ne voient que le mesurable, peuvent être contournées |
# | **Revue de code** | comprend l'intention, transmet le savoir | tardive, fatigue, dépend du relecteur |
# | **Comité d'architecture** | vue d'ensemble | lent, coupé du code, vite perçu comme une police |
#
# **Quand s'en passer ?** Un prototype jetable, une équipe de deux personnes, une règle que l'on n'a jamais vue violée : le
# contrôle coûterait plus que le problème. Commencez par **une** règle, celle dont la violation vous a déjà fait mal.
#
# **Sur un vieux code**, activer une règle fait apparaître 300 violations, et tout le monde se décourage. On fige alors la
# liste et l'on refuse seulement les **nouvelles** : c'est le *cliquet* (exercice B4).
#
# **La bonne image** est celle de la liste de contrôle des pilotes, popularisée par le chirurgien Atul Gawande : elle
# n'existe pas parce que les pilotes sont incompétents, mais parce qu'un expert pressé oublie des évidences.
#
# **Perspectives.** La même idée gagne l'infrastructure (des règles qui refusent un serveur mal configuré), les coûts et la
# sécurité. La limite demeure : *la règle la plus importante est souvent celle qu'on ne sait pas écrire*. « Ce module a-t-il
# un sens pour le métier ? » reste une question pour des humains.
#
# > **À retenir.** Gouverner, c'est faire respecter ce qui est important sans attendre que cela devienne urgent. Une fonction
# > d'aptitude est tout mécanisme qui juge objectivement une caractéristique : lecture du code, mesure, alarme, panne
# > provoquée. Elle doit échouer au moins une fois sous vos yeux, laisser de la marge au hasard, expliquer sa raison d'être
# > et prévoir l'exception.
#
# **Suite :** [exercices](06_exercises.ipynb), puis [chapitre 7, la portée des caractéristiques](../07_scope_of_characteristics/README.md).
