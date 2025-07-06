# %% [markdown]
# # Chapitre 2 - Cours 2 : analyser les compromis, comprendre le métier, continuer à coder
#
# [English version](../../en/02_architectural_thinking/02_lecture_2_trade_offs_and_coding.ipynb)
#
# On trouve en ligne la documentation de toutes les technologies. On n'y trouve pas la réponse à « laquelle
# convient à *Backbeat*, cette année, avec cette équipe ? ». C'est ce que Mark Richards résume ainsi :
# l'architecture, c'est ce que l'on ne peut pas chercher sur Google ni demander à un modèle de langage. Il reste
# donc à savoir **analyser un compromis**. Nous allons en dérouler un entièrement.
#
# Plan :
# 1. La question : un sujet ou des files ?
# 2. L'avantage évident
# 3. Les inconvénients qu'il faut aller chercher
# 4. La troisième voie, et le tableau final
# 5. Les objectifs du métier
# 6. Le piège du goulot d'étranglement
# 7. Rester proche du code
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 2. Le livre
# traite l'arbitrage entre sujet et files sur un site d'enchères ; les textes, figures, données et simulations de
# ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch02_thinking as c2
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, INK2, PRIMARY, RED
set_style()

# %% [markdown]
# ## 1. La question : un sujet ou des files ?
#
# Quand un billet est vendu, trois modules de Backbeat veulent le savoir : **Billets** (émettre le billet),
# **Reversements** (ce que l'on doit à la salle) et **Rapports** (les statistiques). On a décidé de les prévenir par
# des messages asynchrones : Commandes dépose un message et n'attend pas de réponse. Deux montages sont possibles.
#
# - Un **sujet** (*topic*) fonctionne comme une radio : l'émetteur parle une fois, tous les abonnés entendent.
# - Une **file** (*queue*) fonctionne comme une boîte aux lettres : chaque message est retiré par **un** seul
#   lecteur. Pour prévenir trois destinataires, il faut trois boîtes, et y déposer trois lettres.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4))
c2.channel_panel(axes[0], "topic", t("c2_topic"))
c2.channel_panel(axes[1], "queues", t("c2_queues"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Les flèches sont en pointillés : ce sont des messages asynchrones. À gauche, Commandes ne connaît que le sujet. À
# droite, Commandes connaît les trois destinataires.
#
# ## 2. L'avantage évident
#
# Six mois plus tard, le marketing demande un programme de **fidélité** : un point par billet acheté. Que faut-il
# modifier ?

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))
c2.channel_panel(axes[0], "topic", t("c2_topic_add"), loyalty=True)
c2.channel_panel(axes[1], "queues", t("c2_queues_add"), loyalty=True)
handles = [plt.Rectangle((0, 0), 1, 1, fc=fc, ec=ec) for fc, ec in ((PRIMARY[100], GREEN), ("#F2DAD8", RED))]
fig.tight_layout(rect=(0, 0.06, 1, 1))
fig.legend(handles, [t("c2_add_legend_new"), t("c2_add_legend_mod")], loc="lower center", ncols=2)
plt.show()

# %% [markdown]
# **Lecture.** En vert ce qui est ajouté, en rouge ce qui doit être modifié et relivré, en gris ce qui ne change pas.
#
# Avec le sujet, le module Fidélité s'abonne, et c'est tout. Avec les files, il faut créer une file **et** modifier
# Commandes, le module le plus sensible de l'entreprise. Le sujet gagne donc en **extensibilité** et en
# **découplage** : l'émetteur ignore qui l'écoute.
#
# À ce stade, la plupart des équipes concluent. C'est exactement le moment d'appliquer la première loi : si une
# option n'a que des avantages, il faut encore chercher. Le livre cite Rich Hickey, le créateur du langage Clojure :
# les programmeurs connaissent les bénéfices de tout et les compromis de rien.
#
# ## 3. Les inconvénients qu'il faut aller chercher
#
# ### 3.1 Tout le monde reçoit tout
#
# Un sujet porte **un seul message, le même pour tous**. Il doit donc contenir la réunion de tous les besoins.
# Regardons qui reçoit quoi.

# %%
c2.fields_figure()

# %% [markdown]
# **Lecture.** Une case rouge est un champ reçu sans besoin. Le module Rapports, qui ne fait que des moyennes, reçoit
# le nom et l'e-mail des clients ainsi que la référence bancaire. Deux problèmes en découlent :
#
# - **confidentialité** : chaque abonné, présent ou *futur*, voit toutes les données. S'abonner à un sujet ne prive
#   personne de ses messages : une écoute indiscrète passe inaperçue. Sur une file, un lecteur de trop **vole** des
#   messages, et leur absence finit par se remarquer ;
# - **contrat unique** : si Reversements a besoin d'un nouveau champ, le message change pour tout le monde. Avec
#   trois files, on ne change qu'une lettre sur trois.
#
# On peut atténuer (droits d'accès sur le sujet, chiffrement de certains champs, message minimal avec un numéro de
# commande et un appel pour lire le détail). Chaque remède a son prix : le dernier, par exemple, ramène des appels
# synchrones vers Commandes.
#
# ### 3.2 Qui a besoin d'aide ?
#
# Les trois destinataires ne vont pas à la même vitesse : 35 ms par message pour Reversements, 45 ms pour Billets,
# 90 ms pour Rapports. Simulons l'ouverture d'une vente : 5 messages par seconde en temps normal, 80 à l'ouverture,
# puis un retour progressif au calme. Trois politiques :
#
# - **effectif fixe** : 2 processus par destinataire, quoi qu'il arrive ;
# - **même effectif pour tous** : le seul signal disponible est le débit publié ; chacun reçoit le nombre de processus
#   qui conviendrait au destinataire *moyen* ;
# - **effectif propre à chaque file** : on mesure la longueur de chaque file, et l'on ajuste chaque destinataire.

# %%
policies = {"fixed": BLUE, "same": AMBER, "own": GREEN}
runs = {p: c2.scale_consumers(p, np.random.default_rng(4)) for p in policies}
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.4), width_ratios=(1.5, 1))
for policy, color in policies.items():
    minutes, backlog, workers = runs[policy]
    axes[0].plot(minutes, backlog["reporting"], color=color, label=t(f"c2_pol_{policy}"))
    print(t("c2_p_scale", name=t(f"c2_pol_{policy}"), peak=fmt(backlog["reporting"].max(), 0),
            end=fmt(backlog["reporting"][-1], 0), paid=fmt(sum(w.sum() for w in workers.values()) / 60, 0)))
axes[0].set_ylim(0, 23500)
axes[0].legend(loc="upper right")
axes[0].set_xlabel(t("c2_scale_x"))
axes[0].set_ylabel(t("c2_scale_y"))
title(axes[0], t("c2_scale_title"), t("c2_scale_sub"))
left = np.zeros(3)
for name, shade in zip(c2.CONSUMER_S, (PRIMARY[600], PRIMARY[400], PRIMARY[200])):
    paid = np.array([runs[p][2][name].sum() / 60 for p in policies])
    axes[1].barh(range(3), paid, left=left, color=shade, label=t("bb_" + name))
    left += paid
axes[1].set_yticks(range(3), [t(f"c2_pol_{p}_short") for p in policies])
axes[1].set_ylim(2.6, -1.0)
axes[1].grid(axis="y", visible=False)
axes[1].set_xlabel(t("c2_cost_x"))
axes[1].legend(loc="upper center", ncols=3, handlelength=1, columnspacing=1)
title(axes[1], t("c2_cost_title"), t("c2_cost_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, avec un effectif fixe, Rapports accumule jusqu'à 19 500 messages et met trois quarts d'heure à
# s'en remettre. Avec le même effectif pour tous, il monte encore à 7 600, et il lui en reste 1 700 au bout d'une
# heure : il reçoit autant de processus que Reversements, qui va deux fois et demie plus vite, et on lui en retire dès
# que le débit baisse. Avec un réglage par file, il ne dépasse pas 2 100 et se vide en deux minutes.
#
# À droite, le coût : 302 minutes de travail payées contre 292 (et 360 pour l'effectif fixe). **On ne paie presque pas
# plus, on répartit mieux.**
#
# > **Nuance importante.** Le livre précise que ce point dépend de la technologie. Certains produits mesurent le
# > retard de chaque abonné d'un sujet, ce qui supprime l'essentiel du problème. D'où une règle de prudence : *un
# > compromis se vérifie sur l'outil réellement utilisé, pas sur le schéma*.
# >
# > Le modèle ignore aussi beaucoup de choses : le temps de démarrage d'un processus, la base de données qui sature
# > derrière, l'ordre des messages.
#
# ## 4. La troisième voie, et le tableau final
#
# La troisième loi rappelle que la plupart des décisions ne sont pas binaires. Il existe ici un montage
# intermédiaire, que propose par exemple le protocole AMQP : l'émetteur publie vers un **aiguillage** (*exchange*),
# qui recopie le message dans **une file par destinataire**.

# %%
c2.exchange_figure()

# %% [markdown]
# On retrouve l'émetteur découplé du sujet et les files mesurables. Mais le contenu reste le même pour tous, sauf à
# ajouter une étape de transformation, et une règle d'aiguillage mal écrite peut faire disparaître des messages sans
# bruit. Résumons les trois montages.

# %%
c2.channels_figure()

# %% [markdown]
# Ces notes sont un jugement, et vous avez le droit de ne pas être d'accord : discutez-les case par case, c'est leur
# fonction. Le tableau ne dit pas quoi choisir. Il montre **quelle question poser au métier** :
#
# | Si pour Backbeat, l'essentiel est... | Alors | Ce que l'on accepte de perdre |
# |---|---|---|
# | d'ajouter souvent de nouveaux services à l'écoute | un sujet | la confidentialité fine, les contrats sur mesure |
# | de protéger des données sensibles | des files directes | chaque ajout touche Commandes |
# | de tenir des pics inégaux et de rester extensible | un aiguillage et des files | une pièce de plus à exploiter |
# | d'avoir le moins de pièces possible à 4 développeurs | peut-être *aucun* message : un appel direct | l'autonomie, qui ne manque pas encore |
#
# La dernière ligne compte : « ne rien ajouter » est toujours une option, et elle mérite sa ligne dans le tableau.
#
# > **La méthode, réutilisable partout.** (1) Écrire l'avantage évident. (2) Chercher activement ce qui devient plus
# > difficile : sécurité, évolution, exploitation, coût. (3) Chercher une option intermédiaire. (4) Demander au métier
# > ce qui compte le plus. (5) Écrire le choix *et son pourquoi*.
#
# ## 5. Les objectifs du métier
#
# L'étape 4 suppose de comprendre le métier. Or le métier ne parle pas d'élasticité ni de déployabilité. Il parle de
# dates, de concurrents, de clients. L'architecte **traduit**.

# %%
d = Diagram(12, 5.6, title=t("c2_biz_title"), subtitle=t("c2_biz_sub"))
for i, (y, kind) in enumerate(zip((4.85, 3.5, 2.15, 0.8), ("primary", "blue", "accent", "plum"))):
    said = d.box(2.6, y, t(f"c2_biz_{i}"), w=4.4, h=1.0, kind="neutral", fontsize=10)
    d.arrow(said, d.box(9.3, y, t(f"c2_cha_{i}"), w=4.4, h=0.8, kind=kind, fontsize=10.5, bold=True), lw=1.8)
d.show()

# %% [markdown]
# Une même phrase peut cacher plusieurs caractéristiques, et une phrase banale peut cacher la plus importante. La
# date d'ouverture d'un festival, par exemple, implique une hausse de trafic *brutale* : ce n'est pas la même chose
# qu'une croissance régulière. Cette traduction occupe les quatre prochains chapitres du livre consacrés aux
# caractéristiques (4 à 7).
#
# ## 6. Le piège du goulot d'étranglement
#
# Dernière composante de l'état d'esprit : l'architecte doit-il encore coder ? Les auteurs sont catégoriques : oui,
# pour garder de la profondeur et sentir les difficultés de l'équipe. Mais il y a une mauvaise façon de le faire, qui
# est aussi la plus tentante : se réserver **le code le plus difficile**, celui dont tout le reste dépend.
#
# Le problème est arithmétique. Un architecte passe l'essentiel de sa semaine en réunions et en échanges. Supposons
# qu'il lui reste **1,25 jour** par semaine pour coder. L'équipe (5 personnes) termine 5 fonctionnalités par semaine,
# dont 30 % touchent le code critique, à raison de 2 jours chacune. Il arrive donc $5 \times 0{,}3 \times 2 = 3$
# jours de travail par semaine devant une personne qui en offre 1,25.
#
# Comparons avec une équipe qui prend le code critique en charge. Pour être honnêtes, comptons son apprentissage : elle
# y passe 50 % de temps en plus pendant les huit premières semaines.

# %%
weeks = np.arange(0, 27)
ready, kept = c2.deliveries("architect", np.random.default_rng(3))
_, given = c2.deliveries("team", np.random.default_rng(3))
count = {k: np.array([(v <= w).sum() for w in weeks]) for k, v in (("ready", ready), ("kept", kept), ("given", given))}
shares = np.arange(0, 0.51, 0.05)
mean = {o: [np.mean([(c2.deliveries(o, np.random.default_rng(s), share=p)[1] <= 26).sum() for s in range(100)])
            for p in shares] for o in ("architect", "team")}
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.5))
axes[0].plot(weeks, count["given"], color=GREEN, label=t("c2_bot_team"))
axes[0].plot(weeks, count["kept"], color=BLUE, label=t("c2_bot_architect"))
axes[0].fill_between(weeks, count["kept"], count["ready"], color=AMBER, alpha=0.3, label=t("c2_bot_ready"))
axes[0].set_xlabel(t("c2_bot_x"))
axes[0].set_ylabel(t("c2_bot_y"))
axes[0].legend(loc="upper left")
title(axes[0], t("c2_bot_title"), t("c2_bot_sub"))
for owner, color in (("team", GREEN), ("architect", BLUE)):
    axes[1].plot(100 * shares, mean[owner], color=color, marker="o", label=t(f"c2_bot_{owner}"))
axes[1].axvline(12.5, color=INK2, ls="--", lw=1)
axes[1].text(13.5, 72, t("c2_load_limit"), color=INK2, fontsize=9)
axes[1].set_ylim(60, 145)
axes[1].set_xlabel(t("c2_load_x") + " (%)")
axes[1].set_ylabel(t("c2_load_y"))
axes[1].legend(loc="upper right")
title(axes[1], t("c2_load_title"), t("c2_load_sub"))
fig.tight_layout()
plt.show()
for w in (4, 8, 26):
    print(t("c2_p_deliver", w=w, **{k: v[w] for k, v in count.items()}))

# %% [markdown]
# **Lecture.** À gauche, une simulation. Au bout de 26 semaines, l'équipe a terminé sa part de 130 fonctionnalités,
# mais 109 seulement sont livrées : 21 attendent l'architecte (zone ambrée), et cette zone s'élargit chaque semaine.
# En confiant le code critique à l'équipe, on en livre 120. Même pendant ses semaines d'apprentissage, l'équipe reste
# devant : 34 fonctionnalités contre 30 à la huitième semaine.
#
# À droite, la nuance. Sous 12,5 % de fonctionnalités critiques, l'architecte absorbe tout, et l'écart entre les deux
# organisations reste faible (2 ou 3 fonctionnalités). Le piège se referme **au-delà de son temps disponible**, et il
# se referme d'un coup. Comme personne ne connaît cette part à l'avance, mieux vaut ne pas se placer sur ce chemin.
#
# Le modèle ne voit pas d'autres coûts : une équipe qui ne comprend pas le cœur de son système, et un projet qui
# s'arrête quand une seule personne tombe malade. Il ignore aussi l'argument inverse : parfois, l'architecte est
# réellement le seul à savoir. Dans ce cas, la bonne réponse est de programmer **à deux**, pour transmettre.
#
# ## 7. Rester proche du code
#
# Le livre propose de déléguer le chemin critique et de prendre une petite fonctionnalité métier **prévue une à trois
# itérations plus tard**. Si l'architecte est happé par une semaine de réunions, personne n'attend.

# %%
c2.ahead_figure()

# %% [markdown]
# Et si l'on ne peut pas du tout développer avec l'équipe ? Cinq façons de garder la main :
#
# | Activité | Ce qu'elle apporte | Le piège |
# |---|---|---|
# | **Prototypes** pour trancher entre deux solutions | on compare des faits, pas des brochures | un prototype sale devient vite le modèle que tout le monde recopie : l'écrire proprement |
# | **Dette technique** | libère l'équipe, rarement urgent | prendre un gros chantier et le laisser à moitié fait |
# | **Correction de bugs** | montre où l'architecture fait mal | n'en tirer aucune leçon |
# | **Automatisation** : outils, contrôles de l'architecture | rend service tous les jours (chapitre 6) | un outil que seul l'architecte comprend : un nouveau goulot |
# | **Revues de code** | vérifie les décisions, aide à former | relire n'est pas écrire ; et une revue obligatoire crée... une file d'attente |
#
# > **À retenir.** Analyser un compromis, c'est chercher ce que l'option séduisante rend plus difficile, puis demander
# > au métier ce qui compte. Il existe souvent une option intermédiaire. L'architecte continue à coder, mais jamais sur
# > le chemin dont l'équipe dépend.
#
# **Suite :** [exercices](02_exercises.ipynb), puis [chapitre 3, la modularité](../03_modularity/README.md).
