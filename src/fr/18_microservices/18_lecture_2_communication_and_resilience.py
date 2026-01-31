# %% [markdown]
# # Chapitre 18 - Cours 2 : communiquer sans tomber ensemble
#
# [English version](../../en/18_microservices/18_lecture_2_communication_and_resilience.ipynb)
#
# Le [cours 1](18_lecture_1_boundaries_and_data.ipynb) a découpé le système. Il faut maintenant que les morceaux
# travaillent ensemble. Chaque appel de fonction devenu appel réseau est plus lent, et peut échouer. Ce cours mesure
# ce prix, puis montre les outils qui empêchent une petite panne de tout emporter.
#
# Plan :
# 1. La couche d'API : un aiguillage, pas un cerveau
# 2. Side-car et maillage de services : partager la technique, pas le métier
# 3. Les interfaces
# 4. Le prix d'un saut
# 5. Expérience : le service secondaire qui arrête les ventes
# 6. Synchrone ou asynchrone, chorégraphie ou orchestration
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 18. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch18_microservices as c18
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, finish, GREEN, BLUE, AMBER, RED, INK2, BG, SECONDARY
from archkit.sim import downtime_minutes
set_style()

# %% [markdown]
# ## 1. La couche d'API : un aiguillage, pas un cerveau
#
# Entre les interfaces et les services se trouve presque toujours une **couche d'API** (*API gateway*). Elle offre une
# adresse unique, vérifie l'identité, compte les requêtes, et envoie chacune au bon service.
#
# La tentation est grande d'y ajouter « juste une petite règle » : si le client est abonné, appeler Tarifs avant
# Commandes. Un an plus tard, tout le monde doit modifier la couche d'API pour livrer quoi que ce soit. Elle est
# devenue un bus d'entreprise (chapitre 17). La règle est donc simple : **aiguillage et sécurité, oui ; métier, non**.
#
# ## 2. Side-car et maillage de services : partager la technique, pas le métier
#
# « On duplique plutôt que de partager » a une limite évidente. Vingt équipes ne vont pas écrire vingt façons
# d'enregistrer des journaux, de chiffrer les échanges ou de réessayer un appel. Le style sépare donc deux sortes de
# réutilisation :
#
# - la réutilisation **métier** (une classe `Concert` commune) : à éviter ;
# - la réutilisation **technique** (journaux, mesures, sécurité) : bienvenue.
#
# Le **side-car** porte cette partie technique. C'est un petit processus déployé à côté de chaque service, comme le
# side-car d'une moto. Il voit passer tous les échanges.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13.4, 4.9), gridspec_kw={"width_ratios": [5.6, 7.6]})
d = Diagram(5.8, 5.2, title=t("c18_side_title"), subtitle=t("c18_side_sub"), ax=axes[0])
d.zone(2.7, 2.6, 5.2, 3.9, t("bb_orders"), kind="primary", ls="-")
logic = d.box(1.4, 2.5, t("c18_side_logic"), w=2.1, h=1.5, kind="primary")
car = d.box(4.0, 2.5, t("c18_side_car"), w=2.0, h=2.3, kind="plum", fontsize=9.5)
d.arrow(logic, car, style="<|-|>")
d.arrow(car, (4.0, 0.15), t("c18_side_net"), style="<|-|>", src="bottom", text_offset=(0.62, -0.3))
d.check()
d = Diagram(8, 5.2, title=t("c18_mesh_title"), subtitle=t("c18_mesh_sub"), ax=axes[1])
plane = d.box(4, 4.5, t("c18_mesh_plane"), w=7.2, h=0.6, kind="plum", fontsize=9.5)
cars = []
for i, name in enumerate(("catalogue", "orders", "payments")):
    x = 1.4 + 2.6 * i
    d.zone(x, 1.8, 2.1, 2.3, kind="primary", ls="-")
    d.box(x, 1.2, t("bb_" + name), w=1.7, h=0.7, kind="primary")
    cars.append(d.box(x, 2.4, t("c18_side_short"), w=1.7, h=0.6, kind="plum", fontsize=9))
    d.arrow((x, 4.2), cars[-1], ls="--")
for a, b in zip(cars, cars[1:]):
    d.arrow(a, b, style="<|-|>")
d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# Reliés à un **plan de contrôle** (Istio est un produit connu), les side-cars forment un **maillage de services**
# (*service mesh*). L'équipe de plateforme change un réglage au centre, par exemple « chiffrer tous les échanges », et
# les vingt services l'appliquent sans modifier une ligne de code métier. Le maillage aide aussi à la **découverte de
# services** : trouver où tournent, en ce moment, les instances de Paiements.
#
# | Partager la technique par... | Avantage | Inconvénient |
# |---|---|---|
# | rien, chacun fait le sien | autonomie totale | vingt qualités différentes, mises à jour sans fin |
# | une bibliothèque commune | simple, rapide à l'exécution | à recompiler partout, liée à un langage |
# | un side-car et un maillage | mise à jour centrale, tout langage | un processus de plus par instance, un saut local, un outil complexe à maîtriser |
#
# Pour cinq services, une bibliothèque suffit. Le maillage se justifie avec le nombre et la diversité des langages.
#
# ## 3. Les interfaces
#
# Si le contexte délimité va de l'écran à la base, l'interface devrait elle aussi être découpée. En pratique, deux
# formes existent.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.9))
names = ["catalogue", "seating", "orders"]
for ax, variant in zip(axes, ("mono", "micro")):
    d = Diagram(7.6, 5.4, title=t(f"c18_front_{variant}"), subtitle=t(f"c18_front_{variant}_sub"), ax=ax)
    api = d.box(3.8, 2.6, t("c18_api_short"), w=7.0, h=0.5, kind="plum", fontsize=9.5)
    if variant == "mono":
        page = d.box(3.8, 4.4, t("c18_front_one"), w=7.0, h=0.9, kind="blue")
        d.arrow(page, api)
    else:
        d.zone(3.8, 4.4, 7.4, 1.7, t("c18_front_shell"), kind="ghost")
    for i, name in enumerate(names):
        x = 1.35 + 2.45 * i
        kind = ("primary", "accent", "teal")[i]
        service = d.box(x, 0.9, t("bb_" + name), w=2.0, h=0.8, kind=kind)
        d.arrow((x, 2.35), service)
        if variant == "micro":
            part = d.box(x, 4.2, t("c18_front_part") + "\n" + t("bb_" + name), w=2.0, h=0.9, kind=kind, fontsize=9.5)
            d.arrow(part, (x, 2.85))
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# Une couleur par équipe à droite. L'**interface monolithique** donne un écran homogène et reste le choix courant ;
# mais chaque nouveauté attend l'équipe d'interface. Les **micro-interfaces** (*micro-frontends*) rendent chaque équipe
# maîtresse de son domaine de bout en bout, au prix d'un assemblage délicat : styles qui divergent, pages plus lourdes,
# versions à accorder. À réserver aux organisations où l'interface est réellement le goulot.
#
# ## 4. Le prix d'un saut
#
# Un appel de fonction prend quelques nanosecondes. Un appel réseau prend des millisecondes : il faut traverser le
# réseau, traduire les données, vérifier les droits d'accès. Chaque service consulte en plus **sa** base. Ces trois
# latences (réseau, sécurité, données) expliquent la note de réactivité du style : 2 sur 5.
#
# Prenons une requête dont le travail utile dure 60 ms en moyenne, et répartissons ce **même** travail entre $n$
# services appelés à la suite. Chaque saut ajoute 6 ms en moyenne, avec de temps en temps un saut bien plus lent. Et
# chaque service est disponible 99,9 % du temps, indépendamment des autres.

# %%
hops = np.arange(1, 13)
runs = [1000 * c18.split_latency(n, 100_000, np.random.default_rng(0)) for n in hops]
fig, axes = plt.subplots(1, 3, figsize=(13, 4))
for q, color, key in ((50, GREEN, "p50"), (99, BLUE, "p99")):
    y = [np.percentile(r, q) for r in runs]
    axes[0].plot(hops, y, color=color, marker="o")
    axes[0].text(7, y[6] + (28 if q == 99 else 14), t(f"c18_hop_{key}"), color=color, ha="center", fontsize=9.5)
axes[0].set_ylim(0, 300)
down = [downtime_minutes(0.999**n, days=30) for n in hops]
bars = axes[1].bar(hops, down, color=AMBER)
fan = np.array([1, 5, 10, 20, 50, 100])
axes[2].plot(fan, 100 * c18.slow_answer_probability(fan), color=RED, marker="o")
axes[2].set_ylim(0, 100)
for i, ax in enumerate(axes, 1):
    ax.set_xlabel(t("c18_hop_x3" if i == 3 else "c18_hop_x"))
    title(ax, t(f"c18_hop_t{i}"), t(f"c18_hop_s{i}"))
for n in (1, 5, 10):
    axes[1].text(n, down[n - 1] + 8, fmt(down[n - 1], 0), ha="center", fontsize=9.5, color=INK2)
    axes[2].annotate(fmt(100 * c18.slow_answer_probability(n * 10), 0), (n * 10, 100 * c18.slow_answer_probability(n * 10)),
                     xytext=(0, 8), textcoords="offset points", ha="center", fontsize=9.5, color=INK2)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.**
#
# - **À gauche**, passer de 1 à 12 services fait doubler le temps médian (de 54 à 119 ms), sans une ligne de travail
#   utile en plus. Le 99e centile, celui des clients malchanceux, gagne une centaine de millisecondes.
# - **Au centre**, une chaîne n'est disponible que si **tous** ses maillons le sont : $A = 0{,}999^n$. Un service seul
#   s'arrête 43 minutes par mois ; dix à la suite, 430 minutes, soit plus de sept heures.
# - **À droite**, on pourrait appeler les services en parallèle pour gagner du temps. Mais la réponse attend alors le
#   plus lent. Si chaque service est lent une fois sur cent, une page qui en interroge cent est lente dans 63 % des
#   cas. Jeffrey Dean et Luiz Barroso ont décrit ce phénomène dans « The Tail at Scale ».
#
# Notre modèle suppose des pannes indépendantes et des sauts sans file d'attente. La réalité est souvent pire (une
# surcharge se propage) et parfois meilleure (les calculs parallèles raccourcissent le chemin).
#
# > **À retenir.** Ce n'est pas le nombre de services qui coûte, c'est le nombre de services **traversés de façon
# > synchrone par une même requête**. Avec deux sauts au plus, le style reste rapide.
#
# ## 5. Expérience : le service secondaire qui arrête les ventes
#
# Le service Commandes répond avec 40 fils d'exécution (*threads*), c'est-à-dire 40 requêtes en même temps. Il reçoit
# deux sortes de demandes :
#
# - 100 **achats** par seconde, qui occupent un fil pendant 60 ms ;
# - 60 **pages** par seconde, qui affichent aussi des recommandations (« vous aimerez... ») demandées à un autre
#   service : 40 ms d'habitude.
#
# Au total, 8 ou 9 fils occupés sur 40. Tout va bien. À la 60e seconde, le service de recommandations ne tombe pas :
# il **ralentit**, et répond en 4 secondes. Personne ne meurt d'une recommandation absente. Regardons les achats, qui
# n'ont **aucun besoin** de ce service. Un client abandonne après une seconde d'attente.

# %%
runs = {p: c18.outage(p, np.random.default_rng(4)) for p in c18.PROTECTIONS}
fig, axes = plt.subplots(1, 4, figsize=(13.4, 3.7), sharey=True)
for ax, (protection, run), color in zip(axes, runs.items(), (RED, AMBER, GREEN, GREEN)):
    x, y = run.success()
    ax.axvspan(*c18.OUTAGE, color=SECONDARY[100], zorder=0)
    ax.plot(x, 100 * y, color=color)
    ax.set_ylim(0, 105)
    ax.set_xlabel(t("c18_out_x"))
    ax.set_title(t(f"c18_out_{protection}"), fontsize=10.5)
    hit = run.purchase & (run.times >= c18.OUTAGE[0]) & (run.times < c18.OUTAGE[1])
    print(t("c18_out_row", name=t(f"c18_out_{protection}"), p=fmt(run.ok[hit].mean(), 0, pct=True)))
axes[0].set_ylabel(t("c18_out_y"))
finish(fig, t("c18_out_title"), t("c18_out_sub"))
plt.show()

# %% [markdown]
# **Lecture.** Sans protection, plus de quatre ventes sur cinq échouent à cause d'un service décoratif. Le mécanisme
# est arithmétique : $60 \times 4 = 240$ pages en cours à chaque instant, pour 40 fils. Les pages occupent tous les fils et
# les achats font la queue derrière elles. C'est une **panne en cascade** ; un service lent est plus dangereux qu'un
# service mort, car il retient ceux qui l'attendent.
#
# Trois protections, de la plus simple à la plus fine :
#
# - **Délai maximal** (*timeout*) : on n'attend pas plus d'une seconde. Il aide, sans suffire ici : $60 \times 1 = 60$
#   fils demandés, il n'y en a que 40. Un délai se **calcule**. À 0,3 seconde, 18 fils suffisent et les achats
#   passent tous (essayez avec `timeout=0.3`).
# - **Cloison** (*bulkhead*) : 10 fils réservés aux pages, 30 aux achats. Comme les cloisons étanches d'un navire, un
#   compartiment se noie, les autres flottent.
# - **Disjoncteur** (*circuit breaker*) : après trop d'échecs, on cesse d'appeler le service malade.

# %%
d = Diagram(12.8, 3.9, title=t("c18_cb_title"), subtitle=t("c18_cb_sub"))
closed = d.box(1.8, 1.3, t("c18_cb_closed"), w=2.8, h=1.2, kind="primary")
opened = d.box(7.0, 1.3, t("c18_cb_open"), w=2.6, h=1.2, kind="danger")
half = d.box(11.3, 1.3, t("c18_cb_half"), w=2.5, h=1.2, kind="accent")
d.arrow(closed, opened, t("c18_cb_fail"), text_offset=(0, 0.1))
d.arrow((8.3, 1.6), (10.05, 1.6), t("c18_cb_wait"))
d.arrow((10.05, 1.0), (8.3, 1.0), t("c18_cb_ko"), text_offset=(0, -0.45))
d.arrow(half, closed, t("c18_cb_ok"), src="top", dst="top", curve=0.22)
d.show()

# %% [markdown]
# Pendant que le disjoncteur est ouvert, Commandes affiche la page **sans** recommandations. C'est une réponse
# dégradée, mais immédiate. Le service malade, lui, cesse de recevoir des coups et peut se rétablir. Toutes les dix
# secondes, un appel d'essai vérifie s'il va mieux. Dans notre simulation, le disjoncteur s'ouvre une seconde environ
# après le début de l'incident, et se referme six secondes après la fin.
#
# | Protection | Ce qu'elle évite | Son coût |
# |---|---|---|
# | Délai maximal | attendre sans fin | trop court, il coupe des réponses valables ; trop long, il ne protège pas |
# | Cloison | qu'une fonction affame les autres | des fils réservés qui dorment souvent |
# | Disjoncteur | insister auprès d'un malade | un état de plus, des seuils à régler, une réponse de secours à concevoir |
# | Nouvel essai | les erreurs passagères | **aggrave** une surcharge s'il n'est pas limité et espacé |
#
# Ces protections n'ont rien à voir avec la vente de billets : leur place naturelle est le side-car. Seule la réponse
# de secours est une décision métier.
#
# ## 6. Synchrone ou asynchrone, chorégraphie ou orchestration
#
# Le livre résume la communication entre microservices par une expression un peu lourde, *protocol-aware heterogeneous
# interoperability*. Décortiquons-la : chaque service sait **quel protocole** utiliser pour parler aux autres, faute
# de bus central (*protocol-aware*) ; chacun peut être écrit dans une **technologie différente** (*heterogeneous*) ; ils
# **coopèrent par le réseau** (*interoperability*).
#
# Reste la question du chef. Un achat demande de bloquer un siège, d'encaisser, puis d'émettre un billet. Qui
# déroule la partition ?

# %%
fig, axes = plt.subplots(1, 3, figsize=(13.6, 3.6))
for ax, variant in zip(axes, ("choreo", "front", "orch")):
    d = Diagram(6.4, 3.8, title=t(f"c18_co_{variant}"), subtitle=t(f"c18_co_{variant}_sub"), ax=ax)
    top = d.box(3.2, 3.2, t("c18_co_purchase") if variant == "orch" else t("bb_orders"), w=2.6, h=0.9,
                kind="accent" if variant == "orch" else "primary", fontsize=9.5)
    steps = ["orders"] * (variant == "orch") + ["seating", "payments", "tickets"]
    gap = 6.4 / len(steps)
    boxes = [d.box(gap * (i + 0.5), 0.8, t("bb_" + name), w=1.45, h=0.8, kind="primary", fontsize=9)
             for i, name in enumerate(steps)]
    if variant == "choreo":
        d.arrow(top, boxes[0], ls="--", color=AMBER, src="left", dst="top", curve=0.25)
        for a, b in zip(boxes, boxes[1:]):
            d.arrow(a, b, ls="--", color=AMBER)
    else:
        for i, box in enumerate(boxes, 1):
            d.arrow(top, box, src="bottom", dst="top")
            d.text((3.2 + box.x) / 2, 1.97, str(i), fontweight="bold", color=INK2, bbox=dict(fc=BG, ec="none", pad=1.5))
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# - **Chorégraphie** : comme des danseurs qui connaissent leur rôle, chaque service réagit à ce que fait le précédent.
#   Personne ne dirige, et personne ne voit l'ensemble.
# - **Contrôleur frontal** : le premier service appelé dirige les autres. Pratique, mais Commandes a maintenant deux
#   métiers, et grossit.
# - **Orchestration** : un petit service dédié déroule les étapes. Contrairement au bus du chapitre 17, il ne connaît
#   qu'**un** parcours.
#
# | | Chorégraphie | Orchestration |
# |---|---|---|
# | Couplage | faible | tous liés au chef d'orchestre |
# | Ajouter une étape à la fin | aucun service existant ne change | modifier le chef d'orchestre |
# | Savoir où en est l'achat n° 5 | à reconstituer dans les journaux | le demander au chef d'orchestre |
# | Gérer une erreur au milieu | difficile : qui prévient qui ? | naturel : une seule logique |
# | Débit | élevé | le chef d'orchestre peut devenir un goulot |
# | Bon exemple chez Backbeat | après l'achat : e-mail, statistiques, reversement | l'achat lui-même : siège, paiement, billet |
#
# Le critère pratique : **y a-t-il des erreurs à gérer entre les étapes ?** Peu d'étapes et peu d'erreurs, laissez
# danser. Beaucoup d'embranchements et d'annulations, nommez un chef d'orchestre. Un parcours complexe est couplé par
# nature ; l'architecte choisit seulement **où** placer ce couplage.
#
# > **À retenir.**
# > - La technique se partage (side-car, maillage), le métier jamais.
# > - Chaque saut synchrone ajoute de l'attente et des pannes. On compte les sauts comme on compte l'argent.
# > - Un service lent peut tuer un service sain : délai maximal, cloison, disjoncteur.
# > - Chorégraphie pour des réactions indépendantes, orchestration pour un parcours avec des erreurs.
#
# **Suite :** [cours 3, sagas, quanta et choix du style](18_lecture_3_sagas_quanta_and_choice.ipynb).
