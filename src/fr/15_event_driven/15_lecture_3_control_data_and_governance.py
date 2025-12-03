# %% [markdown]
# # Chapitre 15 - Cours 3 : contrôle du flux, données et gouvernance
#
# [English version](../../en/15_event_driven/15_lecture_3_control_data_and_governance.ipynb)
#
# Dans une chorégraphie, personne ne dirige. C'est sa force, et c'est gênant dès que l'on pose des questions
# simples : *où en est la commande BB-2048 ? qui reprend le travail après une panne ? que devient ce système si une
# base s'arrête ?* Ce dernier cours répond à ces questions, puis dresse le bilan du style.
#
# Plan :
# 1. Poser une question par messages
# 2. Le médiateur : un chef d'orchestre pour les cas délicats
# 3. Où ranger les données ?
# 4. Le cloud et les risques courants
# 5. Gouverner : trois contrôles qui tournent vraiment
# 6. Quelles équipes ?
# 7. Bilan : la fiche du style, quand l'adopter, vers quoi il évolue
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 15. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import networkx as nx
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from archkit import styles
from archkit import ch15_event_driven as c15
from archkit.diagrams import Diagram, Sequence
from archkit.plotting import set_style, title, suptitle, annotate_bars, GREEN, BLUE, PLUM, RED, INK2, BG, NEUTRAL, PRIMARY
set_style()

# %% [markdown]
# ## 1. Poser une question par messages
#
# Publier et oublier ne suffit pas toujours. Avant d'encaisser, Commandes doit savoir si les sièges sont encore
# libres. Il lui faut une réponse **maintenant**. On peut l'obtenir sans quitter le monde des messages, avec le
# patron **demande-réponse** (*request-reply*) : une file pour les questions, une file pour les réponses.
#
# Une difficulté apparaît aussitôt : cent acheteurs posent des questions en même temps, et les réponses reviennent
# dans le désordre. Chaque réponse porte donc un **numéro de corrélation**, copie du numéro de la question.

# %%
s = Sequence([t("bb_orders"), t("c15_req_queue"), t("bb_seating"), t("c15_rep_queue")], title=t("c15_seq_title"),
             subtitle=t("c15_seq_sub"), width=13, kinds=["primary", "accent", "primary", "accent"], step=0.68)
s.send(0, 1, t("c15_seq_ask"))
s.work(0, t("c15_seq_other"), kind="neutral")
s.send(1, 2, t("c15_seq_read"))
s.work(2, t("c15_seq_work"), kind="primary")
s.send(2, 3, t("c15_seq_answer"))
s.send(3, 0, t("c15_seq_got"))
s.show()

# %% [markdown]
# Que se passe-t-il si l'on oublie la corrélation ? Trois vendeurs demandent chacun un prix ; les réponses arrivent
# dans un ordre quelconque.

# %%
wanted = {"A-1": 32, "B-7": 58, "C-3": 21}
for with_cid, key in ((False, "c15_no_cid"), (True, "c15_cid")):
    received = c15.ask_prices(wanted, with_cid, np.random.default_rng(0))
    print(t("c15_ask_print", mode=t(key), want=list(wanted.values()), got=list(received.values())))

# %% [markdown]
# Sans corrélation, chaque client reçoit le prix d'un autre, sans aucune erreur visible. C'est le pire des bugs.
#
# | | Numéro de corrélation | File temporaire par question |
# |---|---|---|
# | Principe | une file de réponses partagée, filtrée par numéro | une file créée pour la question, détruite ensuite |
# | Simplicité | il faut filtrer | rien à filtrer |
# | Charge du broker | 2 messages | 2 messages, **plus** une création et une suppression |
# | À préférer | par défaut, et toujours à fort volume | quelques questions rares |
#
# > **Attention.** Les messages sont asynchrones, mais Commandes **attend**. Si Placement s'arrête, Commandes s'arrête
# > aussi : les deux forment un seul quantum. La technique est asynchrone, le **couplage** reste synchrone. Il faut
# > au moins un délai maximal et une réponse prévue quand il est dépassé.
#
# ## 2. Le médiateur : un chef d'orchestre pour les cas délicats
#
# Supposons que l'émission d'un billet échoue, parce que le contrôle d'accès de la salle refuse un code-barres. Dans la
# chorégraphie, Reversements et Rapports ont déjà fait leur travail : la salle est créditée pour un billet qui n'existe
# pas. Et personne ne le sait.
#
# La topologie **avec médiateur** confie le déroulement à un composant qui connaît les étapes. Il envoie des
# **messages** (« émets le billet »), pas des événements ; il attend les réponses ; il garde l'état de chaque commande.

# %%
d = Diagram(13.4, 6.2, title=t("c15_med_title"), subtitle=t("c15_med_sub"), scale=0.85)
start = d.queue(1.2, 3.1, "order_paid", w=1.5, slots=3)
boss = d.box(4.6, 3.1, t("c15_mediator"), w=2.2, h=1.2, kind="plum", bold=True)
state = d.db(4.6, 0.8, t("c15_state_db"), w=2.0, h=1.2)
d.arrow(start, boss, ls="--")
d.arrow(boss, state, style="<|-|>")
d.zone(10.1, 5.1, 6.1, 1.5, t("c15_step1"), kind="plum", fontsize=9.5)
d.zone(10.1, 2.15, 6.1, 3.9, t("c15_step2"), kind="plum", fontsize=9.5)
for name, command, y in (("tickets", "issue_ticket", 4.95), ("notifications", "send_email", 3.2),
                         ("settlement", "record_share", 2.05), ("reporting", "update_stats", 0.9)):
    box = d.box(11.9, y, t("bb_" + name), w=2.0, h=0.7, kind="primary")
    queue = d.queue(8.5, y, command, w=1.6, h=0.45, slots=3, fontsize=8.5)
    d.arrow((5.7, 3.1 + 0.11 * (y - 3.1)), queue, ls="--", dst="left")
    d.arrow(queue, box, style="<|-|>", ls="--")
d.show()

# %% [markdown]
# Le médiateur est lui aussi écrit à la main (`c15.Mediator`, une vingtaine de lignes). Comparons les deux
# topologies sur 30 commandes, dont trois sont refusées par le processeur Billets.

# %%
failing = {6, 17, 23}
fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.2), sharey=True)
matrices = {}
for ax, mode, key in zip(axes, ("choreography", "mediator"), ("c15_mat_a", "c15_mat_b")):
    matrices[mode], boss = c15.failure_matrix(mode, failing)
    ax.pcolormesh(np.arange(5), np.arange(31), matrices[mode], cmap=ListedColormap([RED, PRIMARY[200]]), edgecolors=BG, lw=1.5, vmin=0, vmax=1)
    ax.set_xticks(np.arange(4) + 0.5, [t("bb_" + p) for p in c15.AFTER_PURCHASE], fontsize=9)
    ax.set_ylim(30, 0)
    ax.grid(False)
    title(ax, t(key), t("c15_mat_sub"))
axes[0].set_ylabel(t("c15_order_no"))
fig.tight_layout()
plt.show()
paid_without_ticket = [int(((m[:, 0] == 0) & (m[:, 2] == 1)).sum()) for m in matrices.values()]
print(t("c15_mat_print", a=paid_without_ticket[0], b=paid_without_ticket[1]))
stuck = boss.pending()
boss.workers["tickets"] = lambda order: True
for order in stuck:
    boss.handle(order)
print(t("c15_resume", n=len(stuck), left=len(boss.pending())))

# %% [markdown]
# **Lecture.** À gauche, trois commandes ont un « trou » : pas de billet, pas d'e-mail, mais une salle créditée et une
# statistique fausse. Rien ne les distingue des autres, sauf la plainte du client. À droite, le médiateur s'est arrêté
# à l'étape 1. Il sait quelles commandes sont en attente, et il **reprend où il s'était arrêté** après la réparation.
#
# Ce contrôle a un prix. Le médiateur travaille au début, puis à chaque réponse. Mesurons le délai complet selon la
# charge, avec 10 ms de travail par passage (lire l'état, décider, enregistrer).

# %%
rates = np.array([2, 5, 8, 11, 14, 16, 18, 19, 20, 22, 24, 27, 30])
cases = (("choreography", 1, "c15_choreo", GREEN), ("mediator", 1, "c15_med1", PLUM), ("mediator", 2, "c15_med2", BLUE))
fig, ax = plt.subplots(figsize=(9, 4.4))
for mode, n, key, color in cases:
    p95 = [np.percentile(c15.workflow_delay(mode, r, np.random.default_rng(1), mediators=n), 95) for r in rates]
    ax.plot(rates, p95, color=color, marker="o", label=t(key))
ax.set_ylim(0, 2)
ax.legend(loc="upper left")
ax.set_xlabel(t("c15_per_s"))
ax.set_ylabel(t("c15_seconds"))
title(ax, t("c15_del_title"), t("c15_del_sub"))
fig.tight_layout()
plt.show()
print(t("c15_msg_count", a=c15.message_count("choreography"), b=c15.message_count("mediator")))

# %% [markdown]
# **Lecture.** À faible charge, le médiateur ajoute moins d'un dixième de seconde : c'est acceptable. Mais il est sollicité cinq
# fois par commande : $1 / (5 \times 0{,}010) = 20$ commandes par seconde au maximum. Au-delà, le délai s'envole. Un
# second médiateur double cette limite. En pratique, on en prévoit **plusieurs, un par domaine**, ce qui évite aussi
# le point de défaillance unique.
#
# La dernière ligne donne le nombre de messages par commande payée : 5 en chorégraphie, 9 avec le médiateur.
#
# | | Chorégraphie | Médiateur |
# |---|---|---|
# | Qui connaît le déroulement | personne | le médiateur |
# | Erreurs, reprise | difficiles | **naturelles** |
# | État d'une commande | à reconstituer | **consultable** |
# | Débit, réactivité | **meilleurs** | bons, le médiateur est un goulot possible |
# | Couplage | **faible** | plus fort : le médiateur connaît tout le monde |
# | Ajouter une réaction | **s'abonner** | modifier le médiateur |
#
# Le livre conseille de proportionner l'outil au besoin : un médiateur léger, écrit en code, pour les flux simples ; un moteur
# de processus (BPM) quand il faut attendre une décision humaine pendant des jours. Et la plupart des systèmes
# **mélangent** les deux. Chez Backbeat : un médiateur pour émettre le billet et l'envoyer, car un client qui a payé
# doit l'avoir ; une chorégraphie pour les statistiques, qui peuvent attendre.
#
# ## 3. Où ranger les données ?
#
# On peut avoir des processeurs parfaitement découplés... qui écrivent tous dans la même base.

# %%
c15.draw_topologies()

# %% [markdown]
# - **Une base pour tous.** Chacun lit ce qu'il veut, sans rien demander à personne. Mais une panne de la base arrête
#   tout, elle doit absorber toute la charge, et un changement de table concerne six processeurs.
# - **Une base par domaine.** Ventes, Envois et Finances vivent séparément. Si la base des Finances s'arrête, on
#   continue à vendre ; les événements attendent.
# - **Une base par processeur.** L'isolement maximal, et la facture la plus élevée. Commandes et Placement ne partagent
#   plus rien : une question synchrone réapparaît (flèche rouge).
#
# Le livre insiste sur ce point : si les processeurs doivent s'appeler pour lire les données des autres, on perd tout le
# bénéfice. Or le **contenu des événements**, vu au cours 2, change la donne. Avec la clé seule, un processeur qui n'a
# pas la bonne base doit appeler son propriétaire. Avec les données, il n'appelle plus. Comptons, pour les six
# combinaisons, les quanta (groupes liés par une base commune ou un appel synchrone).

# %%
topologies = list(c15.DATA_TOPOLOGIES)
fig, axes = plt.subplots(1, 3, figsize=(13, 4.3))
for j, (kind, key, color) in enumerate((("key", "c15_q_key", BLUE), ("full", "c15_q_data", GREEN))):
    values = [[len(c15.quanta(tp, kind)) for tp in topologies], [len(c15.sync_calls(tp, kind)) for tp in topologies],
              [max(len(c15.stopped_by(tp, kind, db)) for db in set(c15.DATA_TOPOLOGIES[tp].values())) for tp in topologies]]
    for ax, v in zip(axes, values):
        annotate_bars(ax, ax.bar(np.arange(3) + 0.38 * j - 0.19, v, width=0.34, color=color, label=t(key)), "{:.0f}", fontsize=10)
for ax, name in zip(axes, ("quanta", "sync", "worst")):
    ax.set_xticks(range(3), [t(f"c15_t_{tp}") for tp in topologies])
    ax.set_ylim(0, 7.2)
    ax.grid(axis="x", visible=False)
    title(ax, t(f"c15_q_{name}"))
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", ncol=2)
suptitle(fig, t("c15_q_title"), t("c15_q_sub"))
fig.tight_layout(rect=(0, 0.06, 1, 0.9))
plt.show()

# %% [markdown]
# **Lecture.** Comparez les barres bleues : avec des événements « clé seule », découper les bases ne rapporte **rien**
# en indépendance. On reste à un seul quantum, avec trois ou cinq liens synchrones. Avec des événements porteurs de données
# (barres vertes), le même découpage donne trois, puis cinq quanta.
#
# Deux décisions que l'on prend souvent dans deux réunions différentes sont donc **liées** : la topologie des données et
# le contenu des événements. Notez aussi que la base par domaine fait aussi bien que la base par processeur sur la pire
# panne (2 arrêts), avec trois bases au lieu de six. C'est le choix de Backbeat.
#
# > **Hypothèses.** Un processeur est compté comme arrêté si sa base est en panne, ou s'il doit interroger un processeur
# > dont la base est en panne. Un cache local atténuerait l'effet, au prix de données moins fraîches.
#
# ## 4. Le cloud et les risques courants
#
# Le style se marie bien au **cloud** : files et topics existent sous forme de services gérés, et la longueur d'une file
# déclenche facilement l'ajout ou le retrait de consommateurs, jusqu'à zéro la nuit. Les événements facturés à l'unité
# demandent en revanche de surveiller les nuées de moucherons.
#
# Les risques à surveiller :
#
# - un **comportement imprévisible** : on ne sait plus ce qu'un événement va déclencher ;
# - un **couplage caché par les contrats** : on ignore qui casse quand on change un champ ;
# - trop de **questions synchrones** entre processeurs : c'est le signe que le style ne convient pas ;
# - un **état global introuvable** : comment savoir que tout est terminé ?
#
# Le premier se mesure. Quand plusieurs branches réagissent en même temps au même événement, combien d'ordres d'exécution
# sont possibles ? Comptons-les.

# %%
def fan_out(n):
    return nx.DiGraph([(f"a{i}", f"b{i}") for i in range(n)])


branches = np.arange(1, 7)
counts = [c15.orderings(fan_out(n)) for n in branches]
fig, ax = plt.subplots(figsize=(8, 3.9))
ax.bar(branches, counts, width=0.55, color=GREEN)
for n, value in zip(branches, counts):
    ax.text(n, value * 1.25, fmt(value, 0), ha="center", fontsize=9.5, color=INK2)
ax.set_yscale("log")
ax.set_ylim(0.7, 5e7)
ax.set_xlabel(t("c15_ord_x"))
ax.set_ylabel(t("c15_ord_y"))
ax.grid(axis="x", visible=False)
title(ax, t("c15_ord_title"), t("c15_ord_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Trois branches donnent déjà 90 ordres possibles, six en donnent plus de sept millions. On ne les testera jamais tous. Voilà d'où
# vient la faible note en **testabilité**. La parade n'est pas de tout tester, mais de rendre chaque processeur
# **insensible à l'ordre** (version, idempotence) et de le tester seul, contrat en main.
#
# ## 5. Gouverner : trois contrôles qui tournent vraiment
#
# Le chapitre 6 a présenté les **fonctions de conformité** (*fitness functions*) : des contrôles automatiques de
# l'architecture. En voici trois, propres à ce style. Le premier compare les champs *envoyés* aux champs *lus*. Dans un
# système réel, on collecte les lectures dans les journaux ; ici, elles sont données.

# %%
contract = sorted(c15.full_order(), key=lambda f: (-sum(f in r for r in c15.FIELDS_READ.values()), f))
usage = np.array([[f in reads for f in contract] for reads in c15.FIELDS_READ.values()], int)
fig, ax = plt.subplots(figsize=(13, 3.5))
ax.pcolormesh(usage, cmap=ListedColormap([NEUTRAL[100], GREEN]), edgecolors=BG, lw=2)
ax.set_xticks(np.arange(len(contract)) + 0.5, contract, rotation=90, fontsize=7.5)
ax.set_yticks(np.arange(3) + 0.5, [t("bb_" + p) for p in c15.FIELDS_READ])
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c15_use_title"), t("c15_use_sub"))
fig.tight_layout()
plt.show()

# %%
def verdict(ok):
    return t("c15_pass") if ok else t("c15_fail")


unused = c15.unused_fields(c15.full_order(), c15.FIELDS_READ)
print(t("c15_fit_unused", n=len(unused), total=len(contract), budget=5, verdict=verdict(len(unused) <= 5)))
surprises = c15.undeclared_sync(c15.CALL_LOG, allowed={("orders", "seating")})
pairs = ", ".join(f"{t('bb_' + a)} > {t('bb_' + b)} ({n})" for (a, b), n in surprises.items())
print(t("c15_fit_sync", pairs=pairs, verdict=verdict(not surprises)))
loops = c15.poison_loops(c15.PURCHASE_FLOW)
print(t("c15_fit_loop", n=len(loops), verdict=verdict(not loops)))

# %% [markdown]
# Deux alertes sur trois, et chacune ouvre une **discussion**, pas une sanction :
#
# - 32 champs inutiles : on publie une version allégée du contrat, puis on retire l'ancienne après un délai annoncé ;
# - Reversements interroge Commandes en direct : il lui manquait sans doute un champ dans l'événement. Ajoutons-le, et l'appel
#   disparaît.
#
# Ces contrôles supposent que l'on *voit* quelque chose. L'**observabilité** n'est pas une option dans ce style : un
# identifiant commun à toute la chaîne (le champ `cause` du cours 1), la longueur et l'âge des files, le nombre de messages
# non réparables.
#
# ## 6. Quelles équipes ?
#
# Le livre classe ce style parmi les architectures à partitionnement **technique** : un même domaine est éclaté entre des
# processeurs, des canaux, des contrats, parfois plusieurs bases. Conséquences, avec les types d'équipes du chapitre 9 :
#
# | Type d'équipe | Ajustement | Pourquoi |
# |---|---|---|
# | Alignée sur un flux métier | moyen, moins bon quand le système grandit | ajouter une étape peut toucher plusieurs processeurs |
# | Facilitatrice | délicat | expérimenter dans le flux d'une autre équipe en perturbe la compréhension |
# | Sous-système compliqué | **bon** | un traitement complexe s'isole dans son processeur, un contrat suffit |
# | Plateforme | **bon** | broker, schémas et observabilité deviennent un service commun |
#
# Un découpage des canaux et des bases **par domaine** réduit la première difficulté.
#
# ## 7. Bilan
#
# Comparons la fiche du style à celle du style basé sur des services, d'où vient Backbeat.

# %%
styles.scorecard("event_driven", compare="service_based")

# %% [markdown]
# **Pourquoi ces notes ?**
#
# - **Évolutivité 5** : s'abonner suffit pour ajouter une réaction (cours 1).
# - **Réactivité 5 et tolérance aux pannes 5** : la réponse part tôt, la file absorbe la panne. Ce sont les deux effets
#   mesurés au cours 1.
# - **Scalabilité 4, pas 5** : les processeurs se multiplient, la base beaucoup moins (cours 2). Le chapitre 16 s'attaque
#   à cette limite.
# - **Simplicité 2 et testabilité 2** : flux invisibles, ordres innombrables, erreurs sans destinataire.
# - **Déployabilité 3**, un point sous le style basé sur des services : les contrats partagés lient des processeurs que l'on croit indépendants.
# - **Quanta 1+** : tout dépend des bases et des questions synchrones, comme nous venons de le compter.
#
# ### Quand choisir ce style ?
#
# | Plutôt des requêtes | Plutôt des événements |
# |---|---|
# | On demande une donnée précise | On réagit à ce qui se passe |
# | Il faut une certitude immédiate | Une cohérence à terme suffit |
# | Le déroulement est fixe et contrôlé | Des réactions s'ajoutent souvent |
# | La charge est régulière | La charge arrive par vagues |
#
# Bons candidats : commandes, enchères, objets connectés, détection de fraude, suivi de colis. Mauvais candidats : une
# application de gestion où l'on consulte et modifie des fiches, ou une petite équipe sans moyens d'exploitation. Si
# l'essentiel du travail consiste à répondre à des questions, le style n'aide pas.
#
# **Les alternatives.** Garder les services synchrones et ne sortir que l'e-mail (chapitre 1) ; un pipeline si le flux est
# linéaire et sans urgence (chapitre 12) ; des microservices qui échangent des événements si le découpage par domaine prime
# (chapitre 18).
#
# **Les perspectives.** Deux évolutions prolongent ce style :
#
# - le **journal d'événements** (*event streaming*, popularisé par Apache Kafka) : les événements ne sont plus effacés après
#   lecture, mais conservés dans l'ordre. Un nouvel abonné peut relire le passé ;
# - l'**event sourcing** : les événements deviennent la source de vérité, et l'état actuel n'en est qu'un résumé. Le gain
#   en traçabilité est réel, le coût aussi : on ne corrige pas facilement un fait déjà écrit.
#
# Les contrats, eux, se décrivent de mieux en mieux, avec des registres de schémas et des formats comme AsyncAPI ou
# CloudEvents. C'est une réponse directe au risque de couplage caché.
#
# > **À retenir.** La chorégraphie offre vitesse et liberté ; le médiateur offre contrôle et reprise ; un bon système
# > emploie les deux, chacun à sa place. L'indépendance réelle des processeurs dépend ensemble des bases *et* du contenu
# > des événements. Ce style est puissant et exigeant : adoptez-le là où le problème consiste à **réagir**, et gardez des
# > requêtes simples partout ailleurs.
#
# **Suite :** [exercices](15_exercises.ipynb), puis [chapitre 16, l'architecture basée sur l'espace](../16_space_based/README.md).
