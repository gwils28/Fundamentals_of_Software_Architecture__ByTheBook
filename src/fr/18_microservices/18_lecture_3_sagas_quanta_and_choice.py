# %% [markdown]
# # Chapitre 18 - Cours 3 : sagas, quanta et choix du style
#
# [English version](../../en/18_microservices/18_lecture_3_sagas_quanta_and_choice.ipynb)
#
# Un achat touche trois services et trois bases. Le [cours 2](18_lecture_2_communication_and_resilience.ipynb) a montré
# comment ils se parlent. Que se passe-t-il quand le deuxième dit non, après que le premier a dit oui ? Ce cours répond
# avec du code, puis pose la question qui fâche : *nos microservices sont-ils vraiment indépendants ?* Il se termine par
# le choix : pour qui ce style est-il fait ?
#
# Plan :
# 1. Une transaction ne traverse pas les services
# 2. La saga : défaire au lieu d'annuler
# 3. Expérience : ce qui reste quand tout casse
# 4. Un seul quantum : le monolithe distribué
# 5. Gouvernance : lire le couplage réel
# 6. Équipes, cloud et données
# 7. Fiche du style, choix et perspectives
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 18. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch18_microservices as c18
from archkit import styles
from archkit.backbeat import MODULES
from archkit.diagrams import Diagram, Sequence
from archkit.plotting import set_style, title, GREEN, AMBER, RED, INK, BG, SEQ
set_style()

# %% [markdown]
# ## 1. Une transaction ne traverse pas les services
#
# Avec une seule base, un achat est **atomique** : bloquer le siège, débiter la carte et créer le billet réussissent
# ensemble ou échouent ensemble. La base s'en charge, on n'y pense même pas.
#
# Avec une base par service, ce filet disparaît. Des protocoles existent pour valider en deux temps sur plusieurs
# bases, mais ils bloquent des données pendant que tout le monde attend tout le monde : exactement le couplage que l'on
# voulait éviter. Le livre donne donc un conseil abrupt : si vous avez besoin d'une transaction entre deux services,
# **ne la faites pas, revoyez la frontière**. Un service trop fin est presque toujours la vraie cause.
#
# Il reste des exceptions légitimes. Placement doit tenir 6 000 requêtes par seconde dans une grille en mémoire
# (chapitre 16) ; Paiements vit dans une zone de sécurité isolée. On ne peut pas les réunir. Il faut alors une **saga**.
#
# ## 2. La saga : défaire au lieu d'annuler
#
# Une **saga** est une suite de transactions locales. Chaque étape est validée tout de suite dans sa propre base. À
# chacune correspond une **compensation**, qui la défait. Si une étape échoue, on exécute les compensations des étapes
# précédentes, **en ordre inverse**.
#
# > **Intuition.** Vous organisez un voyage : hôtel réservé, train payé, puis le concert est complet. Impossible de
# > remonter le temps. Vous vous faites rembourser le train, puis vous annulez l'hôtel. L'hôtelier a vu passer une
# > réservation, puis une annulation : ce n'est pas comme si rien n'avait eu lieu.

# %%
actors = [t("c18_sg_saga"), t("bb_seating"), t("bb_payments"), t("bb_tickets")]
s = Sequence(actors, title=t("c18_sg_title"), subtitle=t("c18_sg_sub"), width=12,
             kinds=["accent", "primary", "primary", "primary"])
s.call(0, 1, t("c18_sg_hold")).reply(1, 0, t("c18_sg_ok"))
s.call(0, 2, t("c18_sg_pay")).reply(2, 0, t("c18_sg_ok"))
s.call(0, 3, t("c18_sg_issue")).fail(3, t("c18_sg_fail"))
s.gap(t("c18_sg_gap"))
s.call(0, 2, t("c18_sg_refund"), color=RED).reply(2, 0, t("c18_sg_ok"))
s.call(0, 1, t("c18_sg_release"), color=RED).reply(1, 0, t("c18_sg_ok"))
s.show()

# %% [markdown]
# Le mécanisme tient en quelques lignes. Voici le cœur de la classe `Saga` du module :
#
# ```python
# def run(self):
#     done = []
#     for step in self.steps:
#         try:
#             step.action()
#         except StepFailed:
#             return self._compensate(done)     # undo the previous steps, last one first
#         done.append(step)
#     return "completed"
# ```
#
# Faisons-la tourner trois fois : sans panne, avec un paiement refusé, avec un billet impossible à émettre.

# %%
for failing in (None, "payment", "ticket"):
    status, journal, state = c18.demo_saga(failing)
    print(t(f"c18_st_{status}"))
    for step, what in journal:
        print(t("c18_j_row", step=t(f"c18_step_{step}"), what=t(f"c18_j_{what}")))

# %% [markdown]
# Une saga n'est **pas** une transaction. Elle retrouve l'atomicité (tout ou rien, à la fin), mais elle perd
# l'**isolation** : entre-temps, les autres voient les états intermédiaires. Pendant deux secondes, C12 paraît pris, et
# un autre spectateur a pu renoncer. On rend ces états visibles et honnêtes : un siège est « en attente », pas « vendu ».
#
# Et certaines actions ne se défont pas : un e-mail envoyé, un billet imprimé. On les place **à la fin**, quand plus
# rien ne peut échouer.
#
# ## 3. Expérience : ce qui reste quand tout casse
#
# En production, les compensations échouent aussi, et le processus qui coordonne peut s'arrêter au milieu. Simulons
# 20 000 achats avec des taux de panne inventés, volontairement élevés : siège 5 %, paiement 4 %, billet 1 % ; une
# compensation échoue dans 3 % des cas ; le coordinateur s'arrête avant une étape 2 fois sur 1 000.

# %%
variants = ["none", "saga", "durable"]
results = {v: c18.purchase_outcomes(v, 20_000, np.random.default_rng(1)) for v in variants}
fig, ax = plt.subplots(figsize=(9.5, 3.3))
broken = [results[v]["broken"] for v in variants]
ax.barh(range(3), broken, color=[RED, AMBER, GREEN], height=0.55)
for i, n in enumerate(broken):
    ax.text(n + 12, i, fmt(n, 0), va="center", fontsize=11, color=INK)
ax.set_yticks(range(3), [t(f"c18_res_{v}") for v in variants], fontsize=10)
ax.invert_yaxis()
ax.set_xlim(0, 1200)
ax.grid(False)
ax.set_xticks([])
ax.spines["bottom"].set_visible(False)
title(ax, t("c18_res_title"), t("c18_res_sub"))
fig.tight_layout()
plt.show()
for v in variants:
    counts = {k: fmt(n, 0) for k, n in results[v].items()}
    print(t("c18_res_row", name=t(f"c18_res_{v}").replace("\n", " "), **counts))

# %% [markdown]
# **Lecture.** « Incohérent » veut dire : un siège bloqué que personne n'a acheté, ou de l'argent pris sans billet.
#
# - Sans compensation, environ un achat sur vingt laisse des dégâts.
# - Avec une compensation tentée une seule fois, il en reste 117 : six pour mille. C'est peu et c'est trop, car chacun
#   est un client débité sans billet, ou un siège perdu pour la vente.
# - Avec des essais répétés et un **journal durable** (le coordinateur écrit chaque étape avant de la faire, et reprend
#   le travail après un redémarrage), plus aucun.
#
# Ce zéro est en partie une hypothèse : la simulation considère que toute reprise après un arrêt réussit.
# Le dernier cas suppose donc que le journal survive et que chaque action soit **idempotente**, puisqu'une reprise peut la
# répéter. On identifie donc chaque demande (« débit n° 812-C12 ») pour qu'un doublon soit ignoré.
#
# Regardez aussi ce qui **n'a pas** changé : le nombre d'achats vendus. Une saga ne rend pas le système plus fiable,
# elle rend ses échecs **propres**.
#
# | | Transaction locale | Saga orchestrée | Saga chorégraphiée |
# |---|---|---|---|
# | Tout ou rien | garanti par la base | à terme, par compensation | à terme, par compensation |
# | Isolation | oui | non | non |
# | Code à écrire | aucun | une compensation par étape, un journal | une compensation par étape, des événements d'échec |
# | Comprendre un incident | facile | lire le journal | reconstituer le puzzle |
# | À choisir si | les données sont dans un même service | quelques étapes, des erreurs fréquentes | peu d'étapes, forte charge |
#
# Richards, Ford et leurs coauteurs décrivent huit variantes de sagas dans « Software Architecture: The Hard Parts ».
# Un conseil suffit ici : quelques sagas dans un système, c'est normal. Si **la plupart** des parcours en ont besoin,
# les microservices ne sont pas le bon style.
#
# ## 4. Un seul quantum : le monolithe distribué
#
# Le **quantum** (chapitre 7) est le plus petit ensemble que l'on peut déployer seul et qui rend un service complet.
# Deux services sont dans le même quantum si l'un ne peut pas fonctionner sans l'autre : ils s'appellent de façon
# synchrone, ou partagent une base ou une interface. Le nombre de quanta mesure l'indépendance **réelle**.

# %%
fig, axes = plt.subplots(2, 2, figsize=(13, 9.4))
for ax, name in zip(axes.flat, ("events", "chain", "one_ui", "one_db")):
    c18.draw_topology(name, ax)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Six services dans les quatre cas, et pourtant 6, 4, 1 et 1 quanta.
#
# - **Interface qui appelle tout** : si l'écran attend chaque service de façon synchrone, il partage leur sort. Les
#   services peuvent être livrés séparément, mais une même exigence de disponibilité pèse sur tous. C'est la situation
#   de départ de beaucoup de systèmes, et elle est acceptable si on en est conscient.
# - **Base partagée** : le pire cas. On ne peut ni livrer, ni changer, ni dimensionner séparément.
#
# Un système de vingt services et un seul quantum est un **monolithe distribué** : la lenteur et les pannes du réseau,
# sans l'autonomie. Mieux vaut un vrai monolithe modulaire (chapitre 11).
#
# ## 5. Gouvernance : lire le couplage réel
#
# Le schéma accroché au mur dit ce que l'on voulait. Les journaux disent ce qui est. Chaque service (ou son side-car)
# enregistre qui il appelle ; une **fonction d'aptitude** lit ces journaux chaque nuit et cherche trois maladies : les
# cycles, les chaînes synchrones de plus de deux sauts, les services qui en appellent trop.

# %%
c18.draw_call_graph()
for kind, names in c18.coupling_report(c18.CALL_LOG):
    places = [" + ".join(t("bb_" + n) for n in name.split("/")) for name in names]
    print(t(f"c18_p_{kind}", names=" -> ".join(places)))

# %% [markdown]
# La fonction a trouvé deux problèmes :
#
# - un **cycle** entre Tarifs et Catalogue : 900 appels par jour dans le mauvais sens, sans doute un raccourci ajouté
#   un soir. Ces deux services ne peuvent plus vivre l'un sans l'autre ;
# - une **chaîne** de trois sauts qui part des Rapports. Un rapport peut attendre : il n'a aucune raison d'appeler
#   Commandes de façon synchrone au milieu d'une ouverture.
#
# Le couplage statique se surveille aussi : liste des bibliothèques communes (*software bill of materials*), contrats
# partagés. Un dernier indice ne demande aucun outil particulier, seulement le calendrier des livraisons.

# %%
log = c18.release_log(250, np.random.default_rng(3))
together = 100 * c18.released_together(log)
order = [MODULES.index(m) for group in c18.RELEASE_GROUPS for m in group]
names = [t("bb_" + MODULES[i]) for i in order]
m = together[np.ix_(order, order)]
fig, ax = plt.subplots(figsize=(8.6, 5.6))
ax.imshow(m, cmap=SEQ, vmin=0, vmax=110, aspect="auto")
for i in range(9):
    for j in range(9):
        if i != j:
            ax.text(j, i, fmt(m[i, j], 0), ha="center", va="center", fontsize=9.5, color=BG if m[i, j] > 55 else INK)
for start, size in ((0, 3), (7, 2)):
    ax.add_patch(plt.Rectangle((start - 0.5, start - 0.5), size, size, fc="none", ec=RED, lw=2.5, clip_on=False))
ax.set_xticks(range(9), names, rotation=30, ha="right")
ax.set_yticks(range(9), names)
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c18_rel_title"), t("c18_rel_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Les chiffres de 14 à 38 % sont des coïncidences : avec des livraisons fréquentes, deux services sortent
# parfois le même jour. Les cadres rouges ne sont pas des coïncidences. Commandes, Paiements et Billets sont livrés
# ensemble dans 68 à 80 % des cas ; Reversements et Rapports, dans 7 cas sur 10. Ce sont **deux services déguisés en cinq**. La
# bonne réaction n'est pas de sermonner les équipes, c'est de fusionner ou de déplacer la frontière.
#
# *(Ces livraisons sont simulées, et les groupes y ont été cachés exprès. Dans la réalité, on les découvre.)*
#
# ## 6. Équipes, cloud et données
#
# La loi de Conway dit qu'un système ressemble à l'organisation qui le construit. Les microservices sont partitionnés
# **par domaine** ; il leur faut des équipes par domaine. Prenons une demande réelle : ajouter les places accessibles
# en fauteuil roulant.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.0))
rows, cols = ["ui", "code", "db"], ["catalogue", "seating", "orders"]
for ax, variant in zip(axes, ("tech", "dom")):
    d = Diagram(7.6, 5.2, title=t(f"c18_tm_{variant}"), subtitle=t(f"c18_tm_{variant}_sub"), ax=ax)
    kinds = ("blue", "primary", "plum") if variant == "tech" else ("primary", "accent", "teal")
    for i in range(3):
        if variant == "tech":
            name = t(f"c18_tm_{('ui', 'back', 'db')[i]}")
            d.zone(3.8, 4.35 - 1.65 * i, 7.4, 1.5, name, kind=kinds[i], ls="-")
        else:
            d.zone(1.35 + 2.45 * i, 2.7, 2.3, 4.8, t("c18_tm_team", name=t("bb_" + cols[i])), kind=kinds[i], ls="-",
                   fontsize=8.5)
    for i, row in enumerate(rows):
        for j, col in enumerate(cols):
            hit = col == "seating"
            text = t(f"c18_l_{row}") if variant == "dom" else t(f"c18_l_{row}") + "\n" + t("bb_" + col)
            y = 4.12 - 1.65 * i if variant == "tech" else 3.95 - 1.5 * i
            d.box(1.35 + 2.45 * j, y, text, w=1.9, h=0.8, kind="danger" if hit else "ghost", fontsize=9.5, bold=hit)
    d.check()
fig.tight_layout()
plt.show()

# %% [markdown]
# En rouge, ce que la demande modifie. À gauche, trois équipes doivent se coordonner pour une seule idée. À droite, une
# équipe décide, code et livre. Reprenons les quatre types d'équipes du chapitre 9 :
#
# - **alignée sur un flux** : le cas idéal, une équipe possède quelques services d'un même domaine ;
# - **plateforme** : indispensable, elle fournit le déploiement, les side-cars, la surveillance ;
# - **facilitatrice** : elle aide les autres à adopter les tests de contrat ou les événements ;
# - **sous-système complexe** : par exemple, l'algorithme de placement.
#
# **Cloud.** Conteneurs à la demande, bases gérées, facturation à l'usage : le style et le cloud ont grandi ensemble.
# Et le **serverless** ? Une fonction lancée à chaque requête est aussi un petit morceau autonome. Pour Richards et
# Ford, c'est une **façon de déployer** des microservices, pas un style à part. Elle convient aux travaux rares et
# irréguliers (générer un billet en PDF), moins à un trafic constant ou à une réponse immédiate, à cause du temps de
# réveil.
#
# **Données.** C'est le seul style qui **oblige** à découper la base. Ni base unique, ni base par grand domaine
# partagée par dizaines de services. Conséquence souvent oubliée : les rapports qui croisent tout n'ont plus de base à
# interroger. Il faut leur construire une copie dédiée, alimentée par les événements.
#
# ## 7. Fiche du style, choix et perspectives

# %%
styles.scorecard("microservices", compare="service_based")

# %% [markdown]
# **Lire la fiche.** Le cercle bleu montre où en est Backbeat (services de domaine et base partagée).
#
# - **Maintenabilité, testabilité, déployabilité, évolutivité : 5.** Une seule cause : chaque morceau est petit et
#   isolé. On teste peu de code à la fois, on livre un service sans prévenir les autres.
# - **Tolérance aux pannes : 5.** Un service tombe, les autres vivent, *à condition* de ne pas l'attendre (cours 2).
# - **Scalabilité 5, élasticité 4.** On ajoute des instances là où il en faut, et là seulement.
# - **Réactivité : 2.** Réseau, sécurité, données éparpillées.
# - **Simplicité : 1, coût : 5.** Le système est la somme des services **et** de tout ce qui les relie.
# - **Quanta : 1 ou plus**, et en pratique le plus grand nombre possible de tous les styles, si l'on évite la
#   section 4.
#
# Ces notes valent pour des microservices **bien faits**. Un monolithe distribué garde le 1 en simplicité et perd les 5.

# %%
styles.heatmap(["modular_monolith", "service_based", "event_driven", "microservices"], highlight="microservices",
               main=t("c18_heat_title"))

# %% [markdown]
# | Bon signe | Mauvais signe |
# |---|---|
# | domaines nets, qui partagent peu de données | parcours pleins de transactions entre domaines |
# | plusieurs dizaines de développeurs qui se gênent | une ou deux équipes |
# | besoins très différents selon les parties (pic, sécurité) | tout le système a les mêmes besoins |
# | déploiement et surveillance déjà automatisés | livraisons manuelles, une fois par mois |
# | livrer plusieurs fois par jour compte pour l'entreprise | la réactivité compte plus que l'évolution |
#
# Un exemple qui convient parfaitement, inspiré du livre : la surveillance d'un patient à l'hôpital. Pouls, tension et
# oxygène sont des mesures indépendantes, avec leurs propres données ; si l'une tombe, les autres **doivent** continuer.
# À l'inverse, un achat chez Backbeat est un enchaînement serré : siège, prix, paiement, billet.
#
# **Alternatives.** Le **monolithe modulaire** donne les frontières sans le réseau. Le style **basé sur des services**
# offre l'essentiel de l'autonomie avec quatre à douze gros services et des transactions locales. Les **événements**
# découplent ce qui suit l'achat. On peut aussi n'extraire qu'**un** microservice, celui qui en a vraiment besoin.
#
# **Perspectives.** Le mouvement de balancier est réel : après l'enthousiasme, des équipes regroupent leurs services
# trop fins. La leçon n'est pas « les microservices sont morts », mais « la taille se justifie ». Le chemin inverse,
# extraire peu à peu des services d'un monolithe bien rangé, est souvent le plus sûr (le *strangler fig* décrit par
# Martin Fowler). Dans tous les cas, l'investissement dans les frontières n'est jamais perdu.
#
# Et Backbeat ? Soixante développeurs et des pics violents plaident pour. Un cœur de métier très transactionnel et des
# livraisons encore groupées plaident contre. Le [chapitre 19](../19_choosing_a_style/README.md) tranchera, avec tous
# les styles sur la table.
#
# > **À retenir.**
# > - Une transaction qui traverse des services est d'abord le signe d'une mauvaise frontière.
# > - Quand elle est inévitable, une saga défait ce qui a été fait. Il lui faut des compensations répétables, un
# >   journal durable et des actions idempotentes.
# > - Comptez les quanta, pas les services. Une base commune ou un appel synchrone suffisent à recoller deux services.
# > - Ce style achète de l'autonomie avec de la complexité. Il n'est rentable que si l'autonomie manque vraiment.
#
# **Suite :** [exercices](18_exercises.ipynb), puis [chapitre 19, choisir un style](../19_choosing_a_style/README.md).
