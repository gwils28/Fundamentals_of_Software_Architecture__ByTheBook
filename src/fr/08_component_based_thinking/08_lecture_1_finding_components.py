# %% [markdown]
# # Chapitre 8 - Cours 1 : trouver les composants logiques
#
# [English version](../../en/08_component_based_thinking/08_lecture_1_finding_components.ipynb)
#
# Un développeur voit des classes. Un architecte voit des **composants** : des blocs plus gros, qui rendent chacun
# un service au métier. Avant de parler de microservices ou de bases de données, il faut savoir *ce que fait* le
# système et *comment ce travail se découpe*. Ce cours montre comment obtenir une première carte des composants, et
# quel piège éviter en chemin.
#
# Plan :
# 1. Qu'est-ce qu'un composant logique ?
# 2. Architecture logique et architecture physique
# 3. Une démarche en boucle
# 4. Première approche : suivre un parcours
# 5. Deuxième approche : partir des acteurs
# 6. Le piège des entités
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 8. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import matplotlib.pyplot as plt
from archkit import ch08_components as c8
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, suptitle, GREEN, BLUE, AMBER, RED, LIGHT
set_style()

# %% [markdown]
# ## 1. Qu'est-ce qu'un composant logique ?
#
# **Le problème.** Backbeat compte des centaines de classes. Personne ne peut raisonner sur des centaines d'objets
# à la fois. Il faut un niveau intermédiaire entre « la classe » et « tout le système ».
#
# **L'intuition.** Pour décrire un club de jazz, on ne parle pas de ses murs. On cite ses pièces et ses rôles : la
# vitrine, le guichet, le placeur, la comptabilité. Chacun a un travail reconnaissable.

# %%
d = Diagram(12, 4.9, title=t("c8_club_title"), subtitle=t("c8_club_sub"))
d.zone(2.7, 2.45, 4.4, 4.7, t("venue"), kind="accent")
d.zone(9.3, 2.45, 4.4, 4.7, "Backbeat", kind="primary")
for i, comp in enumerate(["browse_events", "take_payment", "hold_seats", "settle_venues"]):
    y = 3.85 - 1.02 * i
    a = d.box(2.7, y, t(f"c8_club_{i}"), w=3.7, h=0.7, kind="accent")
    b = d.box(9.3, y, t("c8_" + comp), w=3.7, h=0.7, kind="primary")
    d.arrow(a, b, style="<|-|>", ls=":")
d.show()

# %% [markdown]
# **La définition.** Un **composant logique** est un bloc du système qui remplit une fonction pour le métier. En
# pratique, c'est un ensemble de classes ou de fichiers rangés dans un même dossier (ou espace de noms). Le chemin
# du dossier indique le domaine, puis le composant : `sales/hold_seats` se lit « dans le domaine Ventes, le composant
# qui bloque les sièges ».
#
# Cette convention a une conséquence très utile : **les composants d'un système se lisent dans son arborescence**.

# %%
components, orphans = c8.components_from_paths(c8.SOURCE_TREE)
d = Diagram(12, 6.4, title=t("c8_tree_title"), subtitle=t("c8_tree_sub"))
root = d.box(1.2, 3.2, "backbeat/", w=1.8, mono=True, kind="neutral")
domains = {"catalogue": 5.3, "sales": 3.2, "access": 0.95}
boxes = {k: d.box(4.2, y, k + "/", w=2.2, mono=True, kind="blue") for k, y in domains.items()}
for box in boxes.values():
    d.arrow(root, box, src="right", dst="left")
for i, folder in enumerate(components):
    domain, leaf = folder.split("/")[1:]
    leaf_box = d.box(8.3, 5.75 - 0.86 * i, leaf + "/", w=3.0, h=0.62, mono=True, kind="primary")
    d.arrow(boxes[domain], leaf_box, src="right", dst="left")
bad = d.box(4.2, 2.1, orphans[0].split("/")[-1], w=2.2, h=0.6, mono=True, kind="danger")
d.arrow(boxes["sales"], bad, color=RED)
d.text(1.45, 2.1, t("c8_orphan"), color=RED, fontsize=8.5)
d.show()
for folder, files in components.items():
    print(t("c8_comp_line", folder=folder, n=len(files)))
print(t("c8_orphan_line", file=orphans[0]))

# %% [markdown]
# **Lecture.** Une fonction de quelques lignes (`components_from_paths`) retrouve les sept composants. Elle signale
# aussi un **orphelin** : `discounts.py`, posé dans le domaine Ventes, hors de tout composant. Ce genre de fichier
# grossit en silence, car personne n'en est responsable. Le chapitre 6 transforme ce type de contrôle en test
# automatique.
#
# > **À retenir.** Un composant n'est ni une classe, ni un serveur. C'est un dossier de code qui a un travail, et un
# > nom qui dit ce travail.
#
# ## 2. Architecture logique et architecture physique
#
# Deux questions se mélangent souvent :
#
# - **que fait le système, et comment ses parties se parlent-elles ?** C'est l'architecture **logique** ;
# - **où cela tourne-t-il ?** Services, bases, interfaces, protocoles : c'est l'architecture **physique**.

# %%
d = Diagram(12, 4.6, title=t("c8_logical_title"), subtitle=t("c8_logical_sub"))
who, hall = d.person(0.7, 3.7, t("customer")), d.person(0.7, 1.2, t("venue"))
pos = {"browse_events": (3.0, 3.8), "place_order": (6.0, 3.8), "issue_tickets": (9.9, 3.8), "hold_seats": (6.0, 2.4),
       "take_payment": (9.9, 2.4), "publish_event": (3.0, 1.0), "settle_venues": (9.9, 1.0)}
b = {k: d.box(*xy, t("c8_" + k), w=2.4, kind="primary") for k, xy in pos.items()}
d.arrow(who, b["browse_events"])
d.arrow(hall, b["publish_event"])
for a, z in [("browse_events", "place_order"), ("place_order", "take_payment"), ("place_order", "hold_seats"),
             ("place_order", "issue_tickets"), ("publish_event", "browse_events"), ("settle_venues", "take_payment")]:
    d.arrow(b[a], b[z])
d.show()

# %% [markdown]
# Rien ici ne dit si Backbeat est une application ou vingt services. Et c'est voulu : la même carte peut se réaliser
# de plusieurs façons.

# %%
fig, axes = plt.subplots(1, 2, figsize=(13, 5.9))
d = Diagram(7, 5.6, title=t("c8_phys_mono"), ax=axes[0])
site = d.box(3.5, 5.1, t("c8_web"), w=2.0, h=0.6, kind="neutral")
zone = d.zone(3.5, 2.95, 6.6, 2.9, t("c8_deploy"), kind="primary")
names = ["browse_events", "publish_event", "hold_seats", "place_order", "take_payment", "issue_tickets"]
for i, k in enumerate(names):
    d.box(1.4 + 2.1 * (i % 3), 3.35 - 1.1 * (i // 3), t("c8_" + k).replace(" ", "\n", 1), w=1.9, h=0.8, kind="primary", fontsize=9)
base = d.db(3.5, 0.6, t("database"), w=2.4)
d.arrow(site, zone)
d.arrow(zone, base)
d.check()
d = Diagram(7, 5.6, title=t("c8_phys_serv"), ax=axes[1])
site = d.box(3.5, 5.1, t("c8_web"), w=2.0, h=0.6, kind="neutral")
groups = [("c8_svc_venues", names[:2]), ("c8_svc_sales", names[2:5]), ("c8_svc_access", names[5:])]
for i, (svc, comps) in enumerate(groups):
    x = 1.2 + 2.3 * i
    zone = d.zone(x, 2.8, 2.1, 3.3, t(svc), kind=("accent", "primary", "blue")[i])
    for j, k in enumerate(comps):
        d.box(x, 3.62 - 0.95 * j, t("c8_" + k).replace(" ", "\n", 1), w=1.8, h=0.68, kind=("accent", "primary", "blue")[i], fontsize=9)
    d.arrow(site, zone, src="bottom", dst="top")
    d.arrow(zone, d.db(x, 0.48, "", w=1.2, h=0.9))
d.check()
suptitle(fig, t("c8_physical_title"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Les six composants sont les mêmes. À gauche, un appel entre deux composants est un appel de fonction ;
# à droite, il traverse parfois le réseau. Ce choix a des conséquences énormes (chapitre 9), mais il ne change pas
# le travail à faire.
#
# | | Architecture logique | Architecture physique |
# |---|---|---|
# | Question | quoi, et qui parle à qui | où, et avec quelle technique |
# | On y voit | composants, acteurs, échanges | services, bases, interfaces, protocoles |
# | Se vérifie dans | les dossiers du code | les déploiements |
# | Change quand | le métier change | la charge, les équipes ou les coûts changent |
# | Si on l'oublie | on déploie des services sans savoir ce qu'ils contiennent | le système reste sur le papier |
#
# Passer directement au schéma physique est tentant : il paraît concret. Mais il cache des informations. Si
# l'encaissement est éparpillé dans trois services, aucune boîte ne le montre. La carte logique, si.
#
# **Avantage** de commencer par le logique : on compare des découpages en quelques minutes, avant tout engagement.
# **Inconvénient** : la carte ne dit rien de la performance ni du coût, et elle se périme si personne ne la
# confronte au code. **Alternative** pour un très petit outil : une seule page de code n'a pas besoin de carte.
#
# ## 3. Une démarche en boucle
#
# Personne ne trouve les bons composants du premier coup. Au début du projet, on en sait le moins : c'est le pire
# moment pour chercher la perfection. Il vaut mieux partir d'une hypothèse et la corriger.

# %%
d = Diagram(12, 4.6, title=t("c8_loop_title"), subtitle=t("c8_loop_sub"))
places = [(1.5, 3.8), (6.0, 3.8), (10.4, 3.8), (8.6, 0.8), (3.4, 0.8)]
steps = [d.box(x, y, t(f"c8_loop_{i}"), w=2.7, h=1.0, kind="accent" if i == 4 else "primary")
         for i, (x, y) in enumerate(places)]
for a, z in zip(steps, steps[1:]):
    d.arrow(a, z)
d.arrow(steps[4], steps[1], src="top", dst="bottom")
d.text(6.6, 2.25, t("c8_loop_mid"), fontstyle="italic")
d.show()

# %% [markdown]
# Les étapes 1 et 2 font l'objet de ce cours et du début du suivant. Les étapes 3 à 5 sont dans le
# [cours 2](08_lecture_2_refining_and_coupling.ipynb). La boucle ne s'arrête pas à la mise en production : quand
# Backbeat ajoutera la revente de billets, on y repassera.
#
# Au départ, un composant est un **seau vide** : une étiquette, aucun contenu. Reste à trouver les étiquettes. Deux
# approches fonctionnent bien.
#
# ## 4. Première approche : suivre un parcours
#
# On déroule le parcours principal d'un utilisateur, sans les erreurs, et on associe un composant à chaque étape.

# %%
d = Diagram(13, 3.6, title=t("c8_wf_title"), subtitle=t("c8_wf_sub"), scale=0.92)
previous = None
for i, (story, comp) in enumerate(c8.WORKFLOW):
    x = 0.85 + 1.61 * i
    step = d.box(x, 2.75, t("c8_s_" + story), w=1.35, h=0.9, kind="neutral", fontsize=9)
    comp_box = d.box(x, 0.8, t("c8_" + comp).replace(" ", "\n", 1), w=1.45, h=0.95, kind="primary", fontsize=9)
    d.arrow(step, comp_box, ls=":")
    if previous:
        d.arrow(previous, step)
    previous = step
d.show()

# %% [markdown]
# Huit étapes, huit composants. Ce n'est pas une règle : si deux étapes envoient un e-mail, elles partagent le même
# composant.
#
# **Point fort** : l'approche est naturelle quand le métier est un enchaînement (acheter, instruire un dossier,
# livrer un colis). **Point faible** : elle ne voit que ce qui se trouve sur le chemin.
#
# ## 5. Deuxième approche : partir des acteurs
#
# On liste ceux qui agissent sur le système, puis leurs actions principales. Le **système lui-même** est un acteur :
# libérer un siège non payé au bout de dix minutes, personne ne le demande, et pourtant il faut le faire.

# %%
d = Diagram(14.4, 6.6, title=t("c8_aa_title"), subtitle=t("c8_aa_sub"), scale=0.85)
kinds = {"customer": "primary", "venue": "accent", "staff": "blue", "system": "plum"}
for i, actor in enumerate(c8.ACTORS):
    comps = dict.fromkeys(c8.STORIES[s].component for s in c8.allocate("actor")[actor])
    y = 5.8 - 1.65 * i
    who = d.person(0.8, y, t("c8_a_" + actor), kind=kinds[actor])
    act = d.box(3.75, y, t("c8_act_" + actor), w=4.0, h=0.95, kind="neutral", fontsize=9)
    d.arrow(who, act)
    for j, comp in enumerate(comps):
        box = d.box(6.95 + 1.36 * j, y, t("c8_" + comp).replace(" ", "\n", 1), w=1.26, h=0.85, kind=kinds[actor], fontsize=8.5)
        if j == 0:
            d.arrow(act, box, ls=":")
d.show()

# %% [markdown]
# Les composants d'une ligne se déduisent des actions de l'acteur. Certains apparaissent deux fois. « Encaisser » sert le spectateur qui paie *et* l'équipe qui rembourse.
# C'est une information précieuse : ce composant aura **deux raisons de changer**. Nous y reviendrons au cours 2.
#
# Comparons les deux approches sur les vingt récits de Backbeat (un **récit utilisateur** est une demande courte,
# écrite du point de vue de celui qui en a besoin).

# %%
by_workflow = {comp for _, comp in c8.WORKFLOW}
fig, ax = plt.subplots(figsize=(11, 2.9))
for row, (key, known) in enumerate([("c8_cov_aa", set(c8.COMPONENTS)), ("c8_cov_wf", by_workflow)]):
    for col, comp in enumerate(c8.COMPONENTS):
        ok = comp in known
        ax.scatter(col, row, s=330, color=(BLUE if row == 0 else GREEN) if ok else LIGHT, zorder=3)
ax.set_xticks(range(len(c8.COMPONENTS)), [t("c8_" + c).replace(" ", "\n", 1) for c in c8.COMPONENTS], fontsize=8)
ax.set_yticks([0, 1], [t("c8_cov_aa"), t("c8_cov_wf")], fontsize=10)
ax.set_ylim(-0.6, 1.6)
ax.grid(False)
ax.spines[:].set_visible(False)
ax.tick_params(length=0)
title(ax, t("c8_cov_title"), t("c8_cov_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Le parcours du spectateur trouve 8 composants sur 11. Il manque la publication des concerts, les
# reversements et le suivi des ventes : personne ne les croise en achetant un billet. Attention à ne pas en tirer
# trop : nous n'avons modélisé **qu'un** parcours. Avec celui de la salle et celui de la comptabilité, l'approche par
# parcours aurait tout trouvé.
#
# | | Parcours | Acteur / action |
# |---|---|---|
# | Point de départ | un enchaînement d'étapes | une liste de personnes et d'automates |
# | Convient si | un type d'utilisateur domine, le métier est un processus | plusieurs rôles différents |
# | Produit | peu de composants, dans l'ordre d'exécution | plus de composants, sans ordre |
# | Risque | oublier les coulisses | multiplier les composants trop fins |
# | En pratique | commencer par lui pour comprendre le métier | l'utiliser ensuite pour compléter |
#
# **Une alternative** : l'*event storming*, proposé par Alberto Brandolini. Métier et développeurs collent au mur les
# événements importants (« billet vendu », « concert annulé »), puis cherchent les groupes qui se forment. L'atelier
# est plus long, mais très efficace quand le métier est complexe et mal connu.
#
# ## 6. Le piège des entités
#
# Une troisième approche vient à l'esprit de tout le monde. Quels sont les noms importants ? Événement, commande,
# billet, client, salle. Créons donc un « gestionnaire » pour chacun ! C'est rapide, propre, symétrique... et c'est
# l'antipattern que Richards et Ford appellent l'**Entity Trap**, le piège des entités.
#
# Répartissons les mêmes vingt récits de deux façons : d'après la donnée dont ils parlent, puis d'après l'action.

# %%
colors = {1: GREEN, 2: AMBER, 3: RED}
fig, axes = plt.subplots(1, 2, figsize=(12, 4.9))
for ax, attr, prefix, name in [(axes[0], "entity", "c8_e_", "c8_trap_left"), (axes[1], "component", "c8_", "c8_trap_right")]:
    c8.bars_of_stories(ax, c8.allocate(attr), prefix, colors.get)
    title(ax, t(name), t("c8_trap_sub"))
handles = [plt.Rectangle((0, 0), 1, 1, color=colors[k]) for k in (1, 2, 3)]
axes[1].legend(handles, [t(f"c8_trap_{k}") for k in (1, 2, 3)], loc="lower right")
fig.tight_layout()
plt.show()
same = [fmt(c8.collision_probability(c8.allocate(a)), 1, pct=True) for a in ("entity", "component")]
print(t("c8_trap_print", a=same[0], b=same[1]))

# %% [markdown]
# **Lecture.** À gauche, le « Gestionnaire de commandes » ramasse la moitié des récits, au service de trois acteurs
# différents. À droite, aucun composant ne dépasse trois récits. Prenons deux modifications au hasard : elles tombent
# dans le même composant 31,5 % du temps à gauche, 10 % à droite. Or deux développeurs qui travaillent dans le même
# composant se gênent : conflits de fusion, tests communs, livraison à coordonner.
#
# La répartition est la nôtre et se discute. Mais le mécanisme est général : presque tout, dans une billetterie, a
# un rapport avec une commande.

# %%
d = Diagram(12, 5.8, title=t("c8_bag_title"), subtitle=t("c8_bag_sub"))
center = d.box(2.0, 2.8, t("c8_bag_center"), w=2.9, h=1.6, kind="danger", bold=True)
inside = {}
for s in c8.allocate("entity")["order"]:
    inside.setdefault(c8.STORIES[s].component, []).append(s)
for i, (comp, stories) in enumerate(inside.items()):
    y = 5.25 - 0.97 * i
    box = d.box(7.6, y, t("c8_" + comp), w=3.2, h=0.62, kind="primary")
    d.arrow(center, box, src="right", dst="left", ls=":")
    for j in range(len(stories)):
        d.box(9.8 + 0.7 * j, y, "", w=0.5, h=0.5, kind="accent")
d.show()

# %% [markdown]
# Pourquoi est-ce un piège ?
#
# 1. **Le nom ne dit rien.** Que fait un gestionnaire de commandes ? « Il gère les commandes. » Comparez avec
#    « Bloquer les sièges ».
# 2. **Il attire tout.** Comme son nom n'exclut rien, chaque nouvelle demande y trouve sa place.
# 3. **Il devient trop gros** pour être testé, compris et déployé sereinement.
#
# **Signal d'alerte** : un suffixe vague comme *Manager*, *Handler*, *Controller*, *Processor* ou *Engine*. Il ne
# prouve rien, mais il mérite une question : « quel verbe mettrais-je à la place ? »
#
# **Et quand les entités conviennent-elles ?** Si le logiciel ne fait que créer, lire, modifier et supprimer des
# fiches, le découpage par entité est honnête. Mais alors, on n'a pas vraiment besoin d'une architecture : un
# framework d'administration ou un outil *no-code* fera l'affaire.
#
# **Perspective.** Les entités ne disparaissent pas pour autant : elles vivent *dans* les composants. La conception
# pilotée par le domaine (DDD) va plus loin et accepte que « commande » ait un sens différent pour les ventes et pour
# la comptabilité. Le chapitre 7 a présenté cette idée sous le nom de contexte délimité.
#
# > **À retenir.** Un composant logique est un dossier de code qui remplit une fonction du métier. On trouve les
# > premiers en suivant un parcours ou en listant acteurs et actions. On les nomme avec un **verbe**, pas avec une
# > donnée. La première carte est fausse, et c'est normal : elle sert à commencer.
#
# **Suite :** [cours 2, affiner les composants et maîtriser leur couplage](08_lecture_2_refining_and_coupling.ipynb).
