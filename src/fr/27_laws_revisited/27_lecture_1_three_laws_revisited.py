# %% [markdown]
# # Chapitre 27 - Cours 1 : les trois lois, à l'épreuve
#
# [English version](../../en/27_laws_revisited/27_lecture_1_three_laws_revisited.ipynb)
#
# Au chapitre 1, les trois lois de l'architecture ressemblaient à des slogans. Vingt-cinq chapitres plus tard, elles sont
# devenues des réflexes. Ce cours les reprend une à une, sur des décisions concrètes, avec des mesures. Il montre aussi
# le piège le plus discret du métier : une analyse juste... dans le mauvais contexte.
#
# Plan :
# 1. Trois lois, trois outils
# 2. Première loi : bibliothèque ou service partagé ?
# 3. Le piège du hors-contexte
# 4. Première loi encore : attendre ou ne pas attendre
# 5. Premier corollaire : le compromis que l'on n'a pas vu
# 6. Second corollaire : jamais une fois pour toutes
# 7. Deuxième loi : le pourquoi
# 8. Troisième loi : la gamme
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 27. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch27_laws as c27
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, suptitle, GREEN, BLUE, AMBER, RED, PRIMARY, SECONDARY, NEUTRAL, DIV, INK, BG
set_style()

# %% [markdown]
# ## 1. Trois lois, trois outils
#
# > 1. Dans l'architecture logicielle, tout est affaire de compromis.
# > 2. Savoir pourquoi est plus important que savoir comment.
# > 3. La plupart des décisions ne sont pas binaires : elles se situent entre deux extrêmes.
#
# Une loi n'est utile que si elle change ce que l'on fait le lundi matin.

# %%
d = Diagram(13, 5.2, title=t("c27_map_title"), subtitle=t("c27_map_sub"), scale=0.92)
cols = [(2.1, "law", "dark"), (6.5, "err", "danger"), (10.9, "tool", "primary")]
for i, (x, key, kind) in enumerate(cols):
    d.text(x, 4.95, t(f"c27_map_h{i}"), fontsize=11, fontweight="bold")
for row in range(3):
    y = 4.0 - 1.5 * row
    boxes = [d.box(x, y, t(f"c27_{key}_{row}"), w=3.7, h=1.1, kind=kind, bold=key == "law") for x, key, kind in cols]
    d.arrow(boxes[0], boxes[1])
    d.arrow(boxes[1], boxes[2])
d.show()

# %% [markdown]
# Pourquoi ne pas simplement devenir l'expert d'une bonne solution, et la défendre partout ? Parce que la bonne pratique
# d'hier devient souvent l'erreur de demain. Celui qui a attaché sa réputation à une technique ne peut plus la remettre
# en cause. Celui qui est connu pour la **clarté de ses analyses** reste utile quand le vent tourne.
#
# ## 2. Première loi : bibliothèque ou service partagé ?
#
# **La question.** Les frais de vente de Backbeat dépendent du pays, de la salle et du prix. Huit applications doivent les
# calculer. Faut-il une **bibliothèque**, intégrée à chacune au moment de la compilation, ou un **service**, appelé par
# toutes au moment de l'exécution ?

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.4))
apps = ["sales", "mobile", "settle"]
d = Diagram(6.8, 4.4, title=t("c27_lib_l"), ax=axes[0])
for i, k in enumerate(apps):
    x = 1.2 + 2.2 * i
    d.zone(x, 2.55, 2.0, 2.6, t("c27_app_" + k), kind="primary", ls="-")
    d.box(x, 2.2, t("c27_fees"), w=1.3, h=0.7, kind="accent")
d.note(3.4, 0.55, t("c27_lib_note_l"), fontsize=9.5)
d.check()
d = Diagram(6.8, 4.4, title=t("c27_lib_r"), ax=axes[1])
service = d.box(3.4, 1.75, t("c27_fee_service"), w=2.4, h=0.8, kind="accent", bold=True)
for i, k in enumerate(apps):
    d.arrow(d.box(1.2 + 2.2 * i, 3.6, t("c27_app_" + k), w=1.9, h=0.8, kind="primary"), service, src="bottom", dst="top")
d.note(3.4, 0.55, t("c27_lib_note_r"), fontsize=9.5)
d.check()
suptitle(fig, t("c27_lib_title"), y=1.06)
fig.tight_layout()
plt.show()

# %% [markdown]
# « Ça dépend. » Oui, mais **de quoi ?** Voilà la seule question intéressante. Commençons par ce qui se passe à
# l'exécution. Une page de vente calcule les frais plusieurs fois : une par catégorie de places affichée.

# %%
calls = np.arange(1, 21)
library, service = np.array([c27.fee_latency(n, np.random.default_rng(0)) for n in calls]).T
fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.3))
axes[0].plot(calls, library, color=GREEN, marker="o", ms=4)
axes[0].plot(calls, service, color=BLUE, marker="o", ms=4)
axes[0].set_yscale("log")
axes[0].set_ylim(0.03, 600)
axes[0].set_yticks([0.1, 1, 10, 100], [fmt(0.1, 1), "1", "10", "100"])
axes[0].text(19, 0.35, t("c27_library"), color=GREEN, ha="right", fontsize=10)
axes[0].text(19, 75, t("c27_service"), color=BLUE, ha="right", fontsize=10)
title(axes[0], t("c27_run_l"), t("c27_run_ls"))
axes[1].plot(calls, np.full(20, 100.0), color=GREEN)
axes[1].plot(calls, 100 * c27.AVAILABILITY ** calls, color=BLUE)
axes[1].text(19, 99.86, t("c27_library"), color=GREEN, ha="right", va="top", fontsize=10)
axes[1].text(13, 98.45, t("c27_service"), color=BLUE, ha="right", fontsize=10)
axes[1].set_ylim(97.8, 100.15)
title(axes[1], t("c27_run_r"), t("c27_run_rs"))
for ax in axes:
    ax.set_xlabel(t("c27_run_x"))
    ax.set_xticks(range(0, 21, 5))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Pour dix calculs, la bibliothèque prend environ une demi-milliseconde ; le service, 173 ms au 95e centile,
# et une page sur cent échoue. Le duel semble plié : rapide, solide, sans rien à surveiller. (Le modèle suppose dix
# appels successifs et aucun cache. Un appel groupé réduirait beaucoup l'écart : c'est un premier compromis
# intermédiaire.)
#
# Continuons pourtant à chercher. Le 1er janvier, un pays change ses règles. Les huit applications n'ont pas toutes le
# même rythme de livraison : une par jour pour le site, une tous les 45 jours pour les partenaires.

# %%
days = np.arange(0, 51)
library, service = c27.rollout(days)
fig, ax = plt.subplots(figsize=(9.5, 4.4))
ax.fill_between(days, 100 * library, 100 * service, step="post", color=SECONDARY[100])
ax.step(days, 100 * library, where="post", color=GREEN)
ax.step(days, 100 * service, where="post", color=BLUE)
ax.text(3, 103, t("c27_service"), color=BLUE, fontsize=10)
ax.text(17, 66, t("c27_library"), color=GREEN, fontsize=10)
ax.text(17, 87, t("c27_roll_zone"), color=SECONDARY[800], ha="center", fontsize=10, fontstyle="italic")
ax.set_ylim(0, 112)
ax.set_xlabel(t("c27_roll_x"))
ax.set_ylabel("%")
title(ax, t("c27_roll_title"), t("c27_roll_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Le service applique la nouvelle règle partout dès le premier jour. Avec la bibliothèque, un quart
# seulement des applications sont à jour au bout de 6 jours, les trois quarts au bout de deux semaines, toutes au bout de
# **45 jours**. Entre-temps, le même billet n'a pas le même prix selon l'endroit où on l'achète.
#
# Lisez maintenant la figure **à l'envers** : et si la nouvelle règle contenait une erreur ? Le service la diffuserait à tout
# le monde le premier jour. La bibliothèque ne toucherait d'abord que deux applications. Le même trait est un avantage ou
# un défaut selon la nouvelle que l'on propage.
#
# | Critère | Bibliothèque | Service |
# |---|---|---|
# | Applications écrites en plusieurs langages | une version par langage | **indifférent** |
# | Changement urgent | attend chaque livraison | **immédiat** |
# | Avancer chacun à son rythme | **chacun choisit sa version** | le service doit gérer plusieurs versions |
# | Rapidité | **appel en mémoire** | réseau |
# | Pannes | **aucune de plus** | une pièce de plus peut tomber |
# | Exploitation | **rien à surveiller** | serveurs, alertes, capacité |
#
# Ces critères reprennent, en les adaptant, ceux que discutent Richards et Ford. Quatre contre deux : la bibliothèque
# gagne ?
#
# ## 3. Le piège du hors-contexte
#
# Compter les cases en gras, c'est supposer que **tous les critères ont la même importance**. C'est l'antipattern que
# Richards et Ford nomment *Out of Context* : l'analyse est juste, mais détachée de la situation.
#
# Prenons deux codes à partager chez Backbeat. Les **frais de vente** : trois langages, une loi qui change et s'applique à
# date fixe. Le dessin du **code QR** d'un billet : un format stable, utilisé en plein pic d'ouverture. Donnons à chaque
# critère son importance dans chaque cas.

# %%
signs = np.array(list(c27.LIBRARY_EDGE.values()))
weights = np.array([c27.CONTEXTS[k] for k in c27.CONTEXTS])
fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.3), width_ratios=[1.5, 1])
axes[0].imshow(weights * signs, cmap=DIV, vmin=-6, vmax=6, aspect="auto")
for i in range(3):
    for j in range(6):
        v = weights[i, j] * signs[j]
        axes[0].text(j, i, f"{v:+d}", ha="center", va="center", fontsize=12, color=BG if abs(v) > 4 else INK)
axes[0].set_xticks(range(6), [t("c27_f_" + f).replace(" ", "\n", 1) for f in c27.FACTORS])
axes[0].set_yticks(range(3), [t("c27_c_" + k) for k in c27.CONTEXTS])
axes[0].grid(False)
axes[0].tick_params(length=0)
title(axes[0], t("c27_ctx_l"), t("c27_ctx_ls"))
scores = [c27.library_score(c27.CONTEXTS[k]) for k in c27.CONTEXTS]
axes[1].barh(range(3), scores, 0.5, color=[PRIMARY[500] if s > 0 else SECONDARY[600] for s in scores])
for i, s in enumerate(scores):
    axes[1].text(s + (0.04 if s > 0 else -0.04), i, fmt(s, 2), ha="left" if s > 0 else "right", va="center", fontsize=11)
axes[1].axvline(0, color=INK, lw=1)
axes[1].set_yticks(range(3), [])
axes[1].set_ylim(2.5, -0.5)
axes[1].set_xlim(-1, 1)
axes[1].grid(axis="y", visible=False)
title(axes[1], t("c27_ctx_r"), t("c27_ctx_rs"))
suptitle(fig, t("c27_ctx_title"))
fig.tight_layout()
plt.show()
print(t("c27_share", x=fmt(c27.library_share(np.random.default_rng(0)), 0, pct=True)))

# %% [markdown]
# **Lecture.** Poids égaux : la bibliothèque l'emporte (0,33). Code QR : elle l'emporte largement (0,75). Frais de vente :
# le verdict s'inverse (-0,29). Pourtant, **aucune case du tableau de compromis n'a changé**.
#
# La dernière ligne imprimée devrait inquiéter : avec des poids au hasard, la bibliothèque gagne 92 % des fois. Si votre
# tableau générique conclut toujours pareil, il ne vous apprend rien sur *votre* projet. Il décrit surtout la liste des
# critères choisis.
#
# > **Réflexe.** Avant de compter les plus et les moins, demandez : *quels sont les deux critères qui, ici, comptent
# > vraiment ?* S'ils sont contre la solution qui gagne, le tableau se trompe de contexte.
#
# **Une option entre les deux ?** Une bibliothèque qui va chercher les **taux** dans un fichier central, une fois par
# heure. Le calcul reste local et rapide, le changement se propage en une heure. Son prix : le programme de calcul, lui, reste
# figé dans chaque application.
#
# ## 4. Première loi encore : attendre ou ne pas attendre
#
# Autre grand classique : après un achat, faut-il **attendre** la réponse du service d'e-mail (synchrone) ou lui laisser un
# **message** (asynchrone) ? Le chapitre 1 avait comparé les deux sous une charge croissante. Regardons cette fois une
# panne : le service d'e-mail s'arrête pendant une minute, à 10 achats par seconde.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.2))
for mode, color in (("sync", BLUE), ("async", GREEN)):
    sales, waiting = c27.outage(mode)
    axes[0].plot(sales, color=color, lw=2.4, ls="-" if mode == "sync" else "--")
    axes[1].plot(waiting, color=color, lw=2.4, ls="-" if mode == "sync" else "--")
for ax, name in zip(axes, ("c27_out_l", "c27_out_r")):
    ax.axvspan(100, 160, color=RED, alpha=0.12, lw=0)
    ax.set_xlabel(t("c27_out_x"))
    title(ax, t(name), t("c27_out_sub"))
axes[0].set_ylim(-0.4, 12)
axes[0].text(170, 1.5, t("c27_sync"), color=BLUE, fontsize=10)
axes[0].text(210, 10.5, t("c27_async"), color=GREEN, fontsize=10)
axes[1].text(185, 420, t("c27_async"), color=GREEN, fontsize=10)
axes[1].text(240, 22, t("c27_sync"), color=BLUE, fontsize=10)
suptitle(fig, t("c27_out_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** En synchrone, 600 ventes sont perdues. En asynchrone, aucune : les messages s'accumulent jusqu'à 600, puis
# se vident en une quarantaine de secondes, car le service, une fois revenu, traite 25 messages par seconde. Facile ? Regardez ce
# que la figure ne dit pas toute seule :
#
# - pendant la panne, 600 clients ont payé sans rien recevoir. Que verra le support ?
# - si le rattrapage n'était que de 11 messages par seconde, il faudrait 10 minutes pour vider la file ;
# - et si le message concernait la **disponibilité d'un siège** plutôt qu'un e-mail, « plus tard » serait inacceptable.
#
# | | Synchrone | Asynchrone |
# |---|---|---|
# | On sait tout de suite si cela a marché | oui | non |
# | Une panne en aval | bloque l'appelant | se transforme en retard |
# | Comprendre et déboguer | simple | il faut suivre des identifiants |
# | À choisir si | la réponse est nécessaire pour continuer | la suite peut attendre |
#
# Une fois l'asynchrone choisi, une autre question surgit : une **file** par destinataire, ou un **sujet** unique auquel
# chacun s'abonne ? Le [chapitre 2](../02_architectural_thinking/README.md) l'a traitée en détail. En résumé : le sujet
# accueille un nouvel abonné sans toucher à l'émetteur ; les files permettent un message sur mesure, un accès restreint et
# une surveillance par destinataire. Sécurité avant tout : des files. Croissance avant tout : un sujet.
#
# ## 5. Premier corollaire : le compromis que l'on n'a pas vu
#
# > **Premier corollaire.** Si vous pensez avoir trouvé une décision sans compromis, c'est probablement que vous ne l'avez
# > pas encore identifié.
#
# L'exemple favori des auteurs est la **réutilisation du code**. Écrire une fois, servir partout : qui serait contre ?
# Comptons les heures. Un code partagé s'écrit une fois, avec plus de soin, mais **chaque équipe doit vérifier chaque
# changement**. Un code copié s'écrit huit fois, mais chaque équipe ne modifie le sien que si le changement la concerne.

# %%
changes = np.arange(0, 31)
fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.4), sharey=True)
for ax, concerned, name in zip(axes, (1.0, 0.2), ("c27_reuse_l", "c27_reuse_r")):
    shared, copied = c27.reuse_cost(changes, concerned=concerned)
    ax.plot(changes, shared, color=GREEN)
    ax.plot(changes, copied, color=AMBER)
    ax.set_xlabel(t("c27_reuse_x"))
    title(ax, t(name), t("c27_reuse_sub"))
    even = c27.reuse_break_even(concerned=concerned)
    if np.isfinite(even):
        ax.axvline(even, color=NEUTRAL[400], ls=":", lw=1.5)
for ax, spots in zip(axes, [((21, 480), (13, 900)), ((17, 730), (20, 300))]):
    ax.text(*spots[0], t("c27_shared"), color=GREEN, fontsize=10)
    ax.text(*spots[1], t("c27_copied"), color=AMBER, fontsize=10)
suptitle(fig, t("c27_reuse_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, de la « plomberie » : un connecteur de base de données, un format de journal. Quand il change,
# tout le monde est concerné de toute façon. Partager gagne toujours, et d'autant plus que cela change. À droite, du code
# **métier** : « le calcul d'une réduction ». Chaque changement ne concerne qu'une équipe sur cinq, mais les huit doivent
# vérifier. Au-delà de 12 changements par an, le partage coûte plus cher que la copie.
#
# Le modèle nuance donc la formule habituelle « ne réutilisez que ce qui est stable ». Ce n'est pas la fréquence des
# changements seule qui condamne le partage, c'est la fréquence des changements **qui ne concernent pas tout le monde**.
# *Ce qu'il ignore* : des copies divergent, et un défaut de sécurité doit être corrigé huit fois.
#
# La conséquence la plus dure à entendre : la réutilisation **est** un couplage. Une entreprise ne peut pas demander en même
# temps des équipes totalement indépendantes et un maximum de code commun. Le chapitre 17 a montré ce que cela donne quand
# on essaie.
#
# ## 6. Second corollaire : jamais une fois pour toutes
#
# > **Second corollaire.** On ne peut pas analyser un compromis une bonne fois pour toutes.
#
# L'analyse des frais contenait six critères et des poids. Que l'équipe mobile abandonne son langage particulier, qu'un
# nouveau pays arrive, que le pic double : les poids bougent, et le verdict peut suivre. Il y a deux conséquences.
#
# - **« Chez nous, on fait toujours de la chorégraphie »** est une phrase dangereuse. Elle applique à demain une analyse
#   faite hier.
# - Refaire l'analyse ne veut pas dire tout refaire **tous les mois**. On note, au moment de la décision, ce qui la ferait
#   changer. Et l'on surveille cela, pas le reste.
#
# ## 7. Deuxième loi : le pourquoi
#
# En regardant le code, n'importe quel architecte peut dire **comment** les frais sont calculés. Personne ne peut deviner
# que la bibliothèque a été écartée à cause des partenaires, qui ne livrent que tous les 45 jours. Le schéma montre la
# réponse. La question, elle, a disparu.
#
# Voici la décision telle que Backbeat l'a écrite (le chapitre 21 détaille ce format).
#
# | ADR 31 | Un service pour les frais de vente |
# |---|---|
# | **Statut** | acceptée |
# | **Contexte** | 8 applications, 3 langages ; les taux légaux changent à date fixe ; les partenaires livrent tous les 45 jours |
# | **Décision** | un service Frais, appelé une fois par page avec toutes les catégories |
# | **Pourquoi** | deux tarifs simultanés sont interdits ; ce critère passe avant la rapidité |
# | **On accepte** | une dépendance de plus ; un cache d'une heure pour survivre à une panne courte |
# | **Écartée** | la bibliothèque : meilleure sur 4 critères sur 6, mais pas sur les deux qui comptent |
# | **À rouvrir si** | toutes les applications livrent chaque jour, ou si les taux peuvent être lus dans un fichier central |
#
# Sept lignes. Elles évitent à la prochaine personne (vous, peut-être, dans deux ans) de refaire tout le raisonnement, ou
# pire, de le défaire sans le savoir.
#
# ## 8. Troisième loi : la gamme
#
# Beaucoup de débats interminables viennent d'une question mal posée : « base commune ou bases séparées ? », « monolithe
# ou microservices ? ». Entre les deux, il y a **toute une gamme**. Plaçons quatre décisions de Backbeat à ses trois
# étapes.

# %%
fig, ax = plt.subplots(figsize=(12, 4.8))
stages = ["club", "network", "festival"]
shades = [PRIMARY[300], PRIMARY[500], PRIMARY[800]]
for row, (decision, path) in enumerate(c27.SPECTRUM.items()):
    y = 3 - row
    ax.plot([0, 1], [y, y], color=NEUTRAL[300], lw=5, solid_capstyle="round", zorder=1)
    ax.annotate("", (path[2], y), (path[0], y), arrowprops=dict(arrowstyle="-", color=PRIMARY[600], lw=2), zorder=2)
    for x, c in zip(path, shades):
        ax.scatter(x, y, s=190, color=c, zorder=3)
    ax.text(0.5, y + 0.27, t("c27_s_" + decision), ha="center", fontsize=11, fontweight="bold")
    ax.text(-0.03, y, t(f"c27_s_{decision}_l"), ha="right", va="center", fontsize=10)
    ax.text(1.03, y, t(f"c27_s_{decision}_r"), ha="left", va="center", fontsize=10)
handles = [plt.Line2D([], [], marker="o", ls="", ms=10, color=c) for c in shades]
ax.legend(handles, [t("c27_st_" + s) for s in stages], loc="lower center", ncols=3, bbox_to_anchor=(0.5, -0.12))
ax.set_xlim(-0.3, 1.33)
ax.set_ylim(-0.5, 3.6)
ax.axis("off")
title(ax, t("c27_spec_title"), t("c27_spec_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Les positions sont notre résumé de l'histoire, pas une mesure. Mais la forme parle : tout glisse vers la
# droite avec la croissance, et **rien n'arrive au bout**. À l'étape « Festival », Backbeat a encore une base en partie
# commune, une poignée de déploiements, et des appels synchrones jusqu'au paiement.
#
# Cette loi donne aussi un test pour savoir si une décision est vraiment **de l'architecture** : chaque option a-t-elle des
# conséquences importantes ? Si l'une des options n'a pas de coût sérieux, prenez-la, et passez à la suite.
#
# **L'usage abusif à éviter.** « Tout est une question de degré » peut servir à ne jamais trancher. La loi décrit l'espace des
# réponses. L'architecte, lui, doit en **choisir une**, la dater et l'écrire.
#
# > **À retenir.** Un tableau de compromis sans contexte est un avis déguisé en calcul. Si une option semble parfaite,
# > cherchez encore : la réutilisation elle-même se paie en couplage. Écrivez le pourquoi et ce qui vous ferait changer
# > d'avis. Entre deux extrêmes, cherchez la position, pas le camp.
#
# **Suite :** [cours 2, le voyage de Backbeat](27_lecture_2_backbeat_journey.ipynb).
