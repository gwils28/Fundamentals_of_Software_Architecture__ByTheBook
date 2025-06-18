# %% [markdown]
# # Chapitre 1 - Cours : qu'est-ce que l'architecture logicielle ?
#
# [English version](../../en/01_introduction/01_lecture_1_what_is_architecture.ipynb)
#
# On parle souvent d'architecture comme d'un schéma avec des boîtes et des flèches. Le schéma n'en montre
# qu'une partie. Ce cours donne une définition complète, puis présente les trois lois qui reviendront dans
# tout le dépôt. La première, « tout est compromis », ne sera pas seulement affirmée : nous allons la
# **mesurer** sur une décision très ordinaire.
#
# Plan :
# 1. Backbeat, notre fil rouge
# 2. Les quatre dimensions d'une architecture
# 3. Première loi : tout est compromis
# 4. Deuxième loi : le pourquoi compte plus que le comment
# 5. Troisième loi : une gamme, pas un interrupteur
# 6. Ce que l'on attend d'un architecte
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 1. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import ch01_intro as c1
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, PRIMARY, SECONDARY, INK
set_style()

# %% [markdown]
# ## 1. Backbeat, notre fil rouge
#
# **Backbeat** est une entreprise fictive qui vend des billets pour des clubs de jazz et des festivals. Elle
# nous suivra du premier au dernier chapitre. Son problème tient en une phrase : le trafic est calme presque
# toujours, puis il explose à la minute où un grand festival ouvre ses ventes.
#
# | Étape | Développeurs | Trafic normal | Pic d'ouverture | Salles |
# |---|---|---|---|---|
# | « Club » (débuts) | 4 | 5 requêtes/s | 40 | 12 |
# | « Réseau » | 18 | 40 | 600 | 150 |
# | « Festival » | 60 | 150 | 6 000 | 900 |
#
# Une architecture adaptée à la première ligne ne l'est pas à la troisième, et l'inverse est tout aussi vrai.
# Gardez cette idée en tête : **une architecture n'est bonne que dans un contexte**.
#
# ## 2. Les quatre dimensions d'une architecture
#
# Décrire une architecture en disant « ce sont des microservices » revient à décrire une maison en disant
# « elle est en bois ». C'est vrai, et très incomplet. Richards et Ford proposent quatre dimensions.

# %%
d = Diagram(12, 6, title=t("c1_dims_title"), subtitle=t("c1_dims_sub"))
center = d.box(6, 3, t("c1_system"), w=2.4, h=1.2, kind="dark", bold=True)
for x, y, key, kind in [(2.1, 4.8, "char", "primary"), (9.9, 4.8, "comp", "blue"),
                        (2.1, 1.2, "style", "accent"), (9.9, 1.2, "dec", "plum")]:
    d.arrow(d.box(x, y, t(f"c1_dim_{key}"), w=4.0, h=1.5, kind=kind), center)
d.show()

# %% [markdown]
# - Les **caractéristiques** sont les qualités que le système doit avoir : disponibilité, scalabilité,
#   sécurité. Elles ne disent rien de ce que fait le logiciel, mais de *comment* il doit se comporter
#   (chapitres 4 à 7).
# - Les **composants logiques** portent le comportement : réserver un siège, encaisser, émettre un billet
#   (chapitre 8).
# - Le **style** est la forme générale, choisie en fonction des deux premières (chapitres 9 à 19).
# - Les **décisions** sont les règles que tout le monde suit pendant la construction (chapitre 21).
#
# > **Intuition.** Pour une maison : les caractéristiques sont « bien isolée, résiste aux séismes » ; les
# > composants sont la cuisine et les chambres ; le style est « ossature bois » ou « béton » ; les décisions
# > sont « aucun percement dans ce mur porteur ».
#
# La quatrième dimension est la plus oubliée. Voici une décision typique chez Backbeat : *seule la couche
# métier accède à la base de données*.

# %%
d = Diagram(9, 5, title=t("c1_rule_title"), subtitle=t("c1_rule_sub"))
ui = d.box(3.6, 4.3, t("c1_layer_ui"), w=4.6, kind="blue")
biz = d.box(3.6, 2.6, t("c1_layer_biz"), w=4.6, kind="primary")
db = d.db(3.6, 0.8, t("database"), w=3.0)
d.arrow(ui, biz)
d.arrow(biz, db)
d.arrow(ui, db, color="#B8413B", curve=-0.75, src="right", dst="right", ls=":")
d.cross(6.75, 2.6)
d.text(7.0, 1.9, t("c1_shortcut"), ha="left", fontstyle="italic")
d.show()

# %% [markdown]
# Un développeur pressé contournera peut-être la règle, avec un vrai gain de vitesse sur une page. Mais le
# jour où le schéma de la base change, il faudra aussi corriger les pages de vente. La règle existait pour
# éviter cela. **Une décision n'a de valeur que si l'on vérifie qu'elle est suivie** : le chapitre 6 montre
# comment automatiser cette vérification.
#
# ## 3. Première loi : tout est compromis
#
# > **Première loi.** Dans l'architecture logicielle, tout est affaire de compromis.
#
# Prenons une question banale : après un achat, faut-il envoyer l'e-mail de confirmation *pendant* la requête,
# ou le déposer dans une file et l'envoyer *après* ?

# %%
fig, axes = plt.subplots(1, 2, figsize=(11.5, 3.2))
d = Diagram(6.4, 3.2, title=t("c1_inside"), ax=axes[0])
who = d.person(0.7, 2.2, t("customer"))
buy = d.box(2.8, 2.2, t("c1_purchase"), w=1.6, kind="primary")
mail = d.box(5.3, 2.2, t("c1_email"), w=1.6, kind="primary")
d.arrow(who, buy)
d.arrow(buy, mail)
d.note(3.2, 0.6, t("c1_waits"))
d.check()
d = Diagram(6.4, 3.2, title=t("c1_after"), ax=axes[1])
who = d.person(0.7, 2.2, t("customer"))
buy = d.box(2.5, 2.2, t("c1_purchase"), w=1.4, kind="primary")
queue = d.queue(4.1, 2.2, t("c1_mail_queue"), w=1.2, slots=3)
mail = d.box(5.6, 2.2, t("c1_email"), w=1.2, kind="accent")
d.arrow(who, buy)
d.arrow(buy, queue, ls="--")
d.arrow(queue, mail, ls="--")
d.note(3.2, 0.6, t("c1_no_wait"))
d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# « Après, évidemment ! » C'est la réponse habituelle. Simulons les deux options. Un achat prend 200 ms en
# moyenne (commande et paiement), un e-mail 60 ms, et 8 achats peuvent être traités en même temps. Avec la
# file, 3 processus d'arrière-plan envoient les e-mails.

# %%
loads = np.arange(4, 39, 2)
runs = {m: [c1.checkout(m, r, np.random.default_rng(7)) for r in loads] for m in ("inside", "after")}
fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2))
for mode, color in (("inside", BLUE), ("after", GREEN)):
    p95 = np.array([np.percentile(r.response, 95) for r in runs[mode]])
    axes[0].plot(loads, p95, color=color, marker="o")
    axes[1].plot(loads, [r.pending for r in runs[mode]], color=color, marker="o")
axes[0].set_ylim(0, 2)
axes[0].text(16, 0.62, t("c1_inside"), color=BLUE, ha="center", fontsize=9.5)
axes[0].text(31, 0.18, t("c1_after"), color=GREEN, ha="center", fontsize=9.5)
axes[1].text(12, 1.15, t("c1_after"), color=GREEN, ha="center", fontsize=9.5)
axes[1].text(20, 0.1, t("c1_inside"), color=BLUE, ha="center", fontsize=9.5)
for ax in axes:
    ax.set_xlabel(t("c1_rps"))
axes[0].set_ylabel(t("c1_seconds"))
axes[1].set_ylabel(t("c1_pending"))
title(axes[0], t("c1_wait_title"), t("c1_wait_sub"))
title(axes[1], t("c1_mail_title"), t("c1_mail_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, l'envoi différé gagne nettement dès que la charge monte : libérés de l'e-mail, les
# 8 processus absorbent plus d'achats. À droite, le prix de ce gain : à chaque instant, des clients ont payé
# et n'ont **pas encore** reçu leur confirmation. Si la file est perdue, ces e-mails le sont aussi. Il faut
# donc une file durable, une surveillance, des nouveaux essais, et une réponse à « et si l'envoi échoue ? ».
#
# | | Pendant l'achat | Après l'achat |
# |---|---|---|
# | Attente du client | plus longue, sensible à la charge | plus courte |
# | Panne du service d'e-mail | **bloque la vente** | la vente continue |
# | Si l'e-mail échoue | on le sait tout de suite, on peut prévenir le client | on l'apprend plus tard, il faut le détecter |
# | Pièces à exploiter | aucune de plus | une file, des processus, des alertes |
# | À choisir si | faible charge, petite équipe | pics de charge, envoi non essentiel à la vente |
#
# Aucune colonne ne gagne partout. Le livre en tire deux conséquences :
#
# - **si une option semble n'avoir que des avantages, c'est que l'on n'a pas encore trouvé ses inconvénients** ;
# - **une analyse de compromis n'est jamais faite une fois pour toutes** : à 5 achats par seconde, la réponse
#   raisonnable pour Backbeat n'est pas la même qu'à 35.
#
# ## 4. Deuxième loi : le pourquoi compte plus que le comment
#
# > **Deuxième loi.** Savoir pourquoi est plus important que savoir comment.
#
# Un nouvel arrivant peut lire le code et comprendre *comment* les e-mails partent. Il ne peut pas deviner
# *pourquoi* une file a été ajoutée. S'il croit que c'était une mode, il la supprimera « pour simplifier » et
# la prochaine ouverture de festival bloquera les ventes.
#
# La raison dépend des priorités du moment. Pour le voir, notons trois façons de construire Backbeat sur trois
# critères (simplicité, tenue des pics, autonomie des équipes), puis faisons varier l'importance de chaque
# critère. Les notes sont inventées ; c'est le **mécanisme** qui nous intéresse.

# %%
names = list(c1.OPTIONS)
grid = np.linspace(0, 2, 81)
best = np.array([[names.index(c1.best_option({"simplicity": 1, "peak": p, "autonomy": a})) for p in grid]
                 for a in grid])
fig, ax = plt.subplots(figsize=(7.6, 5))
ax.pcolormesh(grid, grid, best, cmap=ListedColormap(["#DCE6F1", SECONDARY[100], PRIMARY[200]]), shading="nearest")
for i, name in enumerate(names):
    yy, xx = np.nonzero(best == i)
    ax.text(grid[xx].mean(), grid[yy].mean(), t(f"c1_opt_{name}"), ha="center", va="center", color=INK,
            fontsize=10, fontweight="bold")
ax.set_xlabel(t("c1_w_peak"))
ax.set_ylabel(t("c1_w_auto"))
ax.grid(False)
title(ax, t("c1_map_title"), t("c1_map_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Les options n'ont pas changé, seules les priorités ont bougé, et la meilleure réponse change
# avec elles. La bande des « quelques services » est étroite, mais elle existe : quand rien ne domine, la
# solution intermédiaire l'emporte. Documenter une architecture sans dire où l'on se trouvait sur cette carte,
# c'est perdre l'information la plus utile. Le chapitre 21 donne un format court pour l'écrire.
#
# ## 5. Troisième loi : une gamme, pas un interrupteur
#
# > **Troisième loi.** La plupart des décisions ne sont pas binaires : elles se situent entre deux extrêmes.
#
# « Une base partagée ou une base par service ? » La question est mal posée, car il existe des positions
# intermédiaires.

# %%
d = Diagram(12, 4.2, title=t("c1_spec_title"), subtitle=t("c1_spec_sub"))
d.arrow((0.4, 1.35), (11.6, 1.35), style="<|-|>", color=PRIMARY[600], lw=2)
for i, kind in enumerate(["blue", "blue", "accent", "primary"]):
    b = d.box(1.6 + 2.93 * i, 2.8, t(f"c1_spec_{i}"), w=2.6, h=1.1, kind=kind)
    d.ax.plot([b.x, b.x], [1.35, 2.25], color=PRIMARY[400], lw=1, ls=":")
    d.ax.scatter([b.x], [1.35], s=60, color=PRIMARY[700], zorder=5)
d.text(0.4, 0.75, t("c1_spec_left"), ha="left")
d.text(11.6, 0.75, t("c1_spec_right"), ha="right")
d.show()

# %% [markdown]
# Le travail de l'architecte consiste rarement à choisir un extrême. Il consiste à trouver **la position la
# moins mauvaise pour ce contexte**, et à savoir quel changement (un nouveau pic, une équipe de plus) la
# ferait se déplacer.
#
# ## 6. Ce que l'on attend d'un architecte
#
# Le titre varie d'une entreprise à l'autre, mais le livre relève huit attentes constantes. Nous les
# regroupons ici en trois familles.

# %%
d = Diagram(12, 6.2, title=t("c1_exp_title"), subtitle=t("c1_exp_sub"))
families = [("primary", [0, 1, 2]), ("blue", [3, 4, 5]), ("accent", [6, 7])]
for col, (kind, items) in enumerate(families):
    x = 2.05 + 3.95 * col
    d.zone(x, 3.0, 3.7, 5.7, t(f"c1_exp_f{col}"), kind=kind, ls="-", fontsize=11)
    for row, i in enumerate(items):
        d.box(x, 4.45 - 1.6 * row, t(f"c1_exp_{i}"), w=3.3, h=1.15, kind=kind)
d.show()

# %% [markdown]
# Deux d'entre elles surprennent souvent les développeurs :
#
# - **Guider plutôt qu'imposer.** « Utilisez React » est un choix technique. « Utilisez un framework réactif »
#   est une décision d'architecture : elle donne une direction et laisse l'équipe choisir l'outil. On ne nomme
#   un produit que si une caractéristique précise (performance, disponibilité) en dépend.
# - **Naviguer dans la politique.** Un développeur peut changer une classe sans demander l'avis de personne.
#   Un architecte qui interdit aux autres applications de lire la base des clients verra presque tout le monde
#   contester. Il devra expliquer, négocier, parfois céder (chapitres 24 et 25).
#
# > **À retenir.** Une architecture se décrit par quatre dimensions : caractéristiques, composants logiques,
# > style, décisions. Trois lois la gouvernent : tout est compromis, le pourquoi compte plus que le comment,
# > et les choix se font sur une gamme. Une architecture n'est pas « bonne » dans l'absolu : elle est adaptée,
# > ou non, à un contexte.
#
# **Suite :** [exercices](01_exercises.ipynb), puis [chapitre 2, penser en architecte](../02_architectural_thinking/README.md).
