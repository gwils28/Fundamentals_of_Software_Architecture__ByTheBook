# %% [markdown]
# # Chapitre 14 - Cours 2 : données, pannes et évolution
#
# [English version](../../en/14_service_based/14_lecture_2_data_failures_evolution.ipynb)
#
# Le cours 1 a présenté l'avantage : des services qui se déploient seuls et partagent leurs données. Ce cours regarde le
# revers, la base commune, puis ce que le style apporte face aux pannes et à la charge, et enfin comment le surveiller
# et le faire évoluer.
#
# Plan :
# 1. Trois topologies de données
# 2. Changer le schéma sans tout redéployer
# 3. Pourquoi une douzaine de services au plus
# 4. Combien de quanta ?
# 5. Les pannes
# 6. La charge et le cloud
# 7. Gouvernance : deux contrôles
# 8. Les équipes
# 9. La fiche du style, et la suite du chemin
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 14. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import ch14_service_based as c14
from archkit import styles
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, INK, INK2, NEUTRAL, PRIMARY, SEQ, BG
set_style()

# %% [markdown]
# ## 1. Trois topologies de données

# %%
c14.fig_databases()

# %% [markdown]
# **Lecture.** De gauche à droite, l'autonomie augmente et le confort diminue.
#
# | | Partagée | Par groupe de domaines | Une par service |
# |---|---|---|---|
# | Lire la donnée d'un autre | une jointure SQL | jointure dans le groupe, copie ou appel ailleurs | un appel, ou une copie |
# | Transaction | sur tout le schéma | dans le groupe | dans le service |
# | Changer une table | peut toucher tout le monde | touche le groupe | ne touche que le service |
# | Panne de la base | tout s'arrête | un groupe s'arrête | un service s'arrête |
#
# **Règle pratique.** Ne séparer une base que si les autres services n'ont pas besoin de ses données, ou si une copie un
# peu ancienne leur suffit. Dans ce style, partager une table est en général préférable à appeler un service. Finance est
# une bonne candidate : elle lit les ventes de la veille, une copie nocturne lui convient.
#
# ## 2. Changer le schéma sans tout redéployer
#
# Chaque service contient des classes qui représentent les tables : les **entités**. On les met souvent dans une
# bibliothèque commune. C'est là qu'un piège attend. Comparons deux organisations quand une colonne est ajoutée à la
# table des sièges.

# %%
c14.fig_libraries()

# %% [markdown]
# **Lecture.** À gauche, l'antipatron : une bibliothèque unique. Toute modification la change, donc oblige à reconstruire
# et redéployer **les cinq services**, y compris Finance, qui ne regarde jamais un siège. À droite, le schéma est
# découpé en parties **logiques** (la base reste unique), et chaque partie a sa bibliothèque. Seuls Placement et Ventes
# sont touchés.
#
# Un bénéfice discret : la dépendance devient **lisible**. Il suffit de regarder quelles bibliothèques un service
# importe pour savoir, *avant* de changer une table, qui prévenir.

# %%
parts, names = list(c14.CHANGES), list(c14.USES)
grid = np.array([[p in c14.USES[s] for p in parts] for s in names], int)
one, many = c14.redeployment_history(np.random.default_rng(3))
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
axes[0].pcolormesh(grid, cmap=ListedColormap([NEUTRAL[100], PRIMARY[200]]), edgecolors="white", lw=3)
for i, j in np.argwhere(grid):
    axes[0].text(j + 0.5, i + 0.5, t("c14_use_yes"), ha="center", va="center", fontsize=9, color=PRIMARY[800])
axes[0].set_xticks(np.arange(len(parts)) + 0.5, [t(f"c14_part_{p}") for p in parts])
axes[0].set_yticks(np.arange(len(names)) + 0.5, [t(f"c14_s_{s}") for s in names])
axes[0].invert_yaxis()
axes[0].tick_params(length=0)
axes[0].grid(False)
axes[0].spines[:].set_visible(False)
n = np.arange(1, 101)
axes[1].plot(n, one, color=RED)
axes[1].plot(n, many, color=GREEN)
axes[1].text(60, 375, t("c14_hist_one", n=one[-1]), color=RED, ha="right", fontsize=9.5)
axes[1].text(98, 120, t("c14_hist_many", n=many[-1]), color=GREEN, ha="right", fontsize=9.5)
axes[1].set(xlabel=t("c14_hist_x"), ylabel=t("c14_hist_y"), ylim=(0, 520))
title(axes[0], t("c14_use_title"), t("c14_use_sub"))
title(axes[1], t("c14_hist_title"), t("c14_hist_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Sur cent changements, 500 redéploiements d'un côté, 235 de l'autre. Le gain est réel, mais pas miraculeux :
# les parties « catalogue » et « ventes » changent souvent *et* servent à trois services. La matrice montre où agir
# ensuite.
#
# La colonne **« commun »** est pleine : toute modification y touche tout le monde. Trois précautions :
#
# - y mettre le moins possible ;
# - en confier les changements à une équipe précise, par un verrou dans le gestionnaire de versions ;
# - découper les autres parties aussi finement que le métier le permet, sans casser un domaine cohérent.
#
# Et pour le changement lui-même : **ajouter avant de retirer**. On ajoute la nouvelle colonne, les services migrent un
# par un, puis on supprime l'ancienne. Aucun n'est obligé de se déployer le même jour que les autres.
#
# ## 3. Pourquoi une douzaine de services au plus
#
# Chaque instance de chaque service garde un petit lot de connexions ouvertes vers la base. Une base en accepte un nombre
# limité.

# %%
count = np.arange(1, 21)
fig, ax = plt.subplots(figsize=(8.8, 4.3))
for instances, color in ((1, GREEN), (2, BLUE), (3, AMBER)):
    y = count * instances * 10
    ax.plot(count, y, color=color, marker="o", ms=4)
    ax.text(20.3, y[-1], t("c14_con_inst", n=instances), color=color, va="center", fontsize=9.5,
            bbox=dict(fc=BG, ec="none", pad=1))
ax.hlines(200, 0.5, 20, color=RED, ls="--", lw=1.3)
ax.text(1, 210, t("c14_con_limit"), color=RED, fontsize=9.5)
ax.set(xlabel=t("c14_con_x"), ylabel=t("c14_con_y"), ylim=(0, 640), xlim=(0.5, 25.8), xticks=range(2, 21, 2))
title(ax, t("c14_con_title"), t("c14_con_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Avec cinq services et trois instances chacun, on ouvre 150 connexions : tout va bien. À sept services, la
# limite de cet exemple est franchie. Un intermédiaire qui mutualise les connexions repousse le mur, sans le supprimer.
#
# Le chiffre de **douze** donné par les auteurs vient de leur expérience, pas d'un calcul. Il résume plusieurs tensions
# qui montent ensemble : connexions, coordination des changements de schéma, tests, déploiements, surveillance. Si votre
# découpage en demande vingt, posez la question autrement : *est-ce encore le bon style ?*
#
# L'autre risque courant est l'inverse du partage : des services qui **s'appellent sans cesse**. Deux explications
# possibles : les frontières sont mal placées, ou le problème demande un autre style.
#
# ## 4. Combien de quanta ?
#
# Rappel (chapitre 7) : un **quantum** est une partie du système que l'on peut déployer seule, cohérente, et dont les
# éléments liés de façon synchrone partagent les mêmes qualités de service. Cinq services autour d'une base partagée ne
# font donc qu'**un seul quantum** : si la base ralentit, tout ralentit.
#
# Pour en obtenir deux, il faut séparer **la base et l'interface**, pas seulement les services.

# %%
c14.fig_quanta()

# %% [markdown]
# **Lecture.** À gauche, ce qui doit tenir les pics et rester ouvert le soir. À droite, la gestion interne, utilisée par
# dix personnes en journée. Un rapport trop lourd ne peut plus ralentir une ouverture. Les données internes ne sont plus
# joignables depuis le site public, ce qui est aussi un gain de **sécurité**. Le prix : une copie à alimenter chaque
# nuit, et des chiffres de la veille.
#
# ## 5. Les pannes
#
# Simulons vingt-cinq années. Chaque module fait tomber son processus tous les 45 jours en moyenne, pour une heure ; la
# base s'arrête une fois par an, pour trois heures. Ces taux sont inventés et volontairement mauvais, pour bien voir.

# %%
hours = c14.downtime_hours(np.random.default_rng(4))
flows = list(hours["monolith"])
fig, ax = plt.subplots(figsize=(10.4, 4.6))
for k, (variant, color) in enumerate((("monolith", BLUE), ("shared", GREEN), ("two", AMBER))):
    bars = ax.bar(np.arange(5) + 0.27 * (k - 1), [hours[variant][f] for f in flows], width=0.25, color=color,
                  label=t(f"c14_av_{variant}"))
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1, fmt(b.get_height(), 0), ha="center", fontsize=8.5,
                color=INK2)
ax.set_xticks(range(5), [t(f"c14_av_{f}") for f in flows])
ax.set(ylabel=t("c14_av_y"), ylim=(0, 100))
ax.legend(ncol=3, loc="upper center")
ax.grid(axis="x", visible=False)
title(ax, t("c14_av_title"), t("c14_av_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Dans le monolithe, chaque défaut arrête tout : 76 heures par an, pour chaque activité. Avec des services,
# on ne subit que ses propres pannes et celles de la base.
#
# - Acheter reste le plus fragile (36 heures) : l'achat a besoin de Ventes **et** de Billets, soit quatre modules. C'est
#   l'effet de l'appel synchrone repéré au cours 1. Le chapitre 15 le remplacera par un événement.
# - La dernière colonne est la plus parlante. Avec une base partagée, il reste près de quatre heures par an où **tout**
#   s'arrête : la base. Avec deux bases, ces arrêts complets disparaissent dans la simulation (0 heure en vingt-cinq
#   ans). Ils ne sont pas impossibles, seulement très rares.
#
# Les petits écarts entre vert et ambre (20 et 17 heures pour les reversements) ne sont que le hasard du tirage : les deux
# bases ont le même taux de panne. Le modèle est simplifié : il ignore les pannes communes (réseau, erreur de configuration partout à la fois) et suppose
# que toutes les réparations se valent.
#
# ## 6. La charge et le cloud
#
# À l'ouverture d'une vente, 85 % des requêtes consultent le catalogue. Le monolithe doit être copié en entier ; les
# services de domaine permettent de ne copier que Catalogue et Ventes. Comptons la mémoire : 200 Mo par instance, plus
# 100 Mo par module (valeurs inventées).

# %%
loads = np.arange(50, 3001, 50)
memory = {s: [c14.capacity(s, r)[1] for r in loads] for s in ("monolith", "domain", "fine")}
fig, ax = plt.subplots(figsize=(8.8, 4.4))
for style, color, dy in (("monolith", BLUE, 0), ("domain", GREEN, 5), ("fine", AMBER, -5)):
    ax.plot(loads, memory[style], color=color)
    ax.annotate(t(f"c14_mem_{style}"), (3000, memory[style][-1]), xytext=(6, dy), textcoords="offset points",
                color=color, va="center", fontsize=9.5)
ax.axvline(600, color=INK2, ls=":", lw=1)
ax.set(xlabel=t("c14_mem_x"), ylabel=t("c14_mem_y"), xlim=(0, 3950), ylim=(0, 45), xticks=range(0, 3001, 600))
title(ax, t("c14_mem_title"), t("c14_mem_sub"))
fig.tight_layout()
plt.show()
for rps in (40, 600, 3000):
    print(t("c14_mem_line", rps=rps, **{k: fmt(c14.capacity(s, rps)[1], 1)
                                        for k, s in zip("abc", ("monolith", "domain", "fine"))}))

# %% [markdown]
# **Lecture.** Au pic actuel de Backbeat (600 requêtes par seconde, trait pointillé), les services de domaine demandent
# deux fois moins de mémoire que le monolithe. Un service par module ferait à peine mieux : 3,9 Go contre 4,3. À faible
# charge, c'est même l'inverse : chaque service a un coût fixe, et le **monolithe est le plus sobre**.
#
# **Pourquoi seulement deux étoiles en élasticité ?** L'élasticité est la capacité à absorber une hausse *soudaine*. Un
# gros service met plus de temps à démarrer, et copier Ventes copie tous ses modules. C'est faisable, mais moins fin et
# moins rapide qu'avec de petits services.
#
# **Dans le cloud**, le style est à l'aise : services en conteneurs, base, fichiers et messagerie gérés par le
# fournisseur. Les fonctions sans serveur conviennent mal, car un service de domaine est trop gros et trop lent à
# démarrer pour cela.
#
# ## 7. Gouvernance : deux contrôles
#
# ### Les changements restent-ils dans un service ?
#
# Si les frontières sont bonnes, une fonctionnalité ne touche qu'un service. Regardons un journal simulé de 160
# fonctionnalités, et calculons pour chaque paire la part des changements communs.

# %%
log = c14.change_log(np.random.default_rng(5))
pairs, labels = c14.cochange(log), [t(f"c14_s_{s}") for s in c14.SERVICES]
fig, ax = plt.subplots(figsize=(7.8, 4.4))
ax.imshow(pairs[1:, :-1], cmap=SEQ, vmin=0, vmax=0.7, aspect="auto")
for (i, j), v in np.ndenumerate(pairs[1:, :-1]):
    if not np.isnan(v):
        ax.text(j, i, fmt(v, 0, pct=True), ha="center", va="center", color=BG if v > 0.3 else INK,
                fontweight="bold" if v > 0.3 else "normal")
ax.set_xticks(range(4), labels[:-1])
ax.set_yticks(range(4), labels[1:])
ax.grid(False)
ax.tick_params(length=0)
ax.spines[:].set_visible(False)
title(ax, t("c14_co_title"), t("c14_co_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Placement et Ventes sont modifiés ensemble dans **51 %** des cas où l'un des deux bouge. Les autres paires
# restent sous 5 %. Un seuil d'alerte, par exemple 25 %, repérerait la paire tout de suite. La réponse n'est pas
# automatique : réunir les deux services ? déplacer la règle partagée d'un côté ? accepter, parce que Placement doit
# bientôt changer de technique (chapitre 16) ? La mesure pose la question, l'équipe y répond.
#
# ### Qui appelle qui ?
#
# Seul l'appel de Ventes vers Billets a été approuvé. Le contrôle lit les journaux d'accès et signale le reste.

# %%
for (a, b), n in c14.forbidden_calls(c14.ACCESS_LOG).items():
    print(t("c14_call_bad", a=t(f"c14_s_{a}"), b=t(f"c14_s_{b}"), n=n))

# %% [markdown]
# Trois appels en une journée, ce n'est rien. Mais chaque réseau de services emmêlés a commencé par trois appels. Finance
# peut lire les ventes dans la base : pourquoi appelle-t-elle le service ? Peut-être pour profiter d'un calcul qui
# n'existe que là. C'est une information précieuse.
#
# ## 8. Les équipes
#
# Le découpage par domaine appelle des **équipes par domaine**, capables d'aller de l'interface à la base. Une
# organisation en équipe interface, équipe serveur et équipe base de données transformerait chaque fonctionnalité en
# négociation à trois.
#
# | Type d'équipe | Avec ce style |
# |---|---|
# | Alignée sur un flux | convient très bien si son flux correspond à un ou deux services |
# | Facilitante | un peu moins à l'aise : un gros service se prête mal aux petites expériences ; bien le découper à l'intérieur aide |
# | Sous-système compliqué | peut s'isoler dans un service, comme Placement et ses algorithmes |
# | Plateforme | outils communs de déploiement, de mesure et de journalisation pour tous les services |
#
# Avec 18 développeurs et 5 services, Backbeat compose quatre équipes. Personne n'est seul sur un service, et le schéma
# « commun » a un responsable désigné.
#
# ## 9. La fiche du style, et la suite du chemin

# %%
styles.scorecard("service_based", compare="microservices")

# %% [markdown]
# **Pourquoi ces notes ?**
#
# - **Aucun 5, mais quatre 4** : maintenabilité, testabilité, déployabilité, évolutivité. Un domaine se teste et se livre
#   seul. Les microservices font un peu mieux, avec des périmètres plus petits.
# - **Simplicité 3, coût 2 sur 5** : c'est là que l'écart est net. Les microservices ont 1 en simplicité et le coût
#   maximal.
# - **Tolérance aux pannes 3** : les services sont isolés, mais la base partagée les relie. Le tableau du livre donne
#   trois étoiles, alors que son texte en annonce quatre. Notre simulation éclaire l'hésitation : tout dépend du nombre
#   de bases.
# - **Scalabilité 3, élasticité 2** : le gros grain oblige à copier plus que nécessaire.
# - **Quanta : un ou plusieurs**, selon la séparation de la base et de l'interface.
#
# | Le choisir si | L'éviter si |
# |---|---|
# | des domaines nets, quelques équipes | un seul développeur, ou une seule équipe à l'aise dans son monolithe |
# | des transactions importantes dans un domaine | des charges extrêmes et soudaines sur une petite partie |
# | des livraisons indépendantes, à coût modéré | des dizaines d'équipes qui se gênent |
# | un système existant à découper sans tout réécrire | un métier où chaque action traverse tous les domaines |
#
# **Alternatives.** En dessous, le **monolithe modulaire** offre presque la même clarté sans réseau. Au-dessus, les
# **microservices** offrent plus d'indépendance et coûtent bien plus. À côté, l'architecture **pilotée par les
# événements** (chapitre 15) se combine volontiers avec les services de domaine.
#
# **Perspectives : un palier.** Le style sert souvent d'étape. On découpe d'abord en domaines, on observe, puis on ne
# coupe plus finement que ce qui le mérite.

# %%
c14.fig_path()

# %% [markdown]
# **Lecture.** Sauter directement du monolithe à neuf microservices obligerait à deviner toutes les frontières le
# premier jour, y compris pour Finance, qui n'en a aucun besoin. Le palier permet d'apprendre. Et beaucoup d'entreprises
# s'y installent pour de bon : comme le résume Mark Richards, toutes les parties d'une application n'ont pas besoin
# d'être des microservices.
#
# > **À retenir.** La base partagée est à la fois la force et le point faible du style. On la rend vivable en découpant
# > le schéma en parties, chacune avec sa bibliothèque, et en gardant peu de services. Séparer une base et une interface
# > crée un second quantum. On surveille deux signes de mauvaise frontière : les changements communs et les appels entre
# > services.
#
# **Suite :** [exercices](14_exercises.ipynb), puis
# [chapitre 15, l'architecture pilotée par les événements](../15_event_driven/README.md).
