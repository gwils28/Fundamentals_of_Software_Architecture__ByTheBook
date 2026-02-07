# %% [markdown]
# # Chapitre 19 - Cours 1 : des besoins à la forme
#
# [English version](../../en/19_choosing_a_style/19_lecture_1_from_needs_to_shape.ipynb)
#
# Neuf styles ont été étudiés, des couches (chapitre 10) aux microservices (chapitre 18). Lequel prendre ? La
# réponse honnête est « ça dépend ». Elle est juste, mais inutile si l'on s'arrête là. Ce chapitre dit **de quoi**
# cela dépend, et dans quel ordre se poser les questions.
#
# Ce premier cours prépare le choix : on y découpe le problème. Le second fait le choix, puis l'attaque pour
# voir s'il tient.
#
# Plan :
# 1. Pourquoi les modes changent
# 2. Le chemin de décision
# 3. Première question : un jeu de besoins, ou plusieurs ?
# 4. La forme du problème et la forme du style
# 5. Deuxième question : où vivent les données ?
# 6. Troisième question : synchrone ou asynchrone ?
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 19. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import backbeat
from archkit import ch19_choosing as c19
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, BG, INK, INK2, PRIMARY, SECONDARY, SEQ
set_style()

# %% [markdown]
# ## 1. Pourquoi les modes changent
#
# En architecture aussi, il y a des modes. Elles ne sont pas absurdes : un style se répand parce qu'il soigne une
# douleur bien réelle, puis on découvre sa propre douleur, et le suivant arrive.

# %%
d = Diagram(12, 4.8, title=t("c19_pain_title"), subtitle=t("c19_pain_sub"))
cures = []
for i in range(4):
    x = 1.5 + 3 * i
    pain = d.box(x, 3.7, t(f"c19_pain_{i}"), w=2.5, h=1.3, kind="danger")
    cure = d.box(x, 1.2, t(f"c19_cure_{i}"), w=2.5, h=1.1, kind="primary", bold=True)
    d.arrow(pain, cure)
    if cures:
        d.arrow(cures[-1], pain, src="right", dst="left", color=RED)
    cures.append(cure)
d.show()

# %% [markdown]
# Le livre relève plusieurs moteurs de ces changements. Voici ce que chacun donnerait chez Backbeat :
#
# | Moteur du changement | Exemple chez Backbeat |
# |---|---|
# | Les leçons du passé | la SOA du groupe acheteur a montré le prix de la réutilisation à tout prix (chapitre 17) |
# | Un écosystème qui bouge | les conteneurs rendent banal ce qui demandait des spécialistes |
# | De nouvelles possibilités | une grille en mémoire louée à l'heure, le temps d'une ouverture |
# | L'accélération | un outil adopté cette année peut être dépassé avant la fin du projet |
# | Un domaine qui change | Backbeat ajoute les festivals aux clubs |
# | La technologie | une base de données n'est plus maintenue par son éditeur |
# | Des causes extérieures | le prix d'une licence double |
#
# > **À retenir.** Connaître la mode du moment est utile : elle dit quels outils et quelles compétences seront
# > faciles à trouver. Elle ne dit pas si la douleur qu'elle soigne est **la vôtre**.
#
# ## 2. Le chemin de décision
#
# Choisir un style n'est pas la première étape du travail, c'est l'aboutissement de deux analyses : celle du
# **domaine** (chapitre 8) et celle des **caractéristiques** (chapitres 4 à 7).

# %%
d = Diagram(12.4, 6.4, title=t("c19_path_title"), subtitle=t("c19_path_sub"))
for x, w, key in ((1.75, 3.2, "in"), (6.2, 3.6, "q"), (10.75, 3.0, "out")):
    d.zone(x, 3.75, w, 5.0, t(f"c19_path_{key}"), fontsize=11)
inputs = [d.box(1.75, y, t(f"c19_path_a{i}"), w=2.7, h=1.1, kind="primary") for i, y in enumerate((4.6, 2.7))]
steps = [d.box(6.2, y, t(f"c19_path_q{i}"), w=3.1, h=h, kind="accent")
         for i, (y, h) in enumerate(((4.9, 1.2), (3.3, 0.9), (1.9, 0.8)))]
for i, y in enumerate((4.8, 3.35, 1.95)):
    d.box(10.75, y, t(f"c19_path_o{i}"), w=2.5, h=0.9, kind="blue")
for box in inputs:
    d.arrow(box, steps[0], src="right", dst="left")
d.arrow(steps[0], steps[1])
d.arrow(steps[1], steps[2])
d.arrow(steps[2], steps[0], t("c19_path_back"), src="right", dst="right", curve=0.45, ls="--", text_offset=(0.0, 0.3))
d.arrow((8.0, 1.65), (9.25, 1.65))
d.box(6.2, 0.5, t("c19_path_ctx"), w=11.8, h=0.6, kind="ghost", ls="--")
d.show()

# %% [markdown]
# Le bandeau du bas agit sur toutes les étapes. Avant de choisir, il faut en savoir assez sur :
#
# | Critère | La question à poser | Ce que la réponse peut changer |
# |---|---|---|
# | Le domaine | quels sont les parcours importants, et leurs pics ? | les composants, les besoins |
# | Les caractéristiques | lesquelles décideront de la réussite ? | presque tout : c'est le critère principal |
# | Les données | partons-nous de rien, ou d'une base déjà utilisée par d'autres ? | la possibilité même de séparer |
# | Le cloud | paie-t-on à l'usage ? combien coûte le transfert des données ? | l'élasticité, la facture |
# | L'organisation | un budget, un rachat, un fournisseur imposé ? | des options interdites d'avance |
# | Les équipes et leur façon de travailler | tests et livraisons sont-ils automatisés ? | les microservices, impraticables sans cela |
# | La forme du problème | ressemble-t-elle à celle d'un style ? | un raccourci ou un avertissement (partie 4) |
#
# Remarquez ce qui manque : le métier *en tant que tel*. « C'est de la billetterie, donc il faut des
# microservices » n'est pas un raisonnement. Presque tout style peut servir presque tout métier ; ce qui les
# distingue, ce sont les **qualités** qu'ils favorisent.
#
# ## 3. Première question : un jeu de besoins, ou plusieurs ?
#
# Un monolithe se déploie d'un bloc. Toutes ses parties partagent donc les mêmes qualités : on ne peut pas rendre
# élastique seulement une moitié du bloc. D'où la règle :
#
# > **Un seul jeu de besoins** suffit : un monolithe convient (d'autres raisons peuvent en décider autrement).
# > **Plusieurs jeux de besoins** qui s'opposent : on va vers une architecture distribuée.
#
# C'est l'idée de **quantum** du chapitre 7 : la plus petite partie déployable seule, avec ses propres qualités.
# Notons, pour chaque partie de Backbeat à l'étape « festival », le niveau exigé, puis regroupons les parties
# dont les besoins ne diffèrent jamais de plus d'une étoile.

# %%
groups = c19.group_parts()
order = [p for g in groups for p in g]
m = np.array([[c19.NEEDS[p][c] for c in c19.CHARS] for p in order])
fig, ax = plt.subplots(figsize=(10.5, 4.6))
ax.imshow(m, cmap=SEQ, vmin=0, vmax=6, aspect="auto")
for (i, j), v in np.ndenumerate(m):
    ax.text(j, i, v, ha="center", va="center", color=BG if v >= 4 else INK, fontweight="bold" if v == 5 else "normal")
row = 0
for g, name, color in zip(groups, ("core", "opening", "after"), (GREEN, AMBER, BLUE)):
    ax.add_patch(plt.Rectangle((-0.47, row - 0.46), len(c19.CHARS) - 0.06, len(g) - 0.08, fc="none", ec=color, lw=3))
    ax.text(len(c19.CHARS) - 0.35, row + len(g) / 2 - 0.5, t(f"c19_group_{name}"), color=color, fontweight="bold", va="center")
    row += len(g)
ax.set_xticks(range(len(c19.CHARS)), [t(f"char_{c}") for c in c19.CHARS], rotation=25, ha="right")
ax.set_yticks(range(len(order)), [t(f"c19_part_{p}") for p in order])
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c19_needs_title"), t("c19_needs_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Le calcul trouve trois groupes :
#
# - le **socle** (Catalogue, Ventes) : il change souvent et doit être facile à maintenir, à tester et à livrer ;
# - l'**ouverture** (Placement) : tout se joue sur la réactivité, la scalabilité et l'élasticité ;
# - l'**après-achat** (Billets, Rapports, Reversements) : rien ne doit se perdre, et l'on ajoute sans cesse de
#   nouvelles réactions à un achat.
#
# Le classement de Ventes surprend souvent : si 6 000 requêtes arrivent chaque seconde, comment un niveau
# d'élasticité de 2 peut-il suffire ? Parce que la foule ne paie pas en même temps. Elle regarde et retient des
# sièges, et le nombre de sièges est limité. Si un festival de 20 000 places se vend en dix minutes, avec un
# paiement par place, cela fait environ 33 paiements par seconde. Quant aux pages du Catalogue, elles sont les mêmes
# pour tous : un cache en sert l'essentiel, sans que le service lui-même ait à grandir.

# %%
peak = backbeat.STAGES["festival"]["peak_rps"]
payments = 20_000 / 600
fig, ax = plt.subplots(figsize=(9, 2.6))
ax.barh([1, 0], [peak, payments], color=[AMBER, GREEN], height=0.6)
ax.set_xscale("log")
ax.set_xlim(1, 30_000)
ax.set_yticks([1, 0], [t("c19_funnel_0"), t("c19_funnel_1")])
ax.text(peak * 1.1, 1, fmt(peak, 0), va="center", color=INK, fontweight="bold")
ax.text(payments * 1.1, 0, fmt(payments, 0), va="center", color=INK, fontweight="bold")
ax.text(95, 0, t("c19_funnel_note", n=fmt(peak / payments, 0)), va="center", color=INK2, fontstyle="italic")
ax.grid(axis="y", visible=False)
title(ax, t("c19_funnel_title"), t("c19_funnel_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# > **À retenir.** Un pic de trafic n'est pas un besoin de tout le système. Suivre **où va la foule** évite de
# > payer l'élasticité partout.
#
# Trois précautions avant de conclure « trois quanta » :
#
# 1. **Les besoins doivent être indépendants dans les faits.** Si Ventes appelle Placement de façon synchrone à
#    chaque clic, une lenteur de l'un devient une lenteur de l'autre. Un quantum se mérite par son couplage, pas
#    seulement par ses besoins.
# 2. **Le seuil est un choix.** Avec une tolérance de deux étoiles au lieu d'une, il ne reste que deux groupes
#    (exercice B1). Le regroupement oriente la discussion, il ne la remplace pas.
# 3. **Distribuer a un prix** (réseau, données séparées, exploitation : chapitre 9). Des besoins un peu différents
#    ne suffisent pas ; il faut des besoins **contradictoires**.
#
# ## 4. La forme du problème et la forme du style
#
# Le livre parle d'**isomorphisme** entre domaine et architecture : du grec *isos*, égal, et *morphê*, forme.
# L'idée est simple. Chaque style a une silhouette. Quand la silhouette du problème lui ressemble, le style aide ;
# sinon, on se bat contre lui.

# %%
fig, axes = plt.subplots(2, 3, figsize=(12, 7.2))
names = ["layered", "modular", "micro", "service", "event", "space"]
panels = dict(zip(names, [Diagram(6, 4.3, title=t(f"c19_iso_{n}"), ax=ax) for n, ax in zip(names, axes.flat)]))
d = panels["layered"]
for y in (3.7, 2.9, 2.1):
    d.box(3, y, "", w=4, h=0.55, kind="blue")
d = panels["modular"]
for x in (1.6, 3, 4.4):
    d.box(x, 3.1, "", w=1.1, h=1.5, kind="primary")
d.zone(3, 3.0, 4.6, 2.2, ls="-")
d = panels["micro"]
hub = d.box(3, 3, t("c19_core"), w=1.6, h=1.0, kind="dark")
for x, y in ((0.9, 3.7), (0.9, 2.3), (5.1, 3.7), (5.1, 2.3)):
    d.arrow(hub, d.box(x, y, "", w=0.9, h=0.6, kind="accent"), style="-")
d = panels["service"]
store = d.db(3, 2.05, "", w=1.8, h=0.9)
for x in (1.2, 3, 4.8):
    d.arrow(d.box(x, 3.6, "", w=1.2, h=0.8, kind="primary"), store)
d = panels["event"]
bus = d.queue(2.7, 2.95, w=1.5, slots=3)
d.arrow(d.box(0.9, 2.95, "", w=1.0, h=0.7, kind="primary"), bus, ls="--")
for y in (3.85, 2.95, 2.05):
    d.arrow(bus, d.box(5.0, y, "", w=1.0, h=0.6, kind="blue"), src="right", dst="left", ls="--")
d = panels["space"]
for x in (1, 2, 3, 4, 5):
    for y in (3.7, 2.95, 2.2):
        d.box(x, y, "", w=0.7, h=0.5, kind="accent")
for name, d in panels.items():
    d.text(3, 0.85, t(f"c19_iso_{name}_fit"), fontsize=9.5, color=INK)
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# La ressemblance joue aussi **contre** certains choix :
#
# - un parcours dont chaque écran dépend de tous les précédents (un contrat d'assurance, un dossier de résidence
#   d'artiste) est fortement lié par le sens. Le répartir en petits services indépendants oblige à faire voyager
#   tout le contexte. Un style qui accepte un couplage volontaire, comme les services sur une base partagée, lui
#   va mieux ;
# - un système qui doit absorber des foules souffre dans un gros bloc très couplé : pour copier la partie
#   sollicitée, il faut copier le reste avec elle.
#
# > **Limite de l'idée.** La silhouette est un indice, pas une preuve. Backbeat contient des règles par salle
# > (micronoyau), des réactions à un achat (événements) et des milliers de sièges à retenir (espace). Une seule
# > silhouette ne suffit pas à un système réel : c'est ce que montrera le cours 2.
#
# ## 5. Deuxième question : où vivent les données ?
#
# Un monolithe a le plus souvent une base relationnelle, parfois quelques-unes. Dès que l'on distribue, il faut
# décider **quel service possède quelle donnée**, et comment les autres l'obtiennent. Ce choix fixe la quantité
# d'appels réseau.
#
# On peut mesurer l'effet. Les 9 modules de Backbeat ont 12 dépendances. Essayons **toutes** les façons de les
# répartir en services (il y en a 21 147) et comptons les dépendances qui deviennent des appels réseau.

# %%
table = c19.crossing_table()
k = np.array(list(table))
best = np.array([v.min() for v in table.values()])
mean = np.array([v.mean() for v in table.values()])
ours = c19.crossings(c19.FIVE_SERVICES)
fig, ax = plt.subplots(figsize=(9, 4.6))
ax.fill_between(k, best, [v.max() for v in table.values()], color=PRIMARY[100], lw=0)
ax.plot(k, mean, color=INK2, ls="--", marker="o")
ax.plot(k, best, color=GREEN, marker="o")
ax.scatter([5], [ours], s=90, color=SECONDARY[500], zorder=5)
ax.annotate(t("c19_cross_ours"), (5, ours), xytext=(6.1, 6.0), color=SECONDARY[800], fontsize=9.5, ha="left", va="center",
            arrowprops=dict(arrowstyle="-", color=SECONDARY[600]))
ax.text(3.1, 1.15, t("c19_cross_best"), color=GREEN)
ax.text(3.3, 7.75, t("c19_cross_mean"), color=INK2, ha="left")
ax.set_xlabel(t("c19_cross_x"))
ax.set_ylabel(t("c19_cross_y"))
ax.set_ylim(-0.3, 12.8)
title(ax, t("c19_cross_title"), t("c19_cross_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** La zone verte va du meilleur au pire découpage de chaque taille. Pour cinq services, le nombre de
# liens qui passent par le réseau va de 6 à 12, soit du simple au double, **avec le même nombre de services**. Un
# découpage tiré au hasard en coupe 10 sur 12 en moyenne.
#
# Les cinq services de Backbeat en coupent 8 : ce n'est pas le minimum. Les découpages à 6 gardent tous un gros
# service de quatre ou cinq modules, entouré de petits ; ils sont économes en appels, mais ne séparent pas forcément
# ce qui a des besoins différents. **Le nombre d'appels est un critère, pas le but.** Le modèle a aussi ses limites : il compte
# des liens, pas leur fréquence ni la taille des messages.
#
# | Où mettre les données | Avantage | Prix à payer | Quand |
# |---|---|---|---|
# | Une base partagée | transactions simples, requêtes libres | un changement de schéma touche tout le monde | besoins proches, équipes peu nombreuses |
# | Une base par grand domaine | domaines indépendants entre eux | données à copier ou à demander | des domaines aux rythmes différents |
# | Une base par service | isolement maximal | plus de transactions communes, cohérence différée | équipes nombreuses, bornes très claires |
#
# > **Conseil.** Séparer les tables par domaine **dans** un monolithe ne coûte presque rien et rend possible une
# > séparation future. C'est l'une des options les moins chères de toute l'architecture.
#
# ## 6. Troisième question : synchrone ou asynchrone ?
#
# Le conseil du livre tient en une ligne : **synchrone par défaut, asynchrone quand c'est nécessaire**. Un appel
# synchrone est facile à écrire, à tester et à déboguer. Quand devient-il insuffisant ? Prenons un cas concret : un
# concert est annulé. En une minute, 2 000 spectateurs demandent leur remboursement ; la banque en accepte 10 par
# seconde, et l'appelant abandonne après 10 secondes d'attente.

# %%
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2), sharey=True)
time = np.linspace(0, 230, 400)
for ax, mode in zip(axes, ("sync", "async")):
    asked, done = c19.refund_burst(mode)
    curves = [("asked", asked, INK2, "--"), ("done", done[~np.isnan(done)], GREEN, "-")]
    if mode == "sync":
        curves.append(("failed", asked[np.isnan(done)], RED, "-"))
    for key, events, color, ls in curves:
        y = np.searchsorted(np.sort(events), time)
        ax.plot(time, y, color=color, ls=ls)
        offset = 60 if key == "asked" else (-270 if mode == "async" else 50)
        where = 175 if key != "done" or mode == "sync" else 140
        ax.text(where, np.interp(where, time, y) + offset, t(f"c19_ref_{key}"), color=color, ha="center")
    ax.set_xlabel(t("c19_ref_x"))
    title(ax, t(f"c19_ref_title_{mode}"), t("c19_ref_sub") if mode == "sync" else None)
axes[0].set_ylabel(t("c19_ref_y"))
axes[0].set_ylim(0, 2250)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** En synchrone, 1 301 demandes sur 2 000 échouent, soit près de deux sur trois. Avec une file durable,
# aucune ne se perd ; la dernière est traitée 200 secondes après l'annulation. Le spectateur, lui, ne voit pas « c'est
# remboursé » mais « votre demande est enregistrée ». **La file ne rend pas la banque plus rapide : elle transforme
# un échec en attente.**
#
# Le modèle est simplifié : il ignore les nouvelles tentatives des spectateurs, qui aggraveraient la version
# synchrone, et suppose que la file ne tombe jamais.
#
# | | Synchrone | Asynchrone |
# |---|---|---|
# | Résultat | immédiat, connu de l'appelant | plus tard, à aller chercher |
# | Écriture et débogage | simples | plus difficiles : ordre, doublons, traces dispersées |
# | Un service lent ou en panne | bloque l'appelant | les messages attendent |
# | Conséquence sur les quanta | les deux services n'en forment plus qu'un pour l'exploitation | chacun garde ses qualités |
# | À choisir si | la suite dépend de la réponse | l'action peut attendre, ou les débits sont très différents |
#
# La troisième question peut donc faire **revenir à la première** : trois quanta reliés par des appels synchrones
# n'en font, pendant l'appel, plus qu'un seul.
#
# > **À retenir.** Choisir un style, c'est répondre à trois questions, dans l'ordre et avec des retours en arrière :
# > un ou plusieurs jeux de besoins, où vivent les données, comment les parties se parlent. Chez Backbeat, l'analyse
# > donne trois groupes de besoins, une base à partager avec prudence, et des appels synchrones partout sauf après
# > l'achat et vers la base pendant une ouverture.
#
# **Suite :** [cours 2, choisir et vérifier que le choix tient](19_lecture_2_deciding_and_testing.ipynb).
