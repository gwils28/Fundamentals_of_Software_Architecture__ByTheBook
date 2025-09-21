# %% [markdown]
# # Chapitre 8 - Exercices
#
# [English version](../../en/08_component_based_thinking/08_exercises.ipynb)
#
# La partie A répond aux questions de discussion que le livre pose pour ce chapitre (reformulées ici). La partie B
# propose des exercices originaux, qui suivent le plan **énoncé, rappels, solution, vérification, à retenir**. Cherchez
# d'abord seul, puis poursuivez la lecture.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A6 | Questions du livre | composants, partitionnement, piège des entités |
# | B1 | Trouver les composants d'une salle d'enchères | acteur / action, caractéristiques |
# | B2 | Corriger des noms de composants | piège des entités |
# | B3 | Désaturer un composant qui sait tout | loi de Déméter |
# | B4 | Faire parler l'historique du code | couplage caché |
# | B5 | Accueillir une nouvelle demande | restructuration |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import networkx as nx
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch08_components as c8
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, RED
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Un composant est un bloc qui fait quelque chose dans l'application. Sous quelle forme le trouve-t-on dans le code ?**
#
# Sous la forme d'un **dossier** ou d'un **espace de noms** (un *package*, un *namespace*), qui regroupe les classes et
# les fichiers réalisant une même fonction. Les dossiers intermédiaires représentent les domaines, les dossiers feuilles
# les composants : `sales/hold_seats`. Conséquence pratique : si deux fonctions vivent dans le même dossier, l'architecte
# peut dessiner deux boîtes, le code n'en contient qu'une.
#
# **A2. Quelle différence entre partitionnement technique et partitionnement par domaine ? Un exemple de chaque.**
#
# La question est de savoir ce que l'on lit **au premier niveau** des dossiers.
#
# - *Technique* : on range par type de code. `presentation/`, `business/`, `persistence/`. Exemple : l'architecture en
#   couches.
# - *Par domaine* : on range par activité du métier. `catalogue/`, `sales/`, `access/`. Exemple : le monolithe modulaire.
#
# Le [chapitre 9](../09_style_foundations/README.md) compare les deux par une simulation.
#
# **A3. Quel est l'avantage du partitionnement par domaine ?**
#
# Il suit la forme des **changements** les plus fréquents. Une demande du métier (« ajouter un tarif étudiant ») touche
# en général un seul domaine, donc un seul dossier et une seule équipe. Il facilite aussi les équipes autonomes et, le
# jour venu, l'extraction d'un domaine en service.
#
# **A4. Dans quels cas préférer le partitionnement technique ?**
#
# - quand les changements sont surtout **techniques** : refaire toute l'interface, changer de base de données ;
# - quand les équipes sont organisées par spécialité et vont le rester ;
# - quand l'application est petite et que la simplicité compte plus que le reste ;
# - quand chaque écran suit la même mécanique, sans vraie logique métier.
#
# **A5. Qu'est-ce que l'Entity Trap, et pourquoi l'éviter ?**
#
# C'est l'habitude de créer un composant par entité : gestionnaire de clients, gestionnaire de commandes... Trois
# défauts : le nom ne dit pas ce que fait le composant ; il attire tout ce qui touche de près ou de loin à l'entité ; il
# devient trop gros pour être testé et déployé sereinement. Dans le cours, le gestionnaire de commandes de Backbeat
# recevait 10 récits sur 20.
#
# **A6. Quand préférer l'approche par parcours à l'approche acteur / action ?**
#
# Quand **un type d'utilisateur domine** et que son activité est un **enchaînement** d'étapes : acheter, déclarer un
# sinistre, traiter un dossier. L'approche acteur / action prend l'avantage quand plusieurs rôles font des choses très
# différentes. En pratique, on commence souvent par le parcours, puis on complète avec les acteurs oubliés, y compris le
# système lui-même.

# %% [markdown]
# ## Partie B - Exercices originaux
#
# ### Exercice B1 - Les composants d'une salle d'enchères
#
# **Énoncé.** *Going, Going, Gone* est l'un des cas d'école du livre : une maison d'enchères veut ouvrir ses ventes à des
# milliers d'internautes, qui enchérissent en même temps que la salle. Les enchérisseurs regardent la vente en direct et
# proposent un prix. Le commissaire-priseur saisit les enchères de la salle et adjuge. Le système encaisse.
#
# a) Proposez une première carte par l'approche acteur / action.
# b) Un collègue propose un seul composant « Saisir une enchère », puisque les données sont les mêmes pour tous. Que
# répondez-vous ?
#
# **Rappels.** Le système est un acteur. Une même fonction peut avoir des besoins différents (cours 2, partie 4).

# %%
d = Diagram(13, 6.6, title=t("c8_x_ggg_title"), subtitle=t("c8_x_ggg_sub"), scale=0.92)
bidder, host = d.person(0.9, 4.9, t("c8_x_bidder")), d.person(0.9, 1.4, t("c8_x_auctioneer"))
watch = d.box(4.2, 5.6, t("c8_x_watch"), w=2.9, h=1.0, kind="primary")
online = d.box(4.2, 4.1, t("c8_x_online"), w=2.9, h=0.9, kind="primary")
room = d.box(4.2, 2.1, t("c8_x_room"), w=2.9, h=0.9, kind="accent")
run = d.box(4.2, 0.6, t("c8_x_run"), w=2.9, h=0.9, kind="accent")
rank = d.box(8.4, 4.1, t("c8_x_rank"), w=2.3, h=1.0, kind="blue")
charge = d.box(11.6, 4.1, t("c8_x_charge"), w=2.0, h=1.0, kind="plum")
for a, z in [(bidder, watch), (bidder, online), (host, room), (host, run), (online, rank)]:
    d.arrow(a, z, src="right", dst="left")
d.arrow(room, rank, src="right", dst="bottom")
d.arrow(rank, watch, src="top", dst="right")
d.arrow(rank, charge)
d.arrow(run, charge, src="right", dst="bottom")
d.note(4.2, 3.1, t("c8_x_split"))
d.show()

# %% [markdown]
# **Solution.**
#
# a) Six composants. L'enchérisseur *suit la vente* et *enchérit en ligne*. Le commissaire-priseur *saisit une enchère de
# la salle*, *ouvre et clôt un lot*. Le système *départage les enchères* (il garde l'ordre d'arrivée, qui fait foi) et
# *encaisse le gagnant*.
#
# b) La remarque est juste du point de vue fonctionnel. Mais les besoins s'opposent. Des milliers d'internautes
# enchérissent à la même seconde : il faut de l'**élasticité**, et si l'un d'eux est déconnecté, la vente continue. Le
# commissaire-priseur est seul : la charge est nulle, mais si son poste tombe, **toute la vente s'arrête** ; il lui faut
# de la **disponibilité**. Deux composants donc, et un troisième qui réunit les deux flux et décide de l'ordre.
#
# **Vérification.** Le livre arrive à un découpage voisin, avec d'autres noms et une répartition un peu différente. Il
# n'existe pas de corrigé unique. Une bonne question pour tester le vôtre : « puis-je dire le travail de chaque composant
# en une phrase sans *et* ? » Ici, *ouvrir et clore* contient un « et » : faut-il couper ? Non, car les deux gestes
# appartiennent au même cycle de vie. Le test alerte, il ne décide pas.
#
# > **À retenir.** On découpe d'abord selon la fonction, puis les caractéristiques peuvent séparer ce que la fonction
# > réunissait.
#
# ### Exercice B2 - Corriger des noms
#
# **Énoncé.** Une nouvelle équipe propose ces composants : `TicketManager`, `RefundOrder`, `VenueHandler`,
# `SeatService`, `PrintTicket`, `CommonUtils`. Écrivez un contrôle qui signale les noms douteux, puis proposez mieux.
#
# **Rappels.** Un bon nom contient un verbe d'action. Certains suffixes trahissent un nom creux.

# %%
names = ["TicketManager", "RefundOrder", "VenueHandler", "SeatService", "PrintTicket", "CommonUtils"]
print(t("c8_x_vague", names=", ".join(c8.vague_names(names))))

# %% [markdown]
# **Solution.** Quatre noms sur six sont signalés. Impossible de les corriger sans demander « que fait-il vraiment ? » :
#
# | Nom proposé | Question à poser | Noms possibles |
# |---|---|---|
# | `TicketManager` | émettre, renvoyer, contrôler ? | `IssueTickets`, `CheckEntry` |
# | `VenueHandler` | publier un concert ? payer la salle ? | `PublishEvent`, `SettleVenues` |
# | `SeatService` | bloquer ou dessiner le plan ? | `HoldSeats`, `DrawSeatMap` |
# | `CommonUtils` | commun à qui ? | à répartir, ou une vraie bibliothèque technique |
#
# **Vérification.** `RefundOrder` et `PrintTicket` passent le contrôle, et leur nom dit leur travail. Mais le contrôle est
# naïf : `OrderStuff` passerait aussi. Il ouvre une discussion lors d'une revue de code, il ne la remplace pas.
#
# > **À retenir.** Renommer n'est pas cosmétique. Si l'on ne trouve pas de verbe, c'est que le composant en cache
# > plusieurs.
#
# ### Exercice B3 - Désaturer un composant
#
# **Énoncé.** Quand un billet est vendu, *Émettre les billets* appelle directement : *Prévenir le spectateur*, *Suivre les
# ventes*, *Fidélité* et *Liste d'attente*. *Suivre les ventes* appelle aussi *Reverser aux salles*. Comparez trois
# solutions : (1) l'existant ; (2) *Prévenir le spectateur* se charge de la fidélité, *Suivre les ventes* de la liste
# d'attente ; (3) un événement « billet vendu » auquel chacun s'abonne. Calculez le plus grand $C_E$, le nombre total de
# liens et la longueur de la plus longue chaîne.
#
# **Rappels.** $C_E$ est le nombre de flèches sortantes. Un abonnement est aussi une dépendance : l'abonné connaît
# l'événement, donc la flèche va de l'abonné **vers** l'événement (le message, lui, voyage dans l'autre sens).

# %%
start, a, b, c, w, v = "issue_tickets", "notify", "report_sales", "x_loyalty", "x_waitlist", "settle_venues"
designs = {
    "c8_x_before": [(start, a), (start, b), (start, c), (start, w), (b, v)],
    "c8_x_after": [(start, a), (start, b), (a, c), (b, w), (b, v)],
    "c8_x_events": [(start, "x_publish")] + [(x, "x_publish") for x in (a, b, c, w)] + [(b, v)],
}
layouts = [{start: (1.1, 2.5), a: (3.7, 4.3), b: (3.7, 3.1), c: (3.7, 1.9), w: (3.7, 0.7), v: (6.2, 3.1)},
           {start: (1.1, 2.5), a: (3.7, 3.7), b: (3.7, 1.3), c: (6.2, 3.7), w: (6.2, 1.9), v: (6.2, 0.7)},
           {start: (1.1, 2.5), "x_publish": (3.7, 2.5), a: (6.2, 4.3), c: (6.2, 3.1), w: (6.2, 1.9), b: (6.2, 0.7),
            v: (3.7, 0.7)}]
fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.4))
for ax, (name, links), pos in zip(axes, designs.items(), layouts):
    d = Diagram(7.3, 5, title=t(name).capitalize(), ax=ax)
    boxes = {k: d.box(*xy, t("c8_" + k).replace(" ", "\n", 1), w=1.95, h=0.85, fontsize=9.5,
                      kind={start: "blue", "x_publish": "accent"}.get(k, "primary")) for k, xy in pos.items()}
    for x, z in links:
        out, into = ("right", "left") if pos[z][0] > pos[x][0] else ("left", "right")
        d.arrow(boxes[x], boxes[z], ls="--" if "x_publish" in (x, z) else "-", src=out, dst=into)
    d.check()
    g = nx.DiGraph(links)
    print(t("c8_x_total", case=t(name), m=max(deg for _, deg in g.out_degree), total=g.number_of_edges(),
            path=nx.dag_longest_path_length(g)))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** (1) $C_E$ maximal 4, 5 liens, chaîne de 2. (2) $C_E$ maximal 2, toujours 5 liens. (3) $C_E$ maximal 2, 6
# liens : l'événement s'ajoute au graphe.
#
# La solution (2) a les meilleurs chiffres, et c'est pourtant **la pire** : pourquoi *Prévenir le spectateur* saurait-il
# quoi que ce soit de la fidélité ? On a déplacé la connaissance vers un composant qui n'a aucune raison de l'avoir. La
# loi de Déméter demande de confier chaque connaissance à **celui que cela concerne**, pas au premier voisin libre.
#
# La solution (3) convient bien : les quatre suites sont indépendantes. Son prix : *Émettre les billets* ne sait plus si
# la suite a eu lieu, et le parcours ne se lit plus en un seul endroit.
#
# **Vérification.** Ajoutez un cinquième intéressé. Dans (1), il faut modifier *Émettre les billets*. Dans (3), non :
# c'est le vrai gain, et aucun des trois chiffres ne le montre.
#
# > **À retenir.** Une métrique de couplage décrit une structure, pas sa pertinence. Il faut lire le graphe *et* les noms.
#
# ### Exercice B4 - Faire parler l'historique
#
# **Énoncé.** Vous avez les 400 derniers commits de Backbeat : pour chacun, la liste des composants touchés (données
# simulées). Trouvez des paires de composants qui changent ensemble **sans** qu'aucun appel ne les relie.
#
# **Rappels.** Pour une paire, on divise le nombre de commits qui touchent les deux par le nombre de commits du moins
# modifié des deux. À 100 %, l'un ne change jamais sans l'autre.

# %%
commits, static = c8.commit_history(np.random.default_rng(4))
scores = sorted(c8.change_coupling(commits).items(), key=lambda kv: kv[1])
fig, ax = plt.subplots(figsize=(10, 3.8))
names = [" + ".join(sorted(t("c8_" + c) for c in pair)) for pair, _ in scores]
bars = ax.barh(names, [100 * v for _, v in scores], color=[GREEN if p in static else RED for p, _ in scores], height=0.65)
for bar, (_, v) in zip(bars, scores):
    ax.text(bar.get_width() + 0.8, bar.get_y() + bar.get_height() / 2, fmt(v, 0, pct=True), va="center", fontsize=9)
ax.grid(axis="y", visible=False)
ax.set_xlabel("%")
ax.set_xlim(0, 55)
ax.legend([plt.Rectangle((0, 0), 1, 1, color=k) for k in (GREEN, RED)], [t("c8_x_hist_static"), t("c8_x_hist_hidden")],
          loc="lower right")
title(ax, t("c8_x_hist_title"), t("c8_x_hist_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** *Bloquer les sièges* et *Encaisser* changent ensemble dans 43 % des cas, alors qu'aucun appel ne les
# relie. C'est le couplage temporel du cours : la durée du blocage est écrite aux deux endroits. Remèdes possibles : en
# faire un réglage unique, ou laisser *Encaisser* demander « ce blocage est-il encore valable ? », ce qui rend le lien
# visible dans le code.
#
# **Vérification.** La règle cachée a été placée volontairement dans les données simulées, et la méthode la retrouve. Sur
# un vrai dépôt, elle donne aussi des faux positifs : un renommage général touche tout le monde. Adam Tornhill a
# popularisé ce type d'analyse dans « Your Code as a Crime Scene ».
#
# > **À retenir.** Le code montre qui appelle qui. L'historique montre qui **change** avec qui. Il faut les deux.
#
# ### Exercice B5 - Accueillir une nouvelle demande
#
# **Énoncé.** Backbeat veut permettre à un spectateur de **revendre** son billet à un autre, au prix d'achat. Quels
# composants créer, modifier ou laisser tels quels ? Déroulez les cinq étapes de la boucle.
#
# **Rappels.** Proposer, confier les récits, relire les responsabilités, confronter aux caractéristiques, restructurer.

# %% [markdown]
# **Solution.** Une réponse possible :
#
# 1. **Proposer.** Parcours : mettre en vente, trouver un acheteur, payer, annuler l'ancien billet, en émettre un nouveau,
#    rembourser le vendeur. Un seau vide apparaît : *Revendre un billet*.
# 2. **Confier.** « Mettre mon billet en vente » : nouveau composant. « Payer » : *Encaisser*, inchangé. « Annuler et
#    réémettre » : *Émettre les billets*, qui ne savait pas annuler. « Rembourser » : *Encaisser* sait déjà le faire.
# 3. **Relire.** Tentation : faire tout piloter par *Émettre les billets*. Sa phrase deviendrait « émet les billets *et*
#    organise leur revente ». Non : *Revendre un billet* conduit le parcours, *Émettre les billets* obéit.
# 4. **Confronter.** La sécurité devient centrale : à aucun moment deux billets valides ne doivent exister pour un même
#    siège. L'annulation et la réémission forment un couplage temporel fort : une seule transaction, dans un seul
#    composant.
# 5. **Restructurer.** *Contrôler l'entrée* doit apprendre qu'un billet peut être annulé. S'il travaille hors ligne avec
#    une liste téléchargée le matin, un billet revendu à midi pose un problème : la demande a révélé une hypothèse cachée.
#
# **Vérification.** Avez-vous trouvé l'étape 5 ? C'est la plus utile : une nouvelle fonction coûte rarement cher là où on
# l'ajoute, mais là où elle contredit une hypothèse.
#
# > **À retenir.** La boucle sert autant à faire évoluer un système qu'à en créer un. Elle montre vite où se trouve le
# > travail caché.
#
# **Retour aux cours :** [trouver](08_lecture_1_finding_components.ipynb), [affiner](08_lecture_2_refining_and_coupling.ipynb).
