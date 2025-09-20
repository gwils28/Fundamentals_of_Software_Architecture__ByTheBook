# %% [markdown]
# # Chapitre 7 - Cours 1 : le quantum d'architecture
#
# [English version](../../en/07_scope_of_characteristics/07_lecture_1_architecture_quantum.ipynb)
#
# Jusqu'ici, nous avons parlé des caractéristiques « du système », comme s'il était d'un seul tenant. Pourtant, le
# paiement et le catalogue n'ont presque rien en commun. Ce cours introduit la notion qui permet de dire **sur quel
# périmètre** une caractéristique s'applique, puis en fait un calcul que l'ordinateur peut mener à notre place.
#
# Plan :
# 1. Un seul jeu de caractéristiques ? Vraiment ?
# 2. Le quantum d'architecture
# 3. Ce qui colle les morceaux : les couplages
# 4. Calculer les quanta avec un graphe
# 5. Quand un appel soude deux quanta
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 7. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch07_scope as c7
from archkit.plotting import set_style, title, suptitle, GREEN, AMBER, RED, INK, SEQ, BG
set_style()

# %% [markdown]
# ## 1. Un seul jeu de caractéristiques ? Vraiment ?
#
# Reprenons les neuf modules de Backbeat et demandons, pour chacun, ce dont il a **vraiment** besoin.

# %%
m = c7.need_matrix()
fig, ax = plt.subplots(figsize=(9, 4.9))
ax.imshow(m, cmap=SEQ, vmin=0, vmax=4, aspect="auto")
for (i, j), v in np.ndenumerate(m):
    ax.text(j, i, v, ha="center", va="center", color=BG if v == 3 else INK)
ax.set_xticks(range(m.shape[1]), [c7.cname(c) for c in c7.NEED_CHARS], rotation=30, ha="right")
ax.set_yticks(range(len(m)), [c7.part(p) for p in c7.NEEDS])
ax.tick_params(length=0)
ax.grid(False)
ax.spines[:].set_visible(False)
title(ax, t("c7_need_title"), t("c7_need_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Le catalogue doit être élastique et rapide ; une erreur d'affiche n'est pas un drame. Les reversements peuvent
# prendre toute la nuit, mais chaque centime doit être juste et traçable. Exiger « le maximum partout » reviendrait à
# construire les rapports comme une salle de marché. Exiger « la moyenne partout » décevrait tout le monde.
#
# Peut-être suffit-il d'écrire chaque module avec soin ? Essayons. L'équipe rend le code de la vente parfaitement extensible :
# il suffit d'ajouter des machines. Mais tous les modules partagent la même base, qui plafonne à 400 requêtes par seconde.

# %%
machines = np.arange(1, 21)
fig, ax = plt.subplots(figsize=(9, 4.3))
for cap, color, key in ((400, RED, "c7_cap_one"), (900, GREEN, "c7_cap_two")):
    ax.plot(machines, np.minimum(50 * machines, cap), color=color, marker="o", ms=4, label=t(key, v=cap))
ax.axhline(600, color=INK, lw=1.2, ls="--", label=t("c7_cap_need"))
ax.set_xticks(range(0, 21, 4))
ax.set_ylim(0, 1000)
ax.set_xlabel(t("c7_cap_x"))
ax.set_ylabel(t("c7_cap_y"))
ax.legend(loc="upper left")
title(ax, t("c7_cap_title"), t("c7_cap_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# À partir de 8 machines, ajouter du code ne sert plus à rien. **Une caractéristique ne vaut que ce que vaut le plus faible de
# ses appuis.** Les mesures du chapitre 6 (complexité, couches, cycles) ne pouvaient pas le voir : elles lisent le code et
# s'arrêtent à la porte de la base de données. (Le modèle est idéal : en réalité, la courbe s'infléchit avant le plafond.)
#
# Il nous faut donc une unité plus grande que le composant, qui englobe **tout ce dont une fonction a besoin pour marcher**.
#
# ## 2. Le quantum d'architecture
#
# En physique, un quantum est la plus petite quantité possible d'une grandeur. Richards et Ford empruntent le mot (pluriel :
# des *quanta*) : un **quantum d'architecture** est la plus petite partie du système qui fonctionne de façon indépendante. C'est
# le périmètre sur lequel un jeu de caractéristiques a un sens.

# %%
c7.draw_quantum()

# %% [markdown]
# Les quatre propriétés, avec leur test pratique :
#
# | Propriété | Question à poser |
# |---|---|
# | 1. **Déploiement indépendant** | puis-je le mettre en ligne un mardi sans prévenir les autres équipes ? |
# | 2. **Forte cohésion fonctionnelle** | sa raison d'être tient-elle en une phrase du métier ? |
# | 3. **Faible couplage statique avec l'extérieur** | si le voisin change sa base ou sa bibliothèque, suis-je tranquille ? |
# | 4. **Pas de réponse à attendre d'un autre quantum** | si le voisin est lent, est-ce que je reste rapide ? |
#
# La quatrième demande une précision. La définition du livre cite la communication synchrone, parce que c'est *elle* qui lie
# les quanta entre eux pendant l'exécution : deux quanta peuvent s'appeler, mais tant que dure l'appel, ils partagent leur
# sort. Nous en tirons ici une règle simple : **un appel synchrone nécessaire à la réponse soude les deux côtés**.
#
# > **Intuition.** Un quantum est comme un food truck : cuisine, caisse et réserve sont à bord. Le restaurant d'un centre
# > commercial a sa carte et ses cuisiniers, mais si l'immeuble coupe l'eau, tous les restaurants ferment ensemble. Ils
# > forment un seul quantum, même avec dix enseignes.
#
# La **cohésion** a un modèle connu : le *contexte borné* d'Eric Evans (*Domain-Driven Design*). Dans une grande entreprise, le mot
# « client » n'a pas le même sens au guichet et en comptabilité. Plutôt qu'une classe `Client` universelle dont tout le monde
# dépend, chaque domaine garde la sienne, et l'on traduit aux frontières. Un contexte borné est un excellent candidat pour
# devenir un quantum.
#
# ## 3. Ce qui colle les morceaux : les couplages
#
# « Deux choses sont couplées si changer l'une peut casser l'autre. » Quatre mots permettent d'y voir clair.
#
# - **Couplage sémantique** : il vient du *métier*. Une commande parle forcément de sièges et d'argent. Aucune architecture ne
#   le supprime.
# - **Couplage d'implémentation** : il vient de *nos choix*. Même base, même bibliothèque, appel direct. C'est celui que l'on
#   peut travailler.
#
# Le second se divise à son tour :

# %%
c7.draw_couplings()

# %% [markdown]
# - **Couplage statique** : le câblage. Ce dont une partie a besoin *pour exister et démarrer* : une base, une bibliothèque, un
#   fichier de configuration. À gauche, Catalogue et Commandes ne s'appellent jamais, et pourtant un changement d'adresse dans
#   la bibliothèque les touche tous les deux.
# - **Couplage dynamique** : la conversation. Il naît quand une partie en appelle une autre *pendant l'exécution*, et disparaît
#   ensuite.
#
# | | Statique | Dynamique |
# |---|---|---|
# | Quand existe-t-il ? | toujours | le temps d'un échange |
# | Comment le voir ? | en lisant le code et la configuration | en observant le trafic (traces) |
# | Ce qu'il transmet | les **changements** (« on renomme un champ ») | les **pannes et les lenteurs** |
# | Comment le réduire ? | séparer, dupliquer, traduire à la frontière | passer par des messages, garder une copie locale |
#
# **Fort couplage n'est pas synonyme de mauvais.** À l'intérieur d'un quantum, il est normal et même souhaitable : les morceaux
# travaillent au même but. La règle du livre : plus le périmètre est large, plus le couplage doit être lâche. Renommer un champ
# partagé par trois fonctions d'un fichier prend une minute ; par trois entreprises, un an.
#
# ## 4. Calculer les quanta avec un graphe
#
# Le quantum devient alors un problème de graphe. Chaque partie (page, service, base, bibliothèque) est un point ; chaque
# couplage statique est un trait. **Un quantum est un groupe de points reliés entre eux**, de proche en proche. L'algorithme tient
# en quelques lignes : au départ, chacun est seul ; pour chaque trait, on fusionne les deux groupes.

# %%
def quanta(parts, links):
    """Connected groups of parts (union-find)."""
    leader = {p: p for p in parts}

    def find(p):
        while leader[p] != p:
            p = leader[p]
        return p

    for a, b in links:
        leader[find(a)] = find(b)
    return len({find(p) for p in parts})


systems = c7.topologies()
fig, axes = plt.subplots(2, 2, figsize=(13.5, 10.2))
for ax, (name, system) in zip(axes.flat, systems.items()):
    assert quanta(system.parts, system.static) == len(system.quanta())
    c7.draw_system(system, ax, t(f"c7_top_{name}"))
suptitle(fig, t("c7_top_title"))
fig.tight_layout(rect=(0, 0, 1, 0.97), h_pad=3.5)
plt.show()

# %% [markdown]
# **Lecture.** Trois des quatre dessins ont **un seul** quantum.
#
# - **Monolithe** : évident, tout part ensemble.
# - **5 services, une base** : découper le code n'a pas suffi. La base est un point commun : un changement de schéma ou une base
#   saturée touche les cinq. Ce style reste très utile ([chapitre 14](../14_service_based/README.md)), à condition de ne pas lui
#   prêter une indépendance qu'il n'a pas.
# - **5 bases, une interface** : plus surprenant. Si toutes les pages forment une seule application livrée d'un bloc et incapable
#   de vivre sans les services, c'est elle qui les relie.
# - **Tout est séparé** : cinq quanta. Chaque domaine possède ses pages (on parle de *micro-frontends*), son code et ses données.
#
# Que faut-il compter comme « point commun » ? Un même hébergeur ? Un même réseau ? À la lettre, tout système n'aurait alors qu'un
# quantum. En pratique, on compte ce qui **peut changer ou saturer à cause d'un voisin** : base, bibliothèque métier, interface, et
# on *écrit* ce que l'on a laissé de côté. Le calcul est exact ; la liste des traits, elle, est un jugement.
#
# Le nombre de quanta s'effondre vite. Prenons huit services indépendants et ajoutons les partages que toute entreprise finit par
# accepter.

# %%
steps = c7.merging_steps()
fig, ax = plt.subplots(figsize=(10, 4.2))
values = [n for _, n in steps]
ax.bar(range(len(steps)), values, width=0.62, color=[GREEN] + [AMBER] * (len(steps) - 1))
for i, v in enumerate(values):
    ax.text(i, v + 0.15, v, ha="center", fontweight="bold")
ax.set_xticks(range(len(steps)), [t(f"c7_mer_{name or 'none'}") for name, _ in steps])
ax.set_ylim(0, 9)
ax.set_ylabel(t("c7_mer_y"))
ax.grid(axis="x", visible=False)
title(ax, t("c7_mer_title"), t("c7_mer_sub"))
fig.tight_layout()
plt.show()
for name, users in c7.SHARED.items():
    print(f"{t('c7_x_' + name):<24}", ", ".join(c7.part(u) for u in users))

# %% [markdown]
# **Lecture.** Le site commun et la base principale font tomber le nombre de quanta de 8 à 3. Un simple **fichier des taux**, partagé par
# deux services, suffit ensuite à souder les deux derniers groupes. La dernière ligne ne change rien : tout était déjà relié. Ces
# partages ont souvent été décidés séparément, chacun pour une bonne raison (« ne pas dupliquer »). L'exercice B4 cherche lequel il
# faut couper en premier.
#
# ## 5. Quand un appel soude deux quanta
#
# Revenons au système entièrement séparé. Pendant un achat, Commandes demande une page au Catalogue et un débit aux Paiements, et
# **attend** les réponses. Les billets et les reversements, eux, sont prévenus par message.

# %%
system = c7.split_with_calls()
fig, axes = plt.subplots(2, 1, figsize=(11.5, 9))
c7.draw_system(system, axes[0], t("c7_call_t0"), count_calls=False)
c7.draw_system(system, axes[1], t("c7_call_t1"))
fig.tight_layout(h_pad=2.5)
plt.show()

# %% [markdown]
# **Lecture.** *(Flèche rouge pleine : appel synchrone. Tirets : message.)* Le câblage promettait cinq quanta ; pendant un achat, il n'y en
# a que **trois**. Le groupe vert ne peut être ni plus disponible, ni plus rapide que son maillon le plus faible. Si chacun des trois
# services répond 99,5 % du temps, l'ensemble tombe à $0{,}995^3 \approx 98{,}5\ \%$ : sur une semaine de 168 heures, on passe de
# cinquante minutes de panne à deux heures et demie.
#
# Les deux couplages se répondent donc sans cesse : on sépare les bases (moins de statique), et il faut alors s'appeler pour obtenir les
# données (plus de dynamique). **On ne supprime pas le couplage, on choisit où il vit.**
#
# | | Avantages | Limites |
# |---|---|---|
# | Raisonner en quanta | englobe données et interface, se calcule, relie besoins et structure | la liste des liens est un jugement |
# | Compter les services | immédiat | confond découpage du code et indépendance |
# | Mesures de code (chapitre 6) | précises, automatiques | aveugles à la base et au réseau |
#
# **Quand s'en passer ?** Une application interne, une équipe, un seul jeu de besoins : il y a un quantum, et c'est très bien ainsi.
#
# **Perspectives.** Les outils de traçage reconstituent le graphe des appels réels, et la configuration de l'infrastructure décrit le
# câblage : le nombre de quanta peut devenir une fonction d'aptitude, qui échoue le jour où quelqu'un relie deux domaines par mégarde.
#
# > **À retenir.** Le quantum est la plus petite partie du système qui marche seule, avec ses pages, son code et ses données. C'est le
# > périmètre des caractéristiques. Tout point commun (base, bibliothèque, interface) réunit deux parties en un seul quantum, et un appel
# > dont on attend la réponse fait de même le temps d'un échange. Compter les services ne dit rien ; suivre les liens dit tout.
#
# **Suite :** [cours 2, des quanta au choix d'un style](07_lecture_2_from_quanta_to_style.ipynb).
