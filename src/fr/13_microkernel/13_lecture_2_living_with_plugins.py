# %% [markdown]
# # Chapitre 13 - Cours 2 : faire vivre un micronoyau
#
# [English version](../../en/13_microkernel/13_lecture_2_living_with_plugins.ipynb)
#
# Le cours 1 a construit un cœur et ses greffons. Reste à les faire vivre : où mettre les données, que déployer dans
# le cloud, ce qui tourne mal, comment le détecter, et quand choisir un autre style.
#
# Plan :
# 1. Les données : qui lit quoi
# 2. Le cloud et la distance
# 3. Pourquoi un seul quantum
# 4. Premier risque : le cœur volatil
# 5. Deuxième risque : les dépendances entre greffons
# 6. Gouvernance : trois contrôles automatiques
# 7. Les équipes
# 8. La fiche du style, et quand le choisir
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 13. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import ch13_microkernel as c13
from archkit import styles
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, PLUM, RED, INK, INK2, PRIMARY
set_style()

# %% [markdown]
# ## 1. Les données : qui lit quoi
#
# Un micronoyau a le plus souvent **une seule base**, lue et écrite par le cœur. Un greffon a besoin de données ? Le
# cœur les lui **passe en paramètre**. Un greffon peut aussi avoir sa propre réserve, qu'il est seul à lire.

# %%
c13.fig_data()

# %% [markdown]
# **Lecture.** Si le greffon de l'Aréna lisait directement la table des ventes (trait rouge), renommer une colonne
# casserait l'Aréna. Avec 150 salles, plus personne n'oserait toucher au schéma. En passant par le cœur, un changement
# de table n'affecte que le cœur.
#
# **Le compromis.** Il faut deviner ce dont les greffons auront besoin. Trop peu : ils réclament sans cesse un champ
# de plus, et le contrat bouge. Trop : on leur donne toute la commande, et le contrat devient une copie de la base.
# Bonne question de départ : *que faudrait-il dire par téléphone à la salle pour qu'elle donne son prix ?*
#
# ## 2. Le cloud et la distance
#
# Un monolithe offre peu de découpes pour le cloud. Trois options, à lire en cherchant **où passe le réseau**.

# %%
c13.fig_cloud()

# %% [markdown]
# La troisième option séduit : le cœur reste sur le site du client, les greffons se mettent à jour dans le cloud. Mais
# les greffons sont sollicités souvent, et chaque appel transporte des données. Mesurons, avec 40 ms de travail pour le
# cœur et trois distances possibles (durées inventées, mais d'un ordre de grandeur courant).

# %%
calls = np.arange(1, 13)
fig, ax = plt.subplots(figsize=(8.6, 4.4))
for link, color, dy in (("over_internet", PLUM, 0), ("same_cloud", BLUE, 10), ("local", GREEN, -9)):
    p95 = [np.percentile(c13.sale_latency(k, link, np.random.default_rng(1)), 95) for k in calls]
    ax.plot(calls, p95, color=color, marker="o")
    ax.annotate(t(f"c13_link_{link}"), (12, p95[-1]), xytext=(8, dy), textcoords="offset points", color=color,
                va="center", fontsize=9.5)
ax.set(xlabel=t("c13_lat_x"), ylabel=t("c13_ms"), ylim=(0, 540), xlim=(0.5, 15.8), xticks=calls)
title(ax, t("c13_lat_title"), t("c13_lat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Dans le même processus, le nombre d'appels est indolore. À travers internet, un seul appel fait déjà
# passer le 95e centile de 62 à environ 113 ms, et douze appels le portent à près d'une demi-seconde. Le réseau interne
# reste supportable : environ 89 ms pour douze appels.
#
# Deux parades : **regrouper** (un seul appel qui rend prix et code), ou **ne pas attendre** (message asynchrone quand
# la réponse n'est pas nécessaire tout de suite, par exemple pour prévenir la salle).
#
# ## 3. Pourquoi un seul quantum
#
# Un **quantum** d'architecture est une partie du système qui se déploie seule et qui a ses propres qualités de
# service (chapitre 7). On pourrait croire que des greffons à distance créent plusieurs quanta. Non : toute demande
# entre par le cœur. Vérifions en ajoutant des serveurs au seul greffon.

# %%
servers = np.arange(1, 11)
measured = [c13.remote_throughput(k, np.random.default_rng(2)) for k in servers]
fig, ax = plt.subplots(figsize=(8.6, 4.2))
ax.plot(servers[:8], servers[:8] / 0.040, color=AMBER, ls="--", lw=1.4)
ax.axhline(160, color=GREEN, ls="--", lw=1.4)
ax.plot(servers, measured, color=INK, marker="o")
ax.text(1.0, 166, t("c13_thr_core", n=160), color=GREEN, fontsize=9.5)
ax.text(6.9, 184, t("c13_thr_plugin"), color=AMBER, fontsize=9.5, ha="right")
ax.text(10, 146, t("c13_thr_real"), color=INK, fontsize=9.5, ha="right")
ax.set(xlabel=t("c13_thr_x"), ylabel=t("c13_thr_y"), ylim=(0, 215), xticks=servers)
title(ax, t("c13_thr_title"), t("c13_thr_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Le débit suit d'abord la capacité du greffon (25 ventes par seconde et par serveur), puis se heurte à
# celle du cœur : 160. Au-delà de sept serveurs, on paie sans rien gagner. De même pour les pannes : si le cœur tombe,
# aucun greffon n'est joignable. **La partie commune impose ses limites à tout le reste.** Le modèle est même généreux :
# il suppose que le cœur est libre pendant que le greffon travaille.
#
# ## 4. Premier risque : le cœur volatil
#
# Tout l'intérêt du style repose sur un pari : *les changements tomberont dans les greffons*. Que se passe-t-il si le
# pari est perdu ? Comptons, avec des coûts inventés : écrire un changement prend 1 jour, tester une salle un quart de
# jour. Un changement dans un greffon oblige à tester une salle ; un changement du cœur, toutes. Et une fois sur deux,
# le changement du cœur modifie aussi le contrat : une demi-journée de plus par greffon à adapter.

# %%
VENUES = 30
parts = np.linspace(0, 1, 21)
costs = np.array([c13.change_cost(p, VENUES, np.random.default_rng(3)) for p in parts])
flip = c13.tipping_core_part(VENUES)
fig, ax = plt.subplots(figsize=(8.6, 4.4))
ax.plot(parts, costs[:, 0], color=GREEN, marker="o")
ax.plot(parts, costs[:, 1], color=BLUE)
ax.axvline(flip, color=INK2, ls="--", lw=1)
ax.text(flip + 0.015, 1.0, t("c13_vol_flip", p=fmt(flip, 0, pct=True)), color=INK2, fontsize=9.5)
ax.text(0.02, 9.1, t("c13_one_function"), color=BLUE, fontsize=9.5)
ax.text(0.72, 10.8, t("c13_with_plugins"), color=GREEN, fontsize=9.5)
ax.xaxis.set_major_formatter(lambda x, _: fmt(x, 0, pct=True))
ax.set(xlabel=t("c13_vol_x"), ylabel=t("c13_vol_y"), ylim=(0, 17.5))
title(ax, t("c13_vol_title"), t("c13_vol_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Quand rien ne touche le cœur, un changement coûte 1,25 jour au lieu de 8,5. L'avantage fond à mesure que
# le cœur bouge, et s'inverse vers 49 %. Au-delà, le micronoyau est **pire** que la fonction unique, car le contrat
# multiplie les adaptations. La position exacte dépend de nos coûts ; l'existence d'un point de bascule, non.
#
# **Que faire d'un cœur volatil ?** Regarder *ce qui* change. Une règle de salle qui a fui ? La repousser dans un
# greffon. Un pan entier du métier encore mal compris ? Attendre qu'il se stabilise avant de le figer. Le métier change
# partout, tout le temps ? Ce style n'est pas le bon.
#
# ## 5. Deuxième risque : les dépendances entre greffons
#
# Un greffon qui ne dépend que du contrat se branche et se débranche sans conséquence. Mais que se passe-t-il quand
# plusieurs greffons s'appuient sur une même bibliothèque, chacun avec ses exigences de version ? Le cœur ne peut
# souvent en charger **qu'une**. Supposons dix versions publiées, et des greffons qui en acceptent chacun quatre à la
# suite, tirées au hasard.

# %%
counts = np.arange(1, 16)
shares = [c13.common_version_share(k, np.random.default_rng(4)) for k in counts]
fig, ax = plt.subplots(figsize=(8.6, 4.2))
ax.bar(counts, shares, color=[GREEN if s > 0.5 else RED for s in shares], width=0.7)
for k, s in zip(counts, shares):
    ax.text(k, s + 0.02, fmt(s, 0, pct=True), ha="center", fontsize=8.5, color=INK2)
ax.yaxis.set_major_formatter(lambda x, _: fmt(x, 0, pct=True))
ax.set(xlabel=t("c13_dep_x"), ylabel=t("c13_dep_y"), ylim=(0, 1.1), xticks=counts)
ax.grid(axis="x", visible=False)
title(ax, t("c13_dep_title"), t("c13_dep_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À trois greffons, la compatibilité tient déjà du pile ou face (48 %). À dix, elle est presque
# impossible (2 %). La réalité est un peu moins sombre, car les éditeurs visent souvent les versions récentes au lieu
# de les tirer au hasard. Mais la tendance reste : c'est le fameux *enfer des dépendances*, que connaissent tous ceux
# qui ont installé beaucoup d'extensions dans un même outil.
#
# | Situation | Réponse |
# |---|---|
# | Deux greffons partagent dix lignes de code | dupliquer ; dix lignes copiées valent mieux qu'un lien |
# | Ils partagent une vraie notion stable | la faire entrer dans le contrat, donc dans le cœur |
# | Chacun veut sa version d'une bibliothèque | isoler : un chargeur, un processus ou un service par greffon |
# | L'un n'a aucun sens sans l'autre | en faire **un seul** greffon, ou déclarer la dépendance et laisser le registre la vérifier |
#
# ## 6. Gouvernance : trois contrôles automatiques
#
# Une **fonction d'aptitude** (*fitness function*) est un test qui vérifie une qualité de l'architecture
# (chapitre 6). En voici trois, faites pour ce style.
#
# ### La structure : qui importe qui
#
# Règle : un greffon n'importe que le contrat, et le cœur n'importe aucun greffon. On lit les imports dans un dépôt
# miniature où deux raccourcis ont été glissés.

# %%
for rule, a, b in c13.structure_violations(c13.SOURCES):
    print(t("c13_viol", rule=t(f"c13_{rule}"), a=a, b=b))

# %% [markdown]
# ### Le comportement : les tests de contrat
#
# Une signature respectée ne garantit pas un bon comportement. Les **tests de contrat** posent les mêmes questions à
# tous les greffons : montants en centimes entiers ? total jamais négatif ? même réponse si l'on demande deux fois ?
# codes d'accès tous différents ? On les joue sur 60 demandes, dont des cas limites (prix nul, zone inconnue).

# %%
subjects = {t(f"c13_v_{v}"): cls() for v, cls in c13.PLUGINS.items()}
subjects[t("c13_vendor_short")] = c13.VendorAdapter(c13.VendorTurnstile())
subjects[t("c13_beta")] = c13.BetaVenue()
reports = [c13.contract_report(p) for p in subjects.values()]
grid = np.array([list(r.values()) for r in reports], int)
fig, ax = plt.subplots(figsize=(8.2, 4.8))
ax.pcolormesh(grid, cmap=ListedColormap(["#F2DAD8", PRIMARY[100]]), edgecolors="white", lw=3, vmin=0, vmax=1)
for (i, j), ok in np.ndenumerate(grid):
    ax.text(j + 0.5, i + 0.5, t("c13_ok") if ok else t("c13_ko"), ha="center", va="center",
            color=PRIMARY[800] if ok else RED, fontweight="normal" if ok else "bold")
ax.set_xticks(np.arange(4) + 0.5, [t(f"c13_check_{c}") for c in reports[0]])
ax.set_yticks(np.arange(len(subjects)) + 0.5, list(subjects))
ax.invert_yaxis()
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c13_test_title"), t("c13_test_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Le greffon en chantier échoue sur deux points, on s'y attendait. Plus intéressant : **Harbour Hall et
# City Arena, déjà en service, échouent aussi**. Une invitation gratuite au balcon reçoit la remise du balcon, et son
# prix devient négatif : Backbeat devrait de l'argent au spectateur ! Le défaut était déjà dans la fonction unique du
# cours 1. Personne ne le voyait, faute de poser la même question à toutes les salles. Nous le corrigerons dans les
# exercices.
#
# ### Le temps : le journal des commits
#
# Aucun outil d'analyse de code ne voit un cœur volatil : il faut regarder **l'histoire**. Ici, un journal simulé de
# dix-huit mois. Pendant neuf mois, tout va bien. Ensuite, l'équipe prend l'habitude de glisser des règles dans le cœur.

# %%
core, plugins = c13.commit_history(np.random.default_rng(5))
share = c13.core_share(core, plugins)
months, limit = np.arange(1, 19), 0.25
alarm = months[np.nanargmax(share > limit)]
fig, ax = plt.subplots(figsize=(8.8, 4.2))
ax.bar(months, core / (core + plugins), color=PRIMARY[200], width=0.75)
ax.plot(months, share, color=GREEN, marker="o")
ax.axhline(limit, color=RED, ls="--", lw=1.2)
ax.text(0.5, limit + 0.012, t("c13_churn_limit", p=fmt(limit, 0, pct=True)), color=RED, fontsize=9.5)
ax.axvline(9.5, color=INK2, ls=":", lw=1.2)
ax.text(9.3, 0.44, t("c13_churn_drift"), ha="right", fontsize=9.5, color=INK2)
ax.annotate(t("c13_churn_alarm", m=alarm), (alarm, share[alarm - 1]), xytext=(11.6, 0.46), fontsize=9.5,
            color=RED, ha="center", arrowprops=dict(arrowstyle="->", color=RED))
ax.yaxis.set_major_formatter(lambda x, _: fmt(x, 0, pct=True))
ax.set(xlabel=t("c13_churn_x"), ylabel=t("c13_churn_y"), xticks=months)
title(ax, t("c13_churn_title"), t("c13_churn_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Les barres donnent chaque mois, la courbe lisse sur trois mois. La dérive commence au dixième mois,
# l'alerte se déclenche au douzième. Le lissage retarde un peu l'alerte, mais évite de sonner pour un seul mois agité (le sixième).
# Le seuil de 25 % n'a rien d'universel : il se choisit à partir de l'histoire du projet. Et l'alerte n'accuse
# personne, elle ouvre une conversation : *quelle règle est entrée dans le cœur, et pourquoi ?*
#
# ## 7. Les équipes
#
# Le découpage naturel suit celui du système : une équipe pour le cœur, d'autres pour les greffons.

# %%
c13.fig_teams()

# %% [markdown]
# - Les équipes **alignées sur un flux** de valeur livrent la vente (le cœur) ou les règles des salles.
# - L'équipe de **sous-système compliqué** s'occupe d'un sujet pointu, ici le matériel de contrôle d'accès, derrière
#   le contrat. Personne d'autre n'a besoin de le comprendre.
# - L'équipe **facilitante** profite du style : une expérience est un greffon que l'on branche pour quelques salles.
# - L'équipe **plateforme** joue son rôle habituel dans un monolithe : déploiement, supervision.
#
# **Le piège :** l'équipe du cœur devient un guichet. Si chaque greffon attend d'elle un champ de plus dans le contrat,
# les autres équipes font la queue. C'est encore le symptôme d'un contrat trop pauvre, ou d'un cœur trop volatil.
#
# ## 8. La fiche du style, et quand le choisir

# %%
styles.scorecard("microkernel", compare="layered")

# %% [markdown]
# **Pourquoi ces notes ?**
#
# - **Simplicité 4, coût minimal** : un seul déploiement, une seule base. Un point de moins que les couches, à cause
#   du contrat et de l'indirection.
# - **Modularité, maintenabilité, déployabilité, évolutivité à 3** : les greffons isolent les changements, *si* le
#   changement tombe dans un greffon. Notre courbe du cœur volatil montre pourquoi ce n'est pas 5.
# - **Réactivité 3** : pas de réseau, et l'on peut débrancher ce qui ne sert pas.
# - **Scalabilité, élasticité, tolérance aux pannes à 1** : tout passe par le cœur, donc par un seul quantum.
# - **Partitionnement mixte** : c'est le seul style à la fois technique (cœur contre greffons) et par domaine (un
#   greffon par salle). Les auteurs parlent d'**isomorphisme** entre domaine et architecture quand la forme du
#   problème et celle du style se superposent : « même chose partout, sauf ici » appelle un cœur et des greffons.
#
# | Le choisir si | L'éviter si |
# |---|---|
# | le même déroulement se décline par client, pays, salle, appareil | chaque client a un déroulement différent |
# | le produit s'installe chez le client et doit s'adapter | la charge explose et doit être absorbée par morceaux |
# | des tiers doivent pouvoir l'étendre | le métier est encore flou : on ne sait pas ce qui varie |
# | petite équipe, petit budget | la disponibilité exige d'isoler les pannes |
#
# **Exemples connus.** Les environnements de développement comme Eclipse, Jenkins et ses extensions, Jira, les
# navigateurs. Et des applications métier : déclaration d'impôts (chaque formulaire annexe est un greffon) ou
# traitement de sinistres d'assurance (chaque juridiction a ses règles).
#
# **Alternatives.** Pour peu de variantes simples, un **fichier de configuration** suffit : un taux de taxe n'est pas
# un greffon. Un **moteur de règles** laisse des experts du métier écrire les règles, au risque de créer un second
# langage que personne ne maîtrise. À l'opposé, quand les variantes deviennent de vrais produits, des **services
# séparés** (chapitre 14) rendent chacun indépendant.
#
# **Perspectives.** L'idée se marie bien aux autres styles : un service de domaine peut être un petit micronoyau.
# C'est le chemin de Backbeat : le chapitre suivant découpe l'application en services, et les greffons de salle
# suivront le service des ventes.
#
# > **À retenir.** Le micronoyau est un pari sur l'endroit où tomberont les changements. On le gagne avec un cœur
# > stable, des greffons indépendants et un contrat testé. On le surveille en regardant les imports, le comportement et
# > l'histoire des commits. Il reste un monolithe : simple et bon marché, mais limité par son cœur.
#
# **Suite :** [exercices](13_exercises.ipynb), puis
# [chapitre 14, l'architecture basée sur des services](../14_service_based/README.md).
