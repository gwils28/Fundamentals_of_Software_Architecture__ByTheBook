# %% [markdown]
# # Chapitre 20 - Cours 1 : réutilisation et communication
#
# [English version](../../en/20_architectural_patterns/20_lecture_1_reuse_and_communication.ipynb)
#
# Les chapitres 10 à 18 ont décrit des **styles** : la forme générale d'un système. Le chapitre 19 a montré comment
# choisir. Mais une fois le style choisi, des problèmes plus précis reviennent sans cesse. Comment partager la
# surveillance sans lier les services entre eux ? Qui dirige un flux de plusieurs étapes ? Des réponses connues
# existent, avec leurs compromis : ce sont les **patrons d'architecture**.
#
# Plan :
# 1. Style, patron, solution... et « bonne pratique »
# 2. Séparer le métier de l'exploitation
# 3. L'architecture hexagonale (ports et adaptateurs)
# 4. Le side-car et le maillage de services
# 5. Orchestration ou chorégraphie
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 20. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import sqlite3
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch20_patterns as c20
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, RED, PLUM, LIGHT
set_style()

# %% [markdown]
# ## 1. Style, patron, solution... et « bonne pratique »
#
# Backbeat a un problème : pendant l'ouverture d'un festival, des milliers de curieux consultent les pages, et les ventes
# ralentissent. Un développeur propose : « Installons tel cache ! » C'est peut-être un bon outil. Mais il répond à une question que
# personne n'a encore formulée.

# %%
d = Diagram(13.2, 4.6, title=t("c20_lad_title"), subtitle=t("c20_lad_sub"))
previous = None
for i, kind in enumerate(("danger", "plum", "primary", "accent")):
    x = 1.65 + 3.3 * i
    box = d.box(x, 3.7, t(f"c20_lad_{i}"), w=2.3, h=0.8, kind=kind, bold=True, fontsize=11.5)
    d.text(x, 2.6, t(f"c20_lad_q{i}"), fontsize=9.5)
    d.box(x, 1.1, t(f"c20_lad_e{i}"), w=2.75, h=0.95, kind="ghost", fontsize=9)
    if previous:
        d.arrow(previous, box)
    previous = box
d.show()

# %% [markdown]
# - Un **style** nomme une forme générale : topologie, déploiement, communication, données.
# - Un **patron** est une solution à un problème *dans un contexte*. L'idée vient des patrons de conception du code, élargie
#   à l'échelle du système.
# - Une **solution** (produit, bibliothèque, service) met en œuvre un ou plusieurs patrons, plus ou moins fidèlement.
#
# L'ordre compte. Qui commence par l'outil hérite de ses compromis sans les avoir choisis.
#
# > **Et les « bonnes pratiques » ?** L'expression suggère qu'il existe une réponse à appliquer les yeux fermés. Un patron dit
# > exactement le contraire : « dans *tel* contexte, voici ce que l'on gagne et ce que l'on perd ». C'est la première loi du
# > chapitre 1.
#
# ## 2. Séparer le métier de l'exploitation
#
# Dans une architecture distribuée, on répète souvent : « mieux vaut dupliquer que coupler ». Placement et Reversements ont chacun
# leur propre idée de ce qu'est une « salle », et c'est très bien : chacun évolue librement.
#
# Mais appliquons ce principe à la surveillance. Chaque équipe écrit la sienne, avec ses formats et ses oublis. À trois heures du
# matin, personne ne peut suivre une commande d'un service à l'autre. Certaines choses **gagnent** à être communes : journaux,
# authentification, nouveaux essais, disjoncteurs.

# %%
d = Diagram(12.6, 5.4, title=t("c20_orth_title"), subtitle=t("c20_orth_sub"))
for i, name in enumerate(("orders", "seating", "tickets", "settlement")):
    x = 4.7 + 2.2 * i
    d.box(x, 2.6, "", w=1.7, h=4.8, kind="primary")
    d.text(x, 4.6, t("bb_" + name), fontsize=10.5, color="#1B390E", fontweight="bold")
for i in range(3):
    y = 3.4 - 1.15 * i
    d.box(6.3, y, "", w=12.3, h=0.7, kind="accent", overlap=True)
    d.text(1.75, y, t(f"c20_op_{i}"), fontsize=9.5, color="#5C330A", fontweight="bold")
d.show()

# %% [markdown]
# Les deux préoccupations sont **orthogonales** : elles ont des buts indépendants, mais doivent se croiser pour former un système
# complet. Le livre parle de **couplage orthogonal**. Tout l'art consiste à choisir *où* elles se croisent, pour qu'elles s'emmêlent
# le moins possible. Les deux patrons suivants placent ce croisement à deux endroits différents.
#
# ## 3. L'architecture hexagonale (ports et adaptateurs)
#
# Proposée par Alistair Cockburn, elle place les règles métier au centre. Le métier déclare ce dont il a besoin sous forme de
# **ports** : « il me faut quelqu'un qui retrouve une commande ». Des **adaptateurs** les réalisent : une table SQL en production, un
# simple dictionnaire dans les tests. L'hexagone n'a pas de sens particulier : il laisse de la place pour dessiner. L'autre nom du
# patron, *ports et adaptateurs*, dit mieux ce qu'il est.

# %%
c20.draw_hexagon()

# %% [markdown]
# Prenons les remboursements : tout est rendu deux semaines avant le concert, la moitié jusqu'à deux jours avant, rien ensuite. La
# classe `RefundDesk` ne contient que cette règle. Branchons-la sur deux adaptateurs différents.

# %%
for name, store in (("MemoryOrders", c20.MemoryOrders()), ("SqlOrders", c20.SqlOrders())):
    store.add("BB-2048", price=64.0)
    payments = c20.RecordingPayments()
    desk = c20.RefundDesk(store, payments)
    print(t("c20_hex_run", name=name, amount=fmt(desk.refund("BB-2048", days_before=5), 2)), payments.sent)

# %% [markdown]
# Même règle, même résultat, et pas une ligne du métier n'a changé. On peut la tester en quelques microsecondes, sans base ni banque.
# C'est le grand apport du patron.
#
# **Sa limite, soulignée par le livre.** L'hexagone traite la base comme un adaptateur parmi d'autres, que l'on débranche à volonté.
# Est-ce vrai ? Le métier évolue : on vend désormais une assurance annulation.

# %%
new_order = {"price": 64.0, "insured": True}
memory, table = c20.MemoryOrders(), c20.SqlOrders()
memory.add("BB-3000", **new_order)
try:
    table.add("BB-3000", **new_order)
except sqlite3.OperationalError as error:
    print(t("c20_hex_old", error=error))

# %% [markdown]
# Le dictionnaire accepte tout ; la table refuse. **Le schéma des données fait partie du métier** : il change avec lui, et il faut
# migrer les données existantes. Eric Evans, dans *Domain-Driven Design*, a remis cette idée au centre, et les microservices en ont fait
# une règle : chaque service possède sa base (chapitre 18).
#
# Quand quelqu'un dit « hexagonal », demandez donc ce qu'il entend par là : « le métier ne dépend pas des techniques » (excellent
# conseil), ou « la base est un détail » (dangereux).
#
# | | Ports et adaptateurs |
# |---|---|
# | On gagne | un métier testable seul, des techniques remplaçables |
# | On paie | des interfaces et des conversions en plus |
# | À choisir si | les règles métier sont riches et durables |
# | À éviter si | le service ne fait que lire et écrire des fiches |
#
# ## 4. Le side-car et le maillage de services
#
# L'hexagone sépare les préoccupations **dans le code** de chaque service. Le **side-car** les sépare **au déploiement** : à côté de
# chaque service tourne un petit programme, toujours le même, par lequel passent tous les appels. Il porte les nouveaux essais, le
# chiffrement, les mesures. Quand tous les side-cars sont reliés à un **plan de contrôle** commun, on obtient un **maillage de services**
# (*service mesh*).

# %%
d = Diagram(12.6, 5.0, title=t("c20_mesh_title"), subtitle=t("c20_mesh_sub"))
control = d.box(6.3, 0.5, t("c20_control"), w=11.4, h=0.7, kind="plum", bold=True)
cars = []
for i, name in enumerate(("orders", "payments", "tickets")):
    x = 2.0 + 4.2 * i
    d.zone(x, 3.35, 3.2, 3.0)
    service = d.box(x, 4.2, t("bb_" + name), w=2.2, kind="primary")
    car = d.box(x, 2.65, t("c20_sidecar"), w=2.2, h=0.65, kind="accent")
    d.arrow(service, car, style="<|-|>")
    d.arrow((x, control.top[1]), car, style="<|-|>", ls="--", color=PLUM)
    cars.append(car)
d.arrow(cars[0], cars[1])
d.arrow(cars[1], cars[2])
d.show()

# %% [markdown]
# Les services métier ne se parlent plus directement : seuls les side-cars se parlent. L'équipe plateforme change une règle dans le plan
# de contrôle, et elle s'applique partout.
#
# Voyons l'intérêt sur un cas. La banque échoue de temps en temps (5 % des appels), et tombe complètement en panne pendant 100
# secondes. Notre `Sidecar`, écrit à la main, ajoute deux nouveaux essais et un **disjoncteur** : après cinq échecs de suite, il
# cesse d'appeler pendant dix secondes.

# %%
bins = np.arange(0, 301, 5)
fig, ax = plt.subplots(figsize=(9.5, 4.3))
for mode, key, color in (("retry", "c20_retry", RED), ("bare", "c20_bare", BLUE), ("sidecar", "c20_breaker", GREEN)):
    attempts, ok = c20.bank_outage(mode, np.random.default_rng(1))
    ax.stairs(np.histogram(attempts, bins)[0] / 5, bins, color=color, lw=2, label=t(key), baseline=None)
    print(t("c20_storm_print", name=t(key), ok=fmt(ok, 1, pct=True), n=((attempts >= 100) & (attempts < 200)).sum()))
ax.axvspan(100, 200, color=LIGHT, zorder=0)
ax.set_ylim(-2, 92)
ax.set_xlabel(t("c20_seconds"))
ax.set_ylabel(t("c20_calls_s"))
ax.legend(loc="upper left")
title(ax, t("c20_storm_title"), t("c20_storm_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Hors panne, les nouveaux essais font passer le succès d'environ 95 % à presque 100 %. Mais pendant la panne, ils triplent les
# appels : on acharne un service déjà à terre, et on l'empêche de se relever. Le disjoncteur garde l'avantage et supprime l'inconvénient :
# une quinzaine d'appels de sondage au lieu de six mille.
#
# Cette règle est subtile, et l'on voit ce qui arriverait si chaque équipe l'écrivait à sa façon. D'où l'intérêt de l'avoir **une seule fois**.
# Reste une question : pourquoi pas une simple bibliothèque commune ? Simulons la mise à jour de 24 services tenus par 8 équipes.

# %%
days = np.arange(0, 360)
fig, ax = plt.subplots(figsize=(9.5, 4))
for mode, key, color in (("mesh", "c20_mesh", GREEN), ("library", "c20_library", BLUE)):
    ax.plot(days, c20.up_to_date_share(mode, days, np.random.default_rng(2)), color=color, label=t(key))
ax.set_ylim(-0.03, 1.32)
ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
ax.set_xlabel(t("c20_days"))
ax.set_ylabel(t("c20_share"))
ax.legend(loc="upper left", ncol=2)
title(ax, t("c20_drift_title"), t("c20_drift_sub"))
fig.tight_layout()
plt.show()
gigabytes, extra = c20.sidecar_cost()
print(t("c20_cost_print", gb=fmt(gigabytes, 1), ms=fmt(extra, 0)))

# %% [markdown]
# **Lecture.** Avec une bibliothèque, chaque équipe met à jour quand elle a le temps (30 jours en moyenne, hypothèse). En moyenne, à
# peine plus de la moitié des services sont à jour. Avec les side-cars, la plateforme les remplace en cinq jours, sans demander aux
# équipes de redéployer leur code.
#
# Le prix est réel, et la dernière ligne le chiffre avec nos hypothèses (4 exemplaires de chaque service, 60 Mo par side-car, 1 ms par traversée) : plusieurs gigaoctets de mémoire
# pour ne rien vendre de plus, et 8 ms ajoutées à une requête qui traverse quatre appels.
#
# | Side-car et maillage | |
# |---|---|
# | On gagne | un couplage commun mais isolé, des règles cohérentes, une propriété claire (équipe, plateforme, ou les deux) |
# | On paie | un side-car par plateforme technique, de la mémoire, de la latence, un composant qui peut grossir sans fin |
# | Risque | si chaque équipe adapte son side-car, la dérive revient par la fenêtre |
# | Trop pour | un monolithe, ou une poignée de services : une bibliothèque suffit |
#
# **Hexagone ou maillage ?** Le *problème* est le même : séparer le métier de l'exploitation. L'hexagone convient partout, y compris dans
# un monolithe. Le maillage convient aux architectures distribuées. On peut très bien utiliser les deux : l'un pour les règles métier, l'autre pour le
# réseau.
#
# **Perspectives.** Le coût du side-car pousse à des variantes où un seul mandataire sert toute une machine, ou bien où une partie du travail
# descend dans le noyau du système. Le patron reste le même, la mise en œuvre change : voilà pourquoi il faut distinguer les deux.
#
# ## 5. Orchestration ou chorégraphie
#
# Le chapitre 15 a comparé médiateur et chorégraphie dans le monde des événements. Le chapitre 18 retrouve la même question entre
# microservices. C'est **le même patron**, sous deux noms. Voici le même flux dans les deux versions : les quatre services et le travail
# accompli sont identiques.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.4))
names = ("seating", "payments", "tickets", "notifications")
d = Diagram(8, 4.6, title=t("c20_orch"), ax=axes[0])
boss = d.box(4, 3.7, t("c20_orchestrator"), w=2.4, kind="plum", bold=True)
for i, name in enumerate(names):
    box = d.box(1.05 + 1.97 * i, 1.2, t("bb_" + name), w=1.75, kind="primary")
    d.arrow((3.1 + 0.6 * i, 3.3), box, style="<|-|>", dst="top")
d.check()
d = Diagram(8, 4.6, title=t("c20_chor"), ax=axes[1])
previous = None
for i, name in enumerate(names):
    box = d.box(1.05 + 1.97 * i, 3.9 - 0.95 * i, t("bb_" + name), w=1.75, h=0.7, kind="primary")
    if previous:
        d.arrow(previous, box, ls="--", src="bottom", dst="left")
    previous = box
d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# À droite, il manque un composant : l'orchestrateur. Où est passée la connaissance du flux ? Elle n'a pas disparu. Elle est
# **répartie** : chaque service sait à quel événement il réagit.
#
# Tant que tout va bien, c'est léger. Mais si l'émission du billet échoue, il faut rembourser et libérer le siège. En chorégraphie, chaque
# service doit alors écouter les échecs de **tous** ceux qui le suivent. Comptons les liens à connaître, avec et sans annulation.

# %%
steps = np.arange(2, 10)
fig, ax = plt.subplots(figsize=(9, 4.6))
for links, name, color in ((c20.choreography_links, "c20_l_chor", GREEN), (c20.orchestration_links, "c20_l_orch", PLUM)):
    ax.plot(steps, [len(links(n, False)) for n in steps], color=color, ls="--", marker="o", label=t(name))
    ax.plot(steps, [len(links(n, True)) for n in steps], color=color, marker="o", label=t("c20_undo", name=t(name)))
ax.set_ylim(0, 46)
ax.set_xlabel(t("c20_steps"))
ax.set_ylabel(t("c20_links"))
ax.legend(loc="upper left", handlelength=3.6)
title(ax, t("c20_links_title"), t("c20_links_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Sans annulation (pointillés), la chorégraphie est toujours plus légère. Avec annulation (traits pleins), les liens
# croissent comme le *carré* du nombre d'étapes. À cinq étapes, égalité (14 liens) ; à six, l'orchestration l'emporte (17 contre 20), et
# l'écart se creuse.
#
# Ce calcul suppose que chaque étape doit défaire son travail. Si seules une ou deux le doivent, la chorégraphie garde l'avantage plus
# longtemps. **Le critère n'est donc pas le nombre d'étapes, mais la complexité des cas d'erreur.**
#
# | | Orchestration | Chorégraphie |
# |---|---|---|
# | Vue du flux | **centralisée** | répartie, à reconstituer |
# | Erreurs et reprise | **un responsable** | chaque service en sait plus long |
# | État du flux | **consultable** | nulle part |
# | Réactivité, scalabilité | point de passage obligé | **plus de parallélisme** |
# | Tolérance aux pannes | orchestrateur à rendre redondant | **pas de point unique** |
# | Couplage | l'orchestrateur connaît tous les services | **faible** |
#
# Aucune colonne ne gagne partout, et le choix se fait **flux par flux**. Pour une vente chez Backbeat : orchestration pour siège, paiement et billet ;
# chorégraphie pour tout ce qui suit.
#
# > **À retenir.** Un patron est une réponse *située* : un problème, un contexte, un compromis. Séparer métier et exploitation se fait dans le
# > code (hexagone) ou au déploiement (side-car). Diriger un flux se fait au centre (orchestration) ou par réactions (chorégraphie). Reconnaissez
# > d'abord le patron, choisissez l'outil ensuite.
#
# **Suite :** [cours 2, CQRS et brokers](20_lecture_2_cqrs_and_broker_domain.ipynb).
