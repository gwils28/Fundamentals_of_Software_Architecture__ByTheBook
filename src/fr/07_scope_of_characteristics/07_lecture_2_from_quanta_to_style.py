# %% [markdown]
# # Chapitre 7 - Cours 2 : des quanta au choix d'un style
#
# [English version](../../en/07_scope_of_characteristics/07_lecture_2_from_quanta_to_style.ipynb)
#
# Le [cours 1](07_lecture_1_architecture_quantum.ipynb) a défini le quantum et montré, sur un dessin, qu'un appel synchrone en
# soude deux. Ici, nous **mesurons** cette soudure par simulation, puis nous utilisons les quanta pour répondre à la grande
# question : un seul bloc, ou plusieurs ?
#
# Plan :
# 1. Attendre une réponse, ou laisser un message
# 2. L'expérience de l'ouverture
# 3. Une lenteur qui voyage
# 4. Quatre façons de se protéger
# 5. Trouver les quanta à partir des besoins
# 6. Combien de quanta ? Le coût a un creux
# 7. Vers la famille de styles
# 8. Et dans le cloud ?
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 7. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch07_scope as c7
from archkit.diagrams import Sequence
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, GRAY, INK
set_style()

# %% [markdown]
# ## 1. Attendre une réponse, ou laisser un message
#
# Commandes doit faire débiter une carte par Paiements. Il y a deux façons de le demander.

# %%
s = Sequence([t("customer"), t("bb_orders"), t("bb_payments")], title=t("c7_seq_title"), subtitle=t("c7_seq_sub"),
             kinds=["neutral", "primary", "blue"], width=10.5)
s.call(0, 1, t("c7_seq_buy")).call(1, 2, t("c7_seq_charge")).fail(2, t("c7_seq_busy"))
s.reply(1, 0, t("c7_seq_error"))
s.gap(t("async_message"))
s.call(0, 1, t("c7_seq_buy")).send(1, 2, t("c7_seq_msg")).reply(1, 0, t("c7_seq_soon"))
s.gap(t("c7_seq_later")).work(2, t("c7_seq_when")).send(2, 1, t("c7_seq_ok")).send(1, 0, t("c7_seq_mail"))
s.show()

# %% [markdown]
# En haut, Commandes ne peut rien dire au spectateur tant que Paiements n'a pas répondu : **leurs vitesses sont liées**. En bas, Commandes
# répond tout de suite une phrase honnête (« siège retenu, paiement en cours »), et Paiements travaille à son rythme.
#
# ## 2. L'expérience de l'ouverture
#
# Paiements traite 8 achats par seconde au plus (quatre à la fois, une demi-seconde chacun). En temps normal, il en arrive 3. À l'ouverture
# d'une vente, il en arrive **30 par seconde pendant une minute**. Commandes dispose de 40 places et abandonne un appel après 3 secondes.

# %%
arrivals = c7.opening_burst(np.random.default_rng(3))
paid, later = c7.call_payments(arrivals), c7.queue_payments(arrivals)
burst = (arrivals >= 60) & (arrivals < 120)
bins, times = np.arange(0, 421, 10), np.arange(0, 421)
fig, axes = plt.subplots(1, 2, figsize=(13, 4.4))
axes[0].stairs(np.histogram(arrivals, bins)[0] / 10, bins, color=GRAY, fill=True, alpha=0.45, label=t("c7_bur_asked"))
axes[0].stairs(np.histogram(arrivals[~np.isnan(paid)], bins)[0] / 10, bins, color=RED, lw=2.2, label=t("c7_bur_done"))
waiting = c7.backlog(arrivals, later, times)
axes[1].fill_between(times, waiting, color=GREEN, alpha=0.25, lw=0)
axes[1].plot(times, waiting, color=GREEN)
axes[0].legend()
axes[0].set_ylabel(t("c7_bur_y0"))
axes[1].set_ylabel(t("c7_bur_y1"))
title(axes[0], t("c7_bur_t0", p=fmt(np.isnan(paid[burst]).mean(), 0, pct=True)), t("c7_bur_s0"))
title(axes[1], t("c7_bur_t1"), t("c7_bur_s1"))
for ax in axes:
    ax.set_xlabel(t("c7_time_s"))
fig.tight_layout()
plt.show()
print(t("c7_bur_print", w=fmt((later - arrivals).max(), 0), q=fmt(waiting.max(), 0)))

# %% [markdown]
# **Lecture, à gauche.** On s'attendait à perdre les achats au-delà de 8 par seconde, donc environ les trois quarts. On les perd **presque
# tous**. Pourquoi ? Dès que la file devant Paiements dépasse 3 secondes, Commandes abandonne, mais Paiements l'ignore : il débite des clients
# déjà partis, et tout le monde arrive trop tard. Travailler pour rien aggrave la surcharge. (Notre modèle ne prévoit pas d'annulation ; avec
# elle, on garderait à peu près les 8 par seconde. Et sans contrôle, un client « perdu » peut avoir été réellement débité !)
#
# **Lecture, à droite.** Aucun achat perdu. En échange, la file monte à plus de 1 200 messages et la personne la moins chanceuse attend deux
# minutes et demie. Il faut une file durable, une façon de prévenir en cas de refus de carte, et un siège retenu plus longtemps que l'attente.
#
# **Un message n'est pas magique.** La file absorbe une *rafale*. Si 10 achats par seconde arrivaient **en permanence**, elle grandirait sans
# fin (exercice B3). Et certaines questions exigent une réponse immédiate : « ce siège est-il libre ? »
#
# ## 3. Une lenteur qui voyage
#
# Une panne franche se voit. Une lenteur est plus sournoise. Dans l'expérience suivante, Commandes traite deux sortes de demandes : les
# **achats**, qui appellent Paiements, qui appelle la banque ; et les simples **consultations** (« où est ma commande ? »), qui n'ont besoin de
# personne. Entre la 2e et la 5e minute, la banque répond en 4 secondes au lieu de 0,2. Elle n'est pas en panne. Personne n'a rien changé chez
# Backbeat.

# %%
looks, buys, used = c7.slow_bank("none")
fig, ax = plt.subplots(figsize=(11, 3.9))
rows = [2, 1, 0]                                      # bank at the top, orders at the bottom
image = ax.imshow(100 * used[rows], aspect="auto", cmap=c7.LOAD_MAP, vmin=0, vmax=100, extent=(0, 10, 2.5, -0.5),
                  interpolation="nearest")
for x in (c7.SLOW_FROM / 60, c7.SLOW_TO / 60):
    ax.axvline(x, color=INK, lw=1.6, ls="--")
for y in (0.5, 1.5):
    ax.axhline(y, color="white", lw=5)
ax.set_yticks(range(3), [t("c7_slow_bank"), t("bb_payments"), t("bb_orders")])
ax.set_xlabel(t("c7_slow_min"))
ax.grid(False)
fig.colorbar(image, ax=ax, label=t("c7_slow_bar"), pad=0.02)
title(ax, t("c7_slow_title"), t("c7_slow_sub"))
fig.tight_layout()
plt.show()
print(fmt(looks[:, 1].max(), 0) + " s")

# %% [markdown]
# **Lecture.** La banque elle-même (en haut) n'est occupée qu'à 20 % environ, Paiements à la moitié. C'est **Commandes**, le service le plus
# éloigné de la cause, qui se remplit entièrement et le reste. Une consultation, qui n'a rien à voir avec la banque, attend jusqu'à une minute.
#
# L'explication tient en une ligne, la *loi de Little* : places occupées = débit × durée. Avec 8 achats par seconde et 0,3 seconde chacun, il faut
# 2 à 3 places. Avec 4,1 secondes, il en faudrait 33, et Commandes n'en a que 20.
#
# > **Intuition.** Un bouchon au péage bloque aussi ceux qui voulaient sortir avant, parce qu'ils partagent la même route.
#
# C'est la soudure du cours 1, prise sur le fait : **par un appel synchrone, l'autre quantum importe chez vous ses propres caractéristiques**. Une
# banque extérieure vient d'entrer dans votre périmètre.
#
# ## 4. Quatre façons de se protéger

# %%
results = {mode: c7.slow_bank_summary(mode) for mode in c7.MODES}
fig, ax = plt.subplots(figsize=(10, 4.3))
x = np.arange(len(results))
for i, (key, color) in enumerate((("look", BLUE), ("buy", GREEN))):
    values = [r[i] for r in results.values()]
    ax.bar(x + (i - 0.5) * 0.38, np.array(values) * 100, 0.36, color=color, label=t(f"c7_pro_{key}"))
    for xi, v in zip(x, values):
        ax.text(xi + (i - 0.5) * 0.38, 100 * v + 2, fmt(v, 0, pct=True), ha="center", fontweight="bold")
ax.set_xticks(x, [t(f"c7_pro_{mode}") for mode in results])
ax.set_ylim(0, 132)
ax.set_yticks([0, 50, 100])
ax.grid(axis="x", visible=False)
ax.legend(loc="upper left", ncols=2)
title(ax, t("c7_pro_title"), t("c7_pro_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# | Protection | Ce qu'elle fait | Ce qu'elle coûte |
# |---|---|---|
# | **Délai maximal** | Commandes abandonne après 1 seconde et libère la place | les achats échouent presque tous tant que la banque est lente |
# | **Cloison** (*bulkhead*) | 10 places au plus pour les achats, le reste est réservé aux autres | des achats refusés d'emblée, même quand il reste de la place |
# | **Message** | Commandes ne dépend plus de Paiements pour répondre | « accepté » ne veut pas dire « payé » : il faut gérer l'après |
#
# Le délai et la cloison sauvent le voisinage, pas l'achat. Seul le message sépare vraiment les deux quanta, au prix d'un parcours plus compliqué.
# On les combine souvent, avec un **disjoncteur**, qui cesse d'appeler pendant un moment un service qui échoue. Le chapitre 9 revient sur les
# illusions du réseau, le [chapitre 15](../15_event_driven/README.md) sur les messages.
#
# **Quand garder l'appel synchrone ?** Quand la réponse est nécessaire à l'étape suivante, quand le voisin est aussi solide que vous, ou quand la
# simplicité prime. Un achat de temps en temps dans un petit club n'a pas besoin de file.
#
# ## 5. Trouver les quanta à partir des besoins
#
# Nous savons compter les quanta d'un système existant. Comment les **choisir** pour un système à construire ? L'idée du chapitre : regrouper ce qui
# partage les mêmes caractéristiques. Reprenons la grille du cours 1 et laissons un algorithme rapprocher les modules qui se ressemblent.

# %%
fig, ax = plt.subplots(figsize=(9, 5.2))
c7.draw_needs(ax, c7.NEEDS, c7.NEED_CHARS, 3, t("c7_clu_title"), t("c7_clu_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Trois familles apparaissent sans qu'on les ait imposées : l'argent (exact, sûr, traçable), le travail qui change souvent (tarifs,
# rapports, notifications), et la vente (élastique, rapide, disponible). Demander aux trois d'être tout à la fois n'est pas seulement cher, c'est
# parfois **contradictoire** : une étape d'audit obligatoire ralentit les livraisons que les tarifs réclament.
#
# Mais les besoins ne sont que la moitié de l'histoire. Deux modules très différents peuvent se parler sans arrêt.
#
# ## 6. Combien de quanta ? Le coût a un creux
#
# Essayons un petit modèle qui additionne trois coûts :
#
# - les **exigences payées pour rien** : dans un quantum, tout est construit au niveau du plus exigeant ;
# - le **coût fixe** de chaque quantum : déploiement, surveillance, astreinte (8 unités) ;
# - les **appels qui sortent** d'un quantum : réseau, pannes partielles, données à recopier (2 unités par lien).
#
# Neuf modules peuvent se découper de 21 147 façons. C'est peu pour un ordinateur : on les évalue **toutes**.

# %%
best = c7.best_splits(fixed=8, call=2)
sizes = list(best)
bottom = np.zeros(len(sizes))
fig, ax = plt.subplots(figsize=(9.5, 4.6))
for i, (key, color) in enumerate((("extra", AMBER), ("fixed", GRAY), ("calls", BLUE))):
    part = np.array([best[k][1][i] for k in sizes])
    ax.bar(sizes, part, 0.68, bottom=bottom, color=color, label=t(f"c7_cost_{key}"))
    bottom += part
winner = min(sizes, key=lambda k: best[k][0])
for k, total in zip(sizes, bottom):
    ax.text(k, total + 1.5, fmt(total, 0), ha="center", fontweight="bold" if k == winner else "normal")
ax.set_xticks(sizes)
ax.set_ylim(0, 128)
ax.set_xlabel(t("c7_mer_y"))
ax.set_ylabel(t("c7_cost_y"))
ax.grid(axis="x", visible=False)
ax.legend(loc="upper left", ncols=3)
title(ax, t("c7_cost_title"), t("c7_cost_sub", n=fmt(21147, 0)))
fig.tight_layout()
plt.show()
for group in best[winner][2]:
    print(" + ".join(c7.part(m) for m in group))
for fixed in (0, 2, 4, 8, 16, 20):
    costs = c7.best_splits(fixed=fixed, call=2)
    print(fixed, "->", min(costs, key=lambda k: costs[k][0]))

# %% [markdown]
# **Lecture.** Avec un seul quantum, on paie surtout des exigences inutiles (ambre). Avec neuf, surtout de l'exploitation (gris). Le creux se trouve à
# **trois**, et il est assez plat : deux ou quatre coûtent à peine plus. Se tromper d'un quantum n'est pas grave ; se tromper de six, si.
#
# Les groupes trouvés ne sont pas exactement ceux des seuls besoins : les paiements rejoignent les commandes et les billets, parce qu'ils se parlent
# sans cesse. **Les besoins proposent, les échanges corrigent.** C'est la même tension qu'au cours 1 entre couplages statique et dynamique.
#
# Les dernières lignes imprimées font varier le coût fixe : de 0 à 20 unités, le meilleur nombre passe de 9 à 1. Voilà pourquoi la même question reçoit
# des réponses opposées selon l'entreprise : une équipe qui dispose d'une plateforme de déploiement automatique peut se permettre plus de quanta qu'une
# équipe qui installe tout à la main. Les unités sont arbitraires : retenez la forme de la courbe, pas le chiffre 3.
#
# ## 7. Vers la famille de styles
#
# Le nombre de quanta donne la première bifurcation du choix d'un style.

# %%
c7.draw_tree()

# %% [markdown]
# - **Un jeu suffit** : un monolithe est souvent le bon choix, plus simple et moins cher. Reste à choisir lequel (chapitres 10 à 13).
# - **Plusieurs jeux** : une architecture distribuée se justifie. On trace d'abord les frontières, puis on range les données, puis on choisit le mode
#   d'échange, et l'on **revient en arrière** si trop d'appels traversent une frontière.
#
# | | Un quantum | Plusieurs quanta |
# |---|---|---|
# | Avantages | simple, transactions faciles, peu à exploiter | chaque partie reçoit ce dont elle a besoin, pannes contenues |
# | Inconvénients | le plus exigeant décide pour tous | réseau, données dupliquées, cohérence différée |
# | À choisir si | petite équipe, besoins homogènes | besoins opposés, équipes autonomes |
#
# Backbeat a un seul quantum au stade « Club », et c'est la bonne réponse. Les ouvertures de festivals feront apparaître le deuxième
# ([chapitre 19](../19_choosing_a_style/README.md)).
#
# ## 8. Et dans le cloud ?
#
# L'hébergeur propose désormais l'élasticité comme une case à cocher. Le périmètre des caractéristiques se déplace.

# %%
c7.draw_cloud()

# %% [markdown]
# - **Conteneurs dans le cloud** : vous gérez toujours des serveurs, plus légers. Les caractéristiques dépendent de vos conteneurs *et* de l'outil qui les
#   orchestre (Kubernetes, par exemple), avec ses propres limites.
# - **Briques gérées** (fonctions, bases, files) : la brique entre **dans votre quantum**. Ses promesses deviennent les vôtres, ses plafonds aussi. Une
#   fonction élastique devant une base gérée limitée à 100 connexions reproduit le plafond du cours 1.
#
# **Le compromis.** On gagne des caractéristiques qui demandaient autrefois une équipe entière. On perd une part de contrôle : panne du fournisseur, tarif,
# dépendance à ses interfaces. Une file ou une base gérée *partagée* par deux domaines reste un point commun : le cloud ne dispense pas de compter.
#
# **Perspectives.** Les plateformes internes abaissent le coût fixe d'un quantum, ce qui déplace le creux de la courbe vers la droite. En sens inverse, des
# équipes regroupent des services trop fins, dont les appels coûtaient plus que l'indépendance. Le bon nombre n'est pas une mode, c'est un calcul à refaire
# quand le contexte change.
#
# > **À retenir.** Un appel synchrone partage les vitesses et les pannes ; un message les sépare, tant que la surcharge est passagère. Pour choisir les quanta,
# > on regroupe ce qui a les mêmes besoins, puis on corrige selon les échanges. Trop peu de quanta : on paie des exigences inutiles. Trop : on paie
# > l'exploitation et les appels. Un seul jeu de caractéristiques mène vers un monolithe, plusieurs vers une architecture distribuée.
#
# **Suite :** [exercices](07_exercises.ipynb), puis [chapitre 8, penser en composants](../08_component_based_thinking/README.md).
