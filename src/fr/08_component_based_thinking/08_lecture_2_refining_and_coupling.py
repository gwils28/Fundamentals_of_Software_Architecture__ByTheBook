# %% [markdown]
# # Chapitre 8 - Cours 2 : affiner les composants et maîtriser leur couplage
#
# [English version](../../en/08_component_based_thinking/08_lecture_2_refining_and_coupling.ipynb)
#
# Le [cours 1](08_lecture_1_finding_components.ipynb) a donné à Backbeat une première carte de composants. Elle est
# pleine d'hypothèses. Ce cours la met à l'épreuve : on remplit les composants, on relit leurs responsabilités, on
# tient compte des caractéristiques, puis on mesure le couplage. À chaque étape, une expérience.
#
# Plan :
# 1. Confier les récits aux composants
# 2. Relire les responsabilités : la cohésion
# 3. Trop gros ou trop fin ?
# 4. Confronter aux caractéristiques
# 5. Le couplage statique
# 6. Le couplage temporel
# 7. La loi de Déméter
# 8. Restructurer, encore et toujours
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 8. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import backbeat, metrics
from archkit import ch08_components as c8
from archkit.diagrams import Diagram, Sequence
from archkit.plotting import set_style, title, suptitle, label_line, GREEN, AMBER, PRIMARY, SECONDARY, NEUTRAL, BG
set_style()

# %% [markdown]
# ## 1. Confier les récits aux composants
#
# Un composant sans récit n'est qu'une étiquette. On prend chaque récit et on demande : **dans quel dossier ce code
# ira-t-il ?** Le plus souvent, la réponse est évidente. « Vérifier que le panier est complet » va dans *Passer
# commande*. « Signaler un billet déjà scanné » va dans *Contrôler l'entrée*.
#
# Et ce récit-ci ? « En tant que spectateur, je veux être prévenu à chaque étape de ma commande. » Il concerne la
# commande, le paiement et l'émission des billets. Faut-il écrire l'envoi d'e-mails trois fois ?

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
trio = ["place_order", "take_payment", "issue_tickets"]
d = Diagram(6.6, 4.2, title=t("c8_new_before"), ax=axes[0])
for i, k in enumerate(trio):
    box = d.box(1.8, 3.5 - 1.35 * i, t("c8_" + k), w=2.7, kind="primary")
    d.arrow(box, d.box(5.1, 3.5 - 1.35 * i, t("c8_mail_copy"), w=1.7, h=0.6, kind="danger"))
d.check()
d = Diagram(6.6, 4.2, title=t("c8_new_after"), ax=axes[1])
notify = d.box(5.1, 2.15, t("c8_notify").replace(" ", "\n", 1), w=2.1, h=1.1, kind="accent", bold=True)
for i, k in enumerate(trio):
    d.arrow(d.box(1.8, 3.5 - 1.35 * i, t("c8_" + k), w=2.7, kind="primary"), notify, src="right", dst="left")
d.check()
suptitle(fig, t("c8_new_title"), t("c8_new_sub"), y=1.06)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, trois copies : le jour où le texte de l'e-mail change, il faut penser aux trois. À droite, le
# récit a fait **naître un composant**, *Prévenir le spectateur*. Le prix à payer est visible aussi : trois nouvelles
# flèches. On a échangé de la duplication contre du **couplage**. C'est un compromis, pas un cadeau.
#
# Un récit sans domicile est donc une bonne nouvelle : il révèle un composant manquant. À l'inverse, un composant qui
# ne reçoit aucun récit après quelques semaines est sans doute inutile.
#
# ## 2. Relire les responsabilités : la cohésion
#
# Les récits s'accumulent. Voici ce que fait *Passer commande* chez Backbeat au bout de six mois. Écrivons-le en une
# phrase :
#
# > Ce composant affiche le panier et le valide, numérote la commande, **mais aussi** débite la carte **et** rembourse,
# > **ainsi que** produire la facture, **et en plus** il crée le code QR et le PDF du billet, **puis** il envoie la
# > confirmation **et** les rappels.
#
# La phrase déborde de « et », « ainsi que », « en plus ». C'est un test simple et efficace : **si l'on ne peut pas
# dire le travail d'un composant en une phrase courte, il en a plusieurs.**
#
# La notion derrière ce test est la **cohésion** (chapitre 3) : les tâches d'un composant ont-elles un rapport entre
# elles ? Une façon de l'estimer est de regarder quelles données elles partagent. Relions deux tâches quand elles
# utilisent une même donnée, et demandons à un algorithme de trouver les groupes les plus serrés.

# %%
graph = c8.shared_data_graph(c8.RESPONSIBILITIES)
groups = c8.natural_split(graph)
palette = [PRIMARY[200], "#C4D5E8", SECONDARY[200], "#E0C3DC"]
colors = [palette[next(i for i, g in enumerate(groups) if n in g)] for n in graph]
fig, ax = plt.subplots(figsize=(10, 6.2))
pos = {"basket": (-2.3, 1.05), "number": (-0.9, 1.6), "validate": (-0.9, 0.5), "charge": (0.9, 1.6),
       "refund": (2.3, 1.05), "receipt": (0.9, 0.5), "qr": (0, 2.6), "pdf": (1.6, 2.6), "mail": (0, -0.5),
       "remind": (1.6, -0.5)}
inner = [(a, b) for a, b in graph.edges if any(a in g and b in g for g in groups)]
c8.draw_graph(ax, graph, pos, colors=colors, sizes=[3600] * len(graph), label=lambda n: t("c8_r_" + n))
nx.draw_networkx_edges(graph, pos, edgelist=inner, ax=ax, edge_color=NEUTRAL[600], width=3, node_size=3600)
title(ax, t("c8_coh_title"), t("c8_coh_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Quatre groupes apparaissent sans qu'on les ait demandés : le **panier** (afficher, valider, numéroter),
# le **paiement** (débiter, rembourser, facturer), le **billet** (code QR, PDF) et le **message** (confirmation,
# rappel). Trait épais : lien interne à un groupe. Trait fin : lien entre deux groupes.
#
# Ces groupes correspondent à *Passer commande*, *Encaisser*, *Émettre les billets* et *Prévenir le spectateur*.
# L'algorithme ne connaît pas le métier : il confirme ici ce que la phrase trop longue laissait deviner. S'il avait
# proposé autre chose, la bonne réaction aurait été d'en discuter, pas d'obéir.
#
# *Ce que le modèle ignore* : toutes les données n'ont pas la même importance, et deux tâches peuvent être liées par
# une règle du métier sans partager aucune donnée.
#
# ## 3. Trop gros ou trop fin ?
#
# Si découper est bien, pourquoi ne pas faire dix composants d'une tâche ? Comptons, pour chaque nombre de
# composants, la taille du plus gros **et** le nombre de liens qui passent d'un composant à l'autre.

# %%
sizes = range(1, len(graph) + 1)
splits = [c8.split(graph, k) for k in sizes]
fig, ax = plt.subplots(figsize=(9, 4.4))
largest = [max(map(len, s)) for s in splits]
cross = [c8.cross_links(graph, s) for s in splits]
ax.plot(sizes, largest, color=GREEN, marker="o")
ax.plot(sizes, cross, color=AMBER, marker="o")
ax.axvline(len(groups), color=NEUTRAL[400], ls=":", lw=1.5)
ax.text(len(groups) + 0.12, 13.6, t("c8_gran_best"), fontsize=9, va="top")
ax.text(9.95, 2.3, t("c8_gran_size"), color=GREEN, ha="right", fontsize=9.5)
ax.text(8.6, 13.4, t("c8_gran_cross"), color=AMBER, ha="right", fontsize=9.5)
ax.set_xticks(list(sizes))
ax.set_ylim(0, 15)
ax.set_xlabel(t("c8_gran_x"))
title(ax, t("c8_gran_title"), t("c8_gran_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Quand on découpe, le plus gros composant maigrit, mais les liens **entre** composants augmentent. Avec
# un seul bloc, il porte 10 tâches et aucun lien ne sort. Avec dix, chacun est minuscule, mais 14 liens traversent les
# frontières : pour comprendre un achat, il faut ouvrir dix dossiers. À quatre, le plus gros porte 3 tâches et 6 liens
# traversent.
#
# La complexité ne disparaît jamais : on choisit **où** elle vit. Voici de quoi hésiter dans le bon sens.
#
# | Raisons de découper | Raisons de garder ensemble |
# |---|---|
# | des tâches sans rapport entre elles | des tâches qui changent toujours en même temps |
# | une partie change beaucoup plus souvent | une donnée modifiée en une seule transaction |
# | des besoins différents en charge ou en disponibilité | des échanges incessants entre les morceaux |
# | deux équipes différentes | une seule petite équipe |
#
# ## 4. Confronter aux caractéristiques
#
# Jusqu'ici, le découpage suivait la **fonction**. Mais deux usages d'une même fonction peuvent avoir des besoins
# opposés. *Bloquer les sièges* sert le site public, qui explose à l'ouverture d'un festival. Il sert aussi le
# **guichet de chaque salle**, où une employée vend une place de temps en temps, avec un client devant elle.
#
# Fonctionnellement, c'est le même travail. Simulons pourtant l'ouverture d'une vente : 40 puis 600 demandes par
# seconde sur le web, qui retombent en quelques minutes, une seule par seconde aux guichets. Huit processus se
# partagent le travail, ou bien sept pour le web et un réservé aux guichets.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True)
for ax, separate, name in [(axes[0], False, "c8_pool_one"), (axes[1], True, "c8_pool_two")]:
    runs = c8.counter_wait(separate, np.random.default_rng(5))
    for who, color in (("web", GREEN), ("counter", AMBER)):
        when, wait = runs[who]
        slices = np.arange(0, 600, 10)
        p95 = [np.percentile(wait[(when >= s) & (when < s + 10)], 95) for s in slices]
        ax.plot(slices + 5, p95, color=color, label=t("c8_pool_" + who), lw=2.2)
    print(t("c8_pool_print", case=t(name), a=fmt(runs["counter"][1].max(), 2), b=fmt(runs["web"][1].max(), 1)))
    ax.set_yscale("log")
    ax.set_yticks([0.01, 0.1, 1, 10], [fmt(0.01, 2), fmt(0.1, 1), "1", "10"])
    ax.set_xlabel(t("c8_pool_x"))
    title(ax, t(name), t("c8_pool_sub"))
axes[0].set_ylabel(t("c8_pool_y"))
axes[1].legend(loc="center right", bbox_to_anchor=(1.0, 0.45))
suptitle(fig, t("c8_pool_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Avec un seul composant, le guichet subit la file du web : jusqu'à 16,8 secondes pour bloquer une place,
# devant un client qui attend. Avec deux composants, il ne dépasse pas 0,09 seconde. Mais regardez aussi l'autre
# courbe : le web, privé d'un processus, voit son pire cas passer de 16,9 à 25,5 secondes. **Ce que l'on réserve
# d'un côté est pris de l'autre.**
#
# D'où une règle pratique : on découpe selon la fonction d'abord, puis on se demande si une partie du composant a des
# **besoins à part** (charge, disponibilité, sécurité). Si oui, on la sépare, et on accepte d'avoir deux dossiers qui
# se ressemblent. C'est aussi pourquoi les caractéristiques (chapitres 4 à 7) doivent être connues **avant** cette
# étape.
#
# *Ce que le modèle ignore* : on pourrait aussi donner la priorité aux guichets dans une file unique, une alternative
# plus simple si les deux parties peuvent rester ensemble.
#
# ## 5. Le couplage statique
#
# Deux composants sont **couplés** quand la modification de l'un peut obliger à modifier l'autre. Le couplage
# **statique** est celui que l'on lit dans le code : A appelle B. On le compte dans les deux sens.
#
# - **Couplage afférent** ($C_A$) : combien de composants dépendent de moi. Élevé, il rend mes changements risqués.
# - **Couplage efférent** ($C_E$) : de combien de composants je dépends. Élevé, il me rend fragile.
#
# > **Moyen de s'en souvenir.** **A**fférent : les flèches **a**rrivent. **E**fférent : les flèches **é**mises vers les
# > autres.

# %%
modules = backbeat.graph()
coupling = metrics.coupling(modules)
pos = {"orders": (0, 1.1), "reporting": (-2.6, 2.3), "settlement": (0, 2.4), "tickets": (2.6, 1.8), "notifications": (2.6, 0.4),
       "payments": (-2.6, 1.0), "pricing": (1.1, 0.0), "seating": (-1.3, 0.0), "catalogue": (0, -1.1)}
shades = {0: PRIMARY[100], 1: PRIMARY[200], 2: PRIMARY[300], 5: PRIMARY[400]}
fig, ax = plt.subplots(figsize=(10.5, 6))
c8.draw_graph(ax, modules, pos, colors=[shades[coupling[n][1]] for n in modules], sizes=[4300] * len(modules),
              label=lambda n: t("bb_" + n), label_dy=0.1, width=1.5)
for n, (ca, ce) in coupling.items():
    ax.text(pos[n][0], pos[n][1] - 0.14, f"CA {ca}  CE {ce}", ha="center", va="center", fontsize=8)
title(ax, t("c8_caco_title"), t("c8_caco_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** *Commandes* appelle cinq modules : c'est le chef d'orchestre, et la première victime si l'un d'eux
# change. *Catalogue* ne dépend de personne, mais trois modules dépendent de lui.
#
# Compter les voisins ne suffit pas, car un changement se propage aussi **indirectement**. Lisons cette matrice par
# colonne : si l'on modifie le module du bas, quelles lignes risquent de casser ?

# %%
order = ["reporting", "settlement", "orders", "tickets", "seating", "pricing", "notifications", "payments", "catalogue"]
ordered = nx.DiGraph()
ordered.add_nodes_from(order)
ordered.add_edges_from(modules.edges)
reach = c8.impact_matrix(ordered).astype(int)
for i, a in enumerate(order):
    for j, b in enumerate(order):
        if ordered.has_edge(a, b):
            reach[i, j] = 2
np.fill_diagonal(reach, 3)
fig, ax = plt.subplots(figsize=(8.6, 6))
ax.imshow(reach, cmap=ListedColormap([BG, PRIMARY[200], GREEN, NEUTRAL[300]]))
names = [t("bb_" + n) for n in order]
ax.set_xticks(range(9), names, rotation=35, ha="right")
ax.set_yticks(range(9), names)
ax.set_xticks(np.arange(-0.5, 9), minor=True)
ax.set_yticks(np.arange(-0.5, 9), minor=True)
ax.grid(False)
ax.grid(which="minor", color=NEUTRAL[200])
ax.tick_params(which="both", length=0)
ax.set_xlabel(t("c8_dsm_x"))
ax.set_ylabel(t("c8_dsm_y"))
title(ax, t("c8_dsm_title"), t("c8_dsm_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** La colonne *Catalogue* compte trois appels directs et deux dépendances indirectes : avec lui-même,
# **six modules sur neuf** sont concernés. La colonne *Rapports* est vide : on peut le modifier sans crainte.
#
# Cette matrice, appelée *matrice de structure des dépendances* (DSM), a une propriété utile : si l'on trouve un ordre
# où toutes les cases sont du même côté de la diagonale, il n'y a **aucun cycle**. C'est le cas ici.
#
# **À noter.** Un couplage élevé n'est pas toujours une faute. Un module très stable, comme une bibliothèque de dates,
# peut avoir un $C_A$ énorme sans gêner personne. Le danger vient de la combinaison : beaucoup de dépendants *et* des
# changements fréquents.
#
# ## 6. Le couplage temporel
#
# Certains couplages n'apparaissent dans aucun appel. Deux composants sont couplés **temporellement** quand ils
# doivent agir dans un certain ordre, dans un certain délai ou dans une même transaction. Exemple : payer n'a de sens
# que si le siège est **encore** bloqué.

# %%
s = Sequence([t("customer"), t("c8_hold_seats"), t("c8_take_payment")], title=t("c8_temp_title"),
             subtitle=t("c8_temp_sub"), kinds=["neutral", "primary", "blue"], width=11)
s.call(0, 1, t("c8_temp_ask")).reply(1, 0, t("c8_temp_ok")).fail(1, t("c8_temp_exp"))
s.call(0, 2, t("c8_temp_pay")).reply(2, 0, t("c8_temp_paid")).gap(t("c8_temp_gap"))
s.show()

# %% [markdown]
# Aucune flèche ne relie *Bloquer les sièges* à *Encaisser*. Un outil d'analyse du code ne verrait rien. Pourtant, les
# deux composants partagent une hypothèse : la durée du blocage. Quelle durée choisir ? Simulons 50 000 paniers. 70 %
# des clients finissent par payer, en 4 minutes en moyenne avec une forte dispersion ; les autres abandonnent sans
# prévenir. Ces chiffres sont inventés.

# %%
minutes = np.arange(2, 21)
late, idle = np.array([c8.hold_duration(m, np.random.default_rng(1)) for m in minutes]).T
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
axes[0].plot(minutes, 100 * late, color=GREEN, marker="o")
axes[0].set_ylabel("%")
axes[1].plot(minutes, idle, color=AMBER, marker="o")
axes[1].set_ylabel("min")
for ax, side in zip(axes, "lr"):
    ax.axvline(10, color=NEUTRAL[400], ls=":", lw=1.5)
    ax.set_ylim(0)
    ax.set_xticks(range(2, 21, 2))
    ax.set_xlabel(t("c8_hold_x"))
    title(ax, t("c8_hold_" + side), t(f"c8_hold_{side}s"))
label_line(axes[0], 10, 100 * late[8], fmt(late[8], 1, pct=True), dy=12)
label_line(axes[1], 10, idle[8], fmt(idle[8], 1) + " min", dx=8, dy=-10)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Un blocage court punit les clients lents : à 5 minutes, un payeur sur quatre arrive trop tard. Un
# blocage long punit tout le monde : à 20 minutes, chaque siège vendu « coûte » 8,6 minutes de sièges gelés par des
# paniers abandonnés. À 10 minutes, 4,8 % des payeurs arrivent trop tard. Ce n'est pas rare du tout : **il faut donc
# un scénario écrit pour ce cas**, par exemple prolonger le blocage dès l'ouverture de la page de paiement.
#
# À l'extrême gauche de la seconde courbe, le coût remonte légèrement : le blocage est si court que peu de sièges sont
# vendus à temps. Les deux effets se combinent.
#
# **Comment repérer un couplage temporel ?** Aucun outil ne le trouve seul. On le cherche en lisant les parcours, en
# examinant les incidents, et en posant la question : « que se passe-t-il si ces deux étapes sont éloignées d'une
# heure ? »
#
# ## 7. La loi de Déméter
#
# La **loi de Déméter**, ou principe de moindre connaissance, dit qu'un composant doit en savoir le moins possible sur
# les autres. On la connaît en programmation : `commande.client.adresse.ville` oblige à connaître trois objets, alors
# que `commande.ville_de_livraison()` n'en demande qu'un. Elle s'applique aussi aux composants.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.6, 5))
targets = ["hold_seats", "take_payment", "issue_tickets"]
for ax, links, name in [(axes[0], c8.CONDUCTOR, "c8_dem_a"), (axes[1], c8.LEAST_KNOWLEDGE, "c8_dem_b")]:
    d = Diagram(7.4, 5, title=t(name), ax=ax)
    before = links is c8.CONDUCTOR
    b = {"place_order": d.box(1.3, 2.5, t("c8_place_order"), w=2.1, h=1.0, kind="danger" if before else "primary", bold=True)}
    rows = c8.CONDUCTOR if before else [(0, k) for k in targets]
    for i, (_, k) in enumerate(rows):
        y = 4.5 - 1.0 * i if before else 4.1 - 1.6 * i
        b[k] = d.box(4.6, y, t("c8_" + k).replace(" ", "\n", 1), w=1.8, h=0.8, kind="primary", fontsize=9)
    if not before:
        b["settle_venues"] = d.box(6.6, 3.3, t("c8_settle_venues").replace(" ", "\n", 1), w=1.45, h=0.8, kind="accent", fontsize=9)
        b["notify"] = d.box(6.6, 1.7, t("c8_notify").replace(" ", "\n", 1), w=1.45, h=0.8, kind="accent", fontsize=9)
    for a, z in links:
        d.arrow(b[a], b[z], src="right", dst="left")
    d.check()
    g = nx.DiGraph(links)
    print(t("c8_dem_print", case=t(name), ce=g.out_degree("place_order"), total=g.number_of_edges(),
            path=nx.dag_longest_path_length(g)))
suptitle(fig, t("c8_dem_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, *Passer commande* **sait** qu'après un paiement il faut créditer la salle, et qu'après
# l'émission d'un billet il faut envoyer un message. Ce n'est pas son travail. À droite, chaque composant connaît
# seulement la suite de son propre travail. Le couplage efférent de *Passer commande* tombe de 5 à 3.
#
# Mais le total affiché ne bouge pas : **5 liens avant, 5 liens après**. Et la chaîne la plus longue passe de 1 à 2
# étapes. La loi de Déméter ne supprime pas le couplage, elle le **répartit**.
#
# | | Un chef d'orchestre | Moindre connaissance |
# |---|---|---|
# | Comprendre le parcours complet | facile : tout est au même endroit | il faut suivre la chaîne |
# | Modifier la suite d'un paiement | toucher *Passer commande* | toucher *Encaisser* |
# | Gérer une erreur | un seul endroit décide | la décision est répartie |
# | À préférer si | le parcours est complexe et ses erreurs aussi | les suites sont indépendantes et changent souvent |
#
# **Perspective.** On peut aller plus loin : *Passer commande* publie un événement « commande acceptée », et ceux que
# cela intéresse réagissent. Le couplage visible diminue encore, mais plus personne ne voit le parcours entier. Ce
# débat (orchestration contre chorégraphie) occupera les chapitres 15 et 20.
#
# ## 8. Restructurer, encore et toujours
#
# La carte des composants n'est jamais finie. Voici les signaux à surveiller, et le geste qui leur répond.
#
# | Signal | Geste probable |
# |---|---|
# | la phrase qui décrit le composant contient trois « et » | découper par groupe de données |
# | deux composants changent toujours ensemble | les fusionner, ou déplacer la règle commune |
# | un composant dépend de tous les autres | répartir ce qu'il sait (Déméter) |
# | un nom en *Manager* | trouver le verbe, puis renommer ou découper |
# | un fichier sans composant | lui trouver un domicile, ou créer celui qui manque |
# | une partie subit la charge d'une autre | séparer selon les caractéristiques |
#
# **Le bon moment ?** Déplacer un dossier dans une seule application coûte quelques heures. Déplacer une
# responsabilité entre deux services déployés coûte des semaines. C'est un argument fort pour stabiliser la carte
# **avant** de distribuer (chapitres 11 et 18).
#
# **Et les limites ?** Une restructuration permanente fatigue l'équipe et casse les repères. On la justifie par un
# problème constaté, pas par le goût de l'ordre.
#
# > **À retenir.** Un récit sans domicile crée un composant ; une phrase trop longue en découpe un. Trop gros ou trop
# > fin, la complexité se déplace sans disparaître. Le couplage se compte ($C_A$, $C_E$), se propage, et se cache parfois
# > dans le temps. La loi de Déméter le répartit. Il n'existe pas de découpage parfait, seulement le moins mauvais
# > compromis du moment.
#
# **Suite :** [exercices](08_exercises.ipynb), puis [chapitre 9, les fondations des styles](../09_style_foundations/README.md).
