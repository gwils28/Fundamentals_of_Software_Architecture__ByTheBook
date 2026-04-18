# %% [markdown]
# # Chapitre 26 - Cours 1 : quand la technique contredit le schéma
#
# [English version](../../en/26_architectural_intersections/26_lecture_1_technical_alignment.ipynb)
#
# Une architecture peut être excellente et échouer quand même. Le style est bien choisi, les décisions sont écrites, les schémas
# sont clairs... et la production s'effondre, parce que le code, les machines, la base de données ou la façon de livrer
# racontent une autre histoire. Le livre appelle **intersections** ces points de contact. Ce cours en étudie quatre, techniques :
# pour chacune, un désalignement concret, puis un moyen de le **détecter**.
#
# Plan :
# 1. Neuf points de contact
# 2. Implémentation : un cache qui remplit la mémoire
# 3. Implémentation : la structure du code
# 4. Implémentation : les contraintes
# 5. Infrastructure : l'élasticité en retard
# 6. Infrastructure : où placer les services
# 7. Données : topologie et type de base
# 8. Pratiques d'ingénierie : sait-on livrer cela ?
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 26. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch26_intersections as c26
from archkit.metrics import cycles, imports_graph
from archkit.plotting import set_style, title, BLUE, GREEN, RED, INK2
from archkit.sim import downtime_minutes
set_style()

# %% [markdown]
# ## 1. Neuf points de contact

# %%
c26.draw_hub()

# %% [markdown]
# Les flèches vont dans les deux sens : l'architecture impose des choses à son environnement, et celui-ci lui en impose. Quand
# les deux ne concordent pas, on peut bouger **l'un ou l'autre**. Se demander « lequel est le moins cher à changer ? » est
# souvent la vraie décision.
#
# ## 2. Implémentation : un cache qui remplit la mémoire
#
# « C'est un détail d'implémentation. » La phrase est parfois vraie. Voici un cas où elle coûte cher.
#
# Backbeat a choisi son architecture pour **tenir la foule**. L'équipe Commandes, elle, cherche à **répondre vite** : chaque
# instance garde en mémoire une copie de tous les paniers en cours. Plus aucun appel réseau, tout le monde est ravi. Chaque
# panier pèse 20 ko, chaque instance dispose de 2 Go.

# %%
buyers = np.linspace(1_000, 120_000, 240)
limit = c26.max_buyers(2.0)
fig, ax = plt.subplots(figsize=(9.2, 4.2))
ax.plot(buyers / 1000, c26.replicated_memory(buyers), color=BLUE)
ax.plot(buyers / 1000, c26.partitioned_memory(buyers), color=GREEN)
ax.axhline(2, color=RED, ls="--", lw=1.4)
ax.plot(limit / 1000, 2, "o", color=RED, ms=9, zorder=5)
ax.text(limit / 1000 + 2, 1.62, t("c26_mem_crash", n=fmt(limit, 0)), color=RED, fontweight="bold")
ax.text(2, 2.07, t("c26_mem_limit"), color=RED, fontsize=9.5)
ax.text(33, 1.42, t("c26_mem_rep"), color=BLUE, ha="right")
ax.text(118, 0.66, t("c26_mem_part"), color=GREEN, ha="right")
ax.set(xlabel=t("c26_mem_x"), ylabel=t("c26_mem_y"), ylim=(0, 3))
title(ax, t("c26_mem_title"), t("c26_mem_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À 75 000 acheteurs, *toutes* les instances débordent *en même temps*, puisqu'elles contiennent toutes la même chose.
# Ajouter des machines n'aide pas : chaque nouvelle machine reçoit, elle aussi, la copie complète. Un cache **réparti** (vert)
# reste stable : plus il y a d'instances, plus chacune porte une petite part.
#
# Les deux équipes avaient pris une bonne décision, mais au service de **deux objectifs différents**. Et le cache réparti a son
# prix : une partie des lectures repasse par le réseau (chapitre 16).
#
# **Comment le détecter ?** En communiquant l'objectif (« tenir 100 000 acheteurs ») avec la décision, et par un test de charge
# qui surveille la *mémoire par instance*, pas seulement le temps de réponse. Une fonction d'aptitude (chapitre 6) peut le
# vérifier à chaque livraison.
#
# ## 3. Implémentation : la structure du code
#
# Les composants logiques (chapitre 8) devraient se retrouver dans les répertoires et les imports. Sans contrôle, chacun ajoute un
# raccourci raisonnable : « Catalogue a juste besoin d'un chiffre de Commandes. » Lisons les imports de deux versions du code.

# %%
now, governed = c26.service_sources(c26.SHORTCUTS), c26.service_sources()
yes_no = {True: t("c26_yes"), False: t("c26_no")}
fig, axes = plt.subplots(1, 2, figsize=(12.4, 5))
c26.draw_structure(now, axes[0], t("c26_str_before"), t("c26_str_before_sub", v=len(c26.forbidden(now)),
                                                      c=yes_no[bool(cycles(imports_graph(now)))]))
c26.draw_structure(governed, axes[1], t("c26_str_after"), t("c26_str_after_sub", c=yes_no[bool(cycles(imports_graph(governed)))]))
fig.tight_layout()
plt.show()
for s in ("catalogue", "settlement"):
    print(t("c26_reach", s=t("c26_s_" + s), a=len(c26.reachable(governed, s)), b=len(c26.reachable(now, s))))

# %% [markdown]
# Quatre raccourcis suffisent pour que les cinq composants forment **un seul cycle**. Un changement dans Reversements ne pouvait
# gêner personne ; il peut désormais atteindre les quatre autres. On ne peut plus tester ni livrer un composant seul.
#
# Le contrôle qui a trouvé les flèches rouges tient en une idée : *imports trouvés* moins *imports autorisés*. C'est ce que font,
# en mieux, ArchUnit (Java), NetArchTest (.NET), PyTestArch (Python) ou TSArch (TypeScript). L'exercice B2 en écrit une version.
#
# | Gouverner la structure par un test | |
# |---|---|
# | Avantages | immédiat, objectif, à chaque commit ; la règle est lisible |
# | Inconvénients | la règle vieillit ; ne voit pas les appels réseau ni la réflexion |
# | À éviter | l'imposer sans l'expliquer : on obtient des contournements (chapitre 24) |
# | Alternatives | modules du langage, dépôts séparés, revue de code |
#
# ## 4. Implémentation : les contraintes
#
# Une **contrainte** est une restriction sans laquelle l'architecture n'atteint pas son but. Prenons le premier Backbeat : petit
# budget, base de données qui change toutes les semaines. L'architecture en couches (chapitre 10) convient... **à condition** que tout le
# SQL reste dans la couche de persistance et que l'on traverse les couches dans l'ordre.
#
# Renommons la colonne `held_until`. Le programme ci-dessous lit réellement 18 petits fichiers et cherche la colonne dans leur SQL.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 3.7))
c26.draw_layers(c26.layered_sources(True), "held_until", axes[0], t("c26_layers_ok"))
c26.draw_layers(c26.layered_sources(False), "held_until", axes[1], t("c26_layers_ko"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Le nombre de fichiers passe de 6 à 13, et surtout les **trois** couches sont touchées. Le style n'a pas changé de nom, le
# schéma non plus, mais l'avantage pour lequel on l'avait choisi a disparu.
#
# L'erreur la plus fréquente n'est pas l'indiscipline : c'est que **personne n'avait dit** que cette règle portait l'architecture.
# Une contrainte s'écrit avec sa raison, dans un ADR, et se vérifie par un test.
#
# ## 5. Infrastructure : l'élasticité en retard
#
# Le style choisi a quatre ou cinq étoiles en élasticité. Mais une étoile dit ce que l'architecture *permet*, pas ce que les machines *font*.
# Simulons l'ouverture du festival. Une instance sert 100 requêtes par seconde ; l'infrastructure observe la charge toutes les 30
# secondes et demande des instances, prêtes trois minutes plus tard.

# %%
times, traffic, capacity = c26.autoscale()
minutes = (times - 600) / 60
fig, ax = plt.subplots(figsize=(9.4, 4.2))
ax.fill_between(minutes, capacity, traffic, where=traffic > capacity, color=RED, alpha=0.3, lw=0)
ax.plot(minutes, traffic, color=BLUE)
ax.plot(minutes, capacity, color=GREEN)
ax.text(0.35, 6000, t("c26_as_traffic"), color=BLUE)
ax.text(6.2, 8650, t("c26_as_capacity"), color=GREEN)
ax.set(xlabel=t("c26_as_x"), ylabel=t("c26_as_y"), xlim=(-3, 15), ylim=(0, 10_000))
title(ax, t("c26_as_title"), t("c26_as_sub", x=fmt(c26.refused_share(traffic, capacity, times), 0, pct=True)))
fig.tight_layout()
plt.show()
cases = {"slow": {}, "fast": {"boot": 20.0}, "ready": {"ready_at": (540.0, 60)}, "half": {"ready_at": (540.0, 30), "boot": 20.0}}
for name, options in cases.items():
    x = c26.autoscale(**options)
    print(t("c26_as_row", name=t("c26_as_" + name), x=fmt(c26.refused_share(x[1], x[2], x[0]), 0, pct=True)))

# %% [markdown]
# **Lecture.** Le pic arrive en une seconde, la capacité trois minutes et demie plus tard. Plus de la moitié des requêtes des dix premières
# minutes sont refusées, alors que l'architecture est irréprochable. Des démarrages rapides aident beaucoup ; mais la seule solution complète est
# **prosaïque : préparer les machines avant**. Une ouverture de vente a un horaire connu.
#
# **Ce que le modèle ignore** : les clients refusés réessaient (ce qui aggrave le pic), la base de données doit suivre aussi, et les machines
# préparées coûtent de l'argent. Une file d'attente à l'entrée est une alternative élégante.
#
# ## 6. Infrastructure : où placer les services
#
# Le cloud ne règle pas tout : il ajoute des choix. Un achat enchaîne six appels. Faut-il tout mettre sur la même machine, ou séparer ?

# %%
fig, ax = plt.subplots(figsize=(8.8, 4.3))
points = c26.placements()
xs = [v[0] for v in points.values()]
ys = [downtime_minutes(v[1]) / 60 for v in points.values()]
ax.plot(xs, ys, color=INK2, lw=1, ls=":")
ax.scatter(xs, ys, s=130, color=BLUE, zorder=4)
for (name, _), x, y in zip(points.items(), xs, ys):
    right = name != "regions"
    ax.text(x * (1.25 if right else 0.8), y * (1.12 if right else 0.95), f"{t('c26_pl_' + name)}\n{fmt(x, 1)} ms, {fmt(y, 1)} h",
            ha="left" if right else "right", va="bottom" if right else "top", fontsize=9.5)
ax.set(xscale="log", yscale="log", xlim=(0.18, 420), ylim=(0.1, 200), xlabel=t("c26_pl_x"), ylabel=t("c26_pl_y"))
title(ax, t("c26_pl_title"), t("c26_pl_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Tout regrouper donne un réseau presque gratuit et 49 heures d'arrêt par an. Deux régions ramènent l'arrêt sous une demi-heure, mais
# ajoutent 180 ms à chaque achat. Pour Backbeat, **deux zones** est le bon milieu : 6 ms, une heure environ.
#
# Un désalignement classique : une grille en mémoire (chapitre 16), choisie pour sa vitesse, déployée sur deux régions « pour la sécurité ». Le
# réseau reprend alors tout ce que la mémoire avait donné. Seule une discussion avec l'équipe d'infrastructure permet de le voir ; c'est tout le sens
# de DevOps.
#
# ## 7. Données : topologie et type de base
#
# Deux questions distinctes. **Combien de bases, et qui y touche ?**

# %%
c26.draw_topologies()

# %% [markdown]
# | Topologie | S'aligne avec | Se désaligne avec |
# |---|---|---|
# | Une seule base | en couches, monolithe modulaire, services par domaine de petite taille | microservices : une table modifiée arrête tout le monde |
# | Par domaine | service-based, monolithe modulaire qui prépare un découpage | transactions fréquentes entre domaines |
# | Par service | microservices, événements | rapports qui joignent tout, cohérence immédiate exigée |
#
# Backbeat garde une base commune pour ses cinq services de domaine (chapitre 14) : c'est un choix *aligné*. La même base derrière quarante
# microservices serait un piège.
#
# **Quel type de base ?** Il doit s'accorder à la forme des données, aux lectures et écritures, et aux caractéristiques recherchées.
#
# | Chez Backbeat | Forme, accès | Type adapté | Pourquoi |
# |---|---|---|---|
# | Commandes, reversements | relations, cohérence stricte | relationnelle | transactions, jointures |
# | Blocages de sièges | clé (siège) → valeur, très rapide, courte durée | clé-valeur | lecture et écriture directes, passage à l'échelle |
# | Fiches des spectacles | documents variés, surtout lus | document | chaque salle décrit son spectacle à sa façon |
# | Journal des visites | énormément d'écritures, lectures par lots | colonnes larges | conçu pour écrire vite et beaucoup |
# | « Qui a aimé ceci a aimé... » | liens entre personnes et artistes | graphe | parcours de relations |
#
# Attention à l'enthousiasme : chaque type de base ajoute un système à sauvegarder, à surveiller et à apprendre. À quatre développeurs, une base
# relationnelle fait très bien les cinq. L'idée d'avoir plusieurs types (*polyglotte*) se mérite.
#
# **Comment le détecter ?** Deux services qui écrivent dans la même table ; des documents JSON relus en entier pour un seul champ ; des
# jointures refaites à la main dans le code.
#
# ## 8. Pratiques d'ingénierie : sait-on livrer cela ?
#
# Une architecture suppose des façons de travailler. Les microservices supposent que tout soit automatisé : machines, tests, livraisons. Comptons les
# heures.

# %%
n = np.arange(1, 41)
manual, automated = c26.release_hours(n)
fig, ax = plt.subplots(figsize=(8.8, 4.1))
ax.plot(n, manual, color=RED)
ax.plot(n, automated, color=GREEN)
ax.axhline(140, color=INK2, ls="--", lw=1.2)
ax.text(39.5, 148, t("c26_pr_person"), ha="right", fontsize=9, color=INK2)
ax.text(23.5, 300, t("c26_pr_manual"), color=RED, ha="right")
ax.text(39.5, 68, t("c26_pr_auto"), color=GREEN, ha="right")
ax.set(xlabel=t("c26_pr_x"), ylabel=t("c26_pr_y"), ylim=(0, 490), xlim=(0, 40.5))
title(ax, t("c26_pr_title"), t("c26_pr_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Avec trois services, livrer à la main coûte un peu *moins* cher (36 heures contre 41). Dès quatre, l'automatisation gagne ; à douze, une
# personne entière ne ferait que livrer ; à quarante, il en faudrait plus de trois. Le désalignement ne se voit pas le premier mois. Il arrive avec le
# douzième service.
#
# Deux précisions du livre utiles ici. Un **processus** (Scrum, réunions, rôles) n'est pas une **pratique d'ingénierie** (tests automatisés, intégration et
# livraison continues) : ce sont surtout les secondes qui doivent s'accorder à l'architecture. Et l'**agilité** est composite : maintenabilité,
# testabilité, déployabilité. Chacune se mesure, donc le désalignement se détecte :
#
# | On vise | On mesure | Signal d'alerte |
# |---|---|---|
# | Déployabilité | temps entre l'intégration et la production | plus d'un jour |
# | Testabilité | durée et stabilité des tests | on relance « pour voir » |
# | Maintenabilité | cycles, fichiers touchés par changement | la courbe monte |
#
# > **À retenir.** Un schéma ne protège de rien. Dites à l'équipe *quel objectif* sert la décision, écrivez les contraintes avec leur raison, et
# > vérifiez-les par des tests. Mesurez la mémoire, le retard des machines, la distance entre services. Choisissez la base selon la forme et l'usage des
# > données. Et n'adoptez pas un style que vous ne savez pas livrer.
#
# **Suite :** [cours 2, équipes, entreprise, métier et IA](26_lecture_2_organisation_and_business.ipynb).
