# %% [markdown]
# # Chapitre 26 - Cours 2 : équipes, voisins, entreprise, métier et IA
#
# [English version](../../en/26_architectural_intersections/26_lecture_2_organisation_and_business.ipynb)
#
# Le [cours 1](26_lecture_1_technical_alignment.ipynb) restait dans la technique. Ici, on lève la tête : les personnes qui
# construisent, les systèmes d'à côté, les règles de la maison mère, la direction que prend la société, et les modèles de langage que
# tout le monde veut brancher quelque part. Le code peut être parfait et l'architecture échouer pour l'une de ces raisons.
#
# Plan :
# 1. Équipes : qui faut-il réunir pour changer une chose ?
# 2. Aucune organisation n'est la meilleure partout
# 3. Intégration : le voisin qui ralentit
# 4. Entreprise : les règles du groupe
# 5. Métier : la situation change la réponse
# 6. Se préparer à ce que l'on ne connaît pas
# 7. IA générative : isoler, vérifier, mesurer
# 8. L'IA comme assistante de l'architecte
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 26. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch26_intersections as c26
from archkit.plotting import set_style, title, BLUE, GREEN, AMBER, RED, INK2, SECONDARY, NEUTRAL
set_style()

# %% [markdown]
# ## 1. Équipes : qui faut-il réunir pour changer une chose ?
#
# Melvin Conway l'a observé dès 1968 : une organisation conçoit des systèmes qui copient sa propre structure de communication. Si les
# équipes sont l'interface, le métier et la base, on obtiendra trois couches, quoi que dise le schéma.
#
# Voici le même système, 15 morceaux de code, avec deux façons de répartir les équipes.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 4.3))
c26.draw_org("layers", axes[0], t("c26_org_layers"))
c26.draw_org("domains", axes[1], t("c26_org_domains"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** « Permettre d'échanger un billet » touche l'interface, les règles et la base de Commandes. À gauche, trois équipes, trois listes de
# priorités, trois attentes. À droite, une seule.
#
# Et si l'architecture est découpée par domaine, mais les équipes par couche ? Chaque service appartient alors à trois équipes : on paie les
# services *et* les réunions. C'est le désalignement le plus courant. On peut changer l'architecture, ou changer les équipes *pour* obtenir
# l'architecture voulue : c'est la **manœuvre de Conway inversée**.
#
# Skelton et Pais (*Team Topologies*) proposent quatre types d'équipe, utiles pour en parler :
#
# | Type | Rôle | Chez Backbeat |
# |---|---|---|
# | Alignée sur un flux | livre un domaine de bout en bout | Commandes, Billets |
# | Plateforme | fournit des outils en libre-service | livraison, surveillance |
# | Sous-système compliqué | porte une expertise rare | la grille en mémoire de Placement |
# | Facilitatrice | aide les autres un temps, puis s'en va | accessibilité, tests |
#
# ## 2. Aucune organisation n'est la meilleure partout
#
# Certains changements traversent tous les domaines : nouvelle charte graphique, nouvelle version de la base, règle de sécurité. Pour eux, l'équipe
# « interface » était bien pratique. Comptons les équipes en moyenne, selon la part de ces changements.

# %%
share = np.linspace(0, 1, 101)
fig, ax = plt.subplots(figsize=(8.6, 4))
ax.plot(share, c26.mean_teams(share, "layers"), color=BLUE)
ax.plot(share, c26.mean_teams(share, "domains"), color=AMBER)
ax.axvline(1 / 3, color=INK2, ls=":", lw=1.2)
ax.text(0.03, 3.1, t("c26_org_layers"), color=BLUE)
ax.text(0.6, 4.05, t("c26_org_domains"), color=AMBER, ha="right")
ax.xaxis.set_major_formatter(lambda x, _: fmt(x, 0, pct=True))
ax.set(xlabel=t("c26_cross_x"), ylabel=t("c26_cross_y"), ylim=(0, 5.4))
title(ax, t("c26_cross_title"), t("c26_cross_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Les équipes par domaine gagnent tant que moins d'un tiers des changements sont transversaux. C'est le cas de la plupart des produits, pas de
# tous. Voilà un calcul que l'on peut faire **sur ses propres données** : prenez les cinquante derniers changements et comptez les équipes.
#
# Le modèle compte les équipes, pas la difficulté des échanges ; et une équipe plateforme change la donne, en absorbant une part des changements transversaux.
#
# **Comment détecter le désalignement ?** On compare les dépendances du code avec les conversations réelles : c'est la *congruence socio-technique*
# (exercice B1).
#
# ## 3. Intégration : le voisin qui ralentit
#
# Le groupe demande que chaque achat crédite des points de **fidélité** dans son système central. Un appel de plus, 100 ms. Un jour, ce système
# répond en 10 secondes. Trois façons d'être raccordé :

# %%
c26.draw_integration()

# %% [markdown]
# Commandes et Catalogue tournent dans le même serveur, avec 100 fils d'exécution (*threads*). Il reçoit 40 pages de programme et 20 achats par seconde. Le partenaire
# ralentit pendant deux minutes.

# %%
rng = np.random.default_rng(5)
fig, ax = plt.subplots(figsize=(9.4, 4.1))
ax.axvspan(120, 240, color=SECONDARY[100], lw=0)
ax.text(180, 0.92, t("c26_slow_window"), ha="center", color=SECONDARY[800], fontsize=9.5)
for design in ("wait", "timeout", "queue"):
    at, refused, is_page = c26.slow_partner(design, rng)
    during = (at >= 120) & (at < 240)
    print(t("c26_slow_row", name=t("c26_int_" + design), x=fmt(refused[during].mean(), 0, pct=True)))
    if design == "wait":
        ax.plot(*c26.refused_by_window(at[~is_page], refused[~is_page]), color=NEUTRAL[500], lw=1.4, ls="--")
        ax.plot(*c26.refused_by_window(at[is_page], refused[is_page]), color=RED, lw=2.4)
ax.text(252, 0.62, t("c26_slow_pages"), color=RED, fontsize=9.5)
ax.text(252, 0.5, t("c26_slow_buy"), color=NEUTRAL[500], fontsize=9.5)
ax.yaxis.set_major_formatter(lambda y, _: fmt(y, 0, pct=True))
ax.set(xlabel=t("c26_slow_x"), ylabel=t("c26_slow_y"), ylim=(0, 1), xlim=(0, 480))
title(ax, t("c26_slow_title"), t("c26_slow_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** La courbe rouge est la version « attendre ». Chaque achat retient un fil pendant dix secondes ; en quelques secondes, ils sont tous pris. Dès lors, un
# visiteur qui veut *seulement lire le programme* est refusé une fois sur deux, à cause d'un système de fidélité dont il ignore l'existence. Les
# deux autres versions ne refusent personne.
#
# | Choix | Avantage | Prix |
# |---|---|---|
# | Limiter l'attente | simple, protège les fils | que fait-on quand le délai expire ? il faut le décider avec le métier |
# | Déposer un message | aucun lien avec la panne | points crédités plus tard, une file à exploiter |
# | Cloisonner (*bulkhead*) | la panne reste dans son compartiment | capacité réservée, donc parfois inutilisée |
# | Couper le circuit (*circuit breaker*) | cesse d'insister, laisse le voisin se remettre | réglages délicats |
#
# **Quatre questions avant de se raccorder** : le voisin est-il aussi disponible que nous ? tient-il notre charge ? qui prévient qui quand le contrat change ?
# et cet appel **fusionne-t-il deux quanta** (chapitre 7) ? Si l'appel est synchrone, la réponse à la dernière est presque toujours oui.
#
# ## 4. Entreprise : les règles du groupe
#
# Une solution brillante qui ignore les normes de la maison finit souvent classée « cas à part », puis remplacée. Le mieux est de tenir à jour un tableau
# simple.

# %%
c26.draw_standards()

# %% [markdown]
# Remarquez les **trois** statuts. S'écarter d'une règle est permis : la vente ne passe pas par le bus du groupe, l'exception est expliquée dans un ADR, avec une date
# de fin. Ce qui coûte cher, ce sont les deux lignes rouges, que l'on découvrira lors d'un audit.
#
# Les normes ont de vrais avantages (sécurité, mobilité des personnes, achats groupés) et de vrais défauts (moyenne pour tous, lenteur à changer). L'architecte
# sert de pont : il applique, il demande des exceptions argumentées, et il fait évoluer les règles.
#
# ## 5. Métier : la situation change la réponse
#
# Le livre parle d'**isomorphisme entre domaine et architecture** : la forme de l'architecture doit correspondre à la forme du problème. Une société qui coupe ses
# budgets n'a pas les mêmes besoins qu'une société qui rachète ses concurrents. Donnons des poids à chaque situation et relisons les étoiles du livre.

# %%
c26.draw_business()

# %% [markdown]
# **Lecture.** Regardez les colonnes extrêmes : le monolithe modulaire est premier quand on coupe les budgets et dernier ex æquo en pleine croissance ; les microservices font
# presque l'inverse. « Service-based » n'est premier qu'une fois, à égalité, mais ne descend jamais sous 2,9 : c'est ce qui en fait un choix prudent quand on *ignore* où va la société.
#
# **À ne pas surinterpréter.** Les poids sont inventés, et une moyenne cache un défaut rédhibitoire : une note de 4,3 avec une étoile en élasticité ne survivra pas à l'ouverture du
# festival. Ce tableau ouvre la discussion avec la direction, il ne la conclut pas (chapitre 19).
#
# **Le désalignement se détecte en posant la question deux fois par an** : « qu'est-ce qui a changé dans la société ? » Backbeat a été rachetée ; personne n'a prévenu l'architecture.
#
# ## 6. Se préparer à ce que l'on ne connaît pas
#
# On distingue ce que l'on sait ignorer (« quel sera le pic ? ») et ce que l'on **ignore ignorer**, comme une loi inattendue ou une mode soudaine. On ne peut pas concevoir pour les secondes.
#
# Barry O'Reilly propose une piste, la **théorie de la résidualité** : soumettre l'architecture à beaucoup de chocs imaginés, même farfelus, et noter ce qui en reste, le *résidu*. À force,
# l'architecture résiste aussi à des chocs *jamais envisagés*. Est-ce plausible ? Un modèle jouet : 60 points faibles ; chaque choc en touche 3 ; étudier un choc répare ces 3 points ; un choc inconnu est surmonté si ses 3 points sont
# déjà réparés.

# %%
rng = np.random.default_rng(11)
studied = [0, 5, 10, 20, 30, 40, 60, 80]
fig, ax = plt.subplots(figsize=(8.8, 4.2))
for level, color, spot in ((0, NEUTRAL[500], (31, 0.3)), (1, BLUE, (31, 0.47)), (2, GREEN, (14, 0.86))):
    curve = [c26.surprise_survival(n, rng, level) for n in studied]
    ax.plot(studied, curve, color=color, marker="o")
    ax.text(*spot, t(f"c26_res_{level}"), color=color, fontsize=9.5)
    print(t(f"c26_res_{level}"), [fmt(v, 2) for v in curve])
ax.yaxis.set_major_formatter(lambda y, _: fmt(y, 0, pct=True))
ax.set(xlabel=t("c26_res_x"), ylabel=t("c26_res_y"), ylim=(0, 1), xlim=(-2, 84))
title(ax, t("c26_res_title"), t("c26_res_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Tout dépend d'une hypothèse. Si les chocs, si différents soient-ils, pressent souvent **les mêmes points** (vert), dix chocs étudiés suffisent à surmonter plus de la moitié des surprises. S'ils frappent
# au hasard (gris), dix chocs étudiés ne servent presque à rien. Notez la fin : à 80 chocs, le hasard passe devant. Quand tout se concentre, les points rares restent longtemps sans réparation.
#
# L'intuition favorable : grève, orage, canicule ou star annulée aboutissent tous à « rembourser massivement et prévenir tout le monde ». Ce modèle ne *prouve* pas la théorie ; il montre à quelle condition elle peut marcher. Et il
# oublie le coût des réparations, qui ajoutent de la complexité. Alternatives : architecture évolutive (fonctions d'aptitude), petites étapes, décisions réversibles.
#
# ## 7. IA générative : isoler, vérifier, mesurer
#
# Backbeat veut analyser les messages des spectateurs, sans y laisser de données personnelles. Un grand modèle de langage (*LLM*) sait anonymiser un texte. Mais lequel choisir, sera-t-il encore le meilleur dans six mois, et que
# se passe-t-il quand il se trompe ? On le traite comme un composant **remplaçable, faillible et mesurable**.

# %%
c26.draw_ai()

# %% [markdown]
# - **L'interface** (abstraction) : le reste du système dit « anonymise », jamais le nom d'un fournisseur.
# - **Le garde-fou** (*guardrail*) : une vérification simple et déterministe de la sortie. En cas de doute, une personne relit.
# - **L'évaluation** (*evals*) : des exemples annotés à la main, rejoués à chaque changement de modèle ou de consigne.
#
# Construisons l'évaluation. Aucun modèle n'est appelé ici : trois **moteurs factices**, faits de règles, jouent le rôle des candidats. Le banc d'essai, lui, est réel, et marcherait avec de vrais modèles.

# %%
fig, ax = plt.subplots(figsize=(7.6, 4.6))
texts = [plain for plain, _, _ in c26.messages()]
for (name, engine), color in zip(c26.ENGINES.items(), (AMBER, BLUE, RED)):
    hidden, kept = c26.evaluate(engine)
    ax.scatter(kept, hidden, s=170, color=color, zorder=3)
    side = -1 if kept > 0.5 else 1
    ax.text(kept + side * 0.05, hidden, f"{t('c26_ev_' + name)}\n{fmt(hidden, 0, pct=True)}, {fmt(kept, 0, pct=True)}", color=color,
            va="center", ha="right" if side < 0 else "left", fontweight="bold")
    print(t("c26_ev_guard", name=t("c26_ev_" + name), n=sum(c26.guard(engine(x)) for x in texts), total=len(texts)))
ax.add_patch(plt.Rectangle((0.9, 0.95), 0.15, 0.1, fc=GREEN, alpha=0.25, ec="none"))
ax.text(0.88, 1.0, t("c26_ev_goal"), color=GREEN, ha="right", va="center")
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_formatter(lambda v, _: fmt(v, 0, pct=True))
ax.set(xlabel=t("c26_ev_x"), ylabel=t("c26_ev_y"), xlim=(0, 1.05), ylim=(0, 1.05))
title(ax, t("c26_ev_title"), t("c26_ev_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Le moteur C protège le mieux (83 %), en détruisant presque tout ce que l'on voulait analyser (17 % conservés). Le moteur B garde tout, mais rate un tiers des données : un prénom absent de sa liste, une adresse postale, des noms en minuscules. **Un
# seul chiffre aurait menti** ; il en faut deux, et c'est au métier de dire quel compromis est acceptable.
#
# Le garde-fou, lui, laisse passer les dix messages de chaque moteur, y compris ceux où un nom subsiste : il ne sait vérifier que les adresses électroniques et les longs numéros. Un garde-fou réduit un risque précis, il ne remplace pas l'évaluation.
#
# | Intégrer un LLM | |
# |---|---|
# | Quand | tâche de langage, erreur tolérable ou relue, résultat vérifiable |
# | Quand pas | calcul exact, décision irréversible, aucune donnée pour évaluer |
# | Coûts à prévoir | latence, prix à l'appel, données qui sortent de l'entreprise, réponses qui varient |
# | Alternatives | règles, modèle spécialisé plus petit, personne |
#
# ## 8. L'IA comme assistante de l'architecte
#
# Un modèle est utile pour produire du code précis, lister des risques oubliés, relire un ADR, traduire un schéma en test de structure. Les auteurs du livre sont plus réservés sur les vraies décisions, comme « microservices ou grille en mémoire ? ». La raison est
# l'objet même de ce chapitre : la réponse dépend de huit autres intersections, que le modèle ne voit pas à moins qu'on les lui écrive.
#
# | Demande | Utilité | Précaution |
# |---|---|---|
# | « Quels risques vois-tu dans ce schéma ? » | bonne liste de départ | écarter les risques génériques |
# | « Quels compromis entre orchestration et chorégraphie *ici* ? » | bonne si le contexte est fourni | exiger les arguments contraires |
# | « Écris le test qui interdit cet import » | très bonne | vérifier que le test échoue quand il doit échouer |
# | « Quel style choisir ? » | faible | la décision, et la responsabilité, restent les vôtres |
#
# Un bon usage : lui demander de **contredire** votre décision, et non de la prendre.
#
# > **À retenir.** Comptez les équipes que réunit un changement ordinaire. Ne laissez jamais un voisin retenir vos fils d'exécution. Déclarez vos écarts aux règles, avec une date. Relisez l'architecture quand la *société* change, pas seulement quand le code
# > change. Et traitez un modèle de langage comme un composant remplaçable, vérifié et mesuré.
#
# **Suite :** [exercices](26_exercises.ipynb), puis [chapitre 27, les lois revisitées](../27_laws_revisited/README.md).
