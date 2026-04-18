# %% [markdown]
# # Chapitre 26 - Exercices
#
# [English version](../../en/26_architectural_intersections/26_exercises.ipynb)
#
# La partie A répond aux questions de discussion du livre (reformulées). La partie B propose des exercices
# originaux sur Backbeat : **énoncé, rappels, solution, vérification, à retenir**.
#
# | Exercice | Sujet | Intersection |
# |---|---|---|
# | A1 à A6 | Questions du livre | toutes |
# | B1 | Qui devrait se parler ? | équipes |
# | B2 | Écrire un test de structure | implémentation |
# | B3 | Doubler la mémoire suffit-il ? | implémentation, infrastructure |
# | B4 | Le bus du groupe dans la vente | intégration, entreprise |
# | B5 | La revue d'alignement | toutes |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import ast
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch26_intersections as c26
from archkit.metrics import cycles, imports_graph
from archkit.plotting import set_style, title
from archkit.sim import downtime_minutes
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Comment s'assurer que l'implémentation reste alignée avec l'architecture ?**
#
# Trois moyens complémentaires. **Expliquer** les objectifs, les composants et les contraintes, avec leurs raisons. **Collaborer** : l'architecte
# participe aux revues et aux choix techniques qui touchent un objectif. **Automatiser** : tests de structure (imports, cycles), fonctions d'aptitude pour les caractéristiques opérationnelles.
# Les deux premiers évitent les erreurs, le troisième les attrape.
#
# **A2. Pourquoi l'infrastructure doit-elle s'accorder à l'architecture ? Donnez un exemple de désalignement.**
#
# Parce que les caractéristiques opérationnelles naissent des deux ensemble : un style *permet* l'élasticité, les machines la *réalisent*. Exemple : des microservices prévus pour les pics, sur des
# machines commandées par formulaire et livrées en deux jours. Autre exemple : deux copies d'un service, pour la disponibilité, placées par hasard sur la même machine physique.
#
# **A3. Donnez un exemple d'équipes mal alignées avec l'architecture.**
#
# Cinq services de domaine, mais une équipe interface, une équipe serveur et une équipe base de données. Chaque fonctionnalité réunit trois équipes et chaque service a trois propriétaires, donc aucun. L'inverse existe :
# des équipes par domaine sur une architecture en couches, qui modifient les mêmes fichiers et se gênent à chaque livraison.
#
# **A4. Pourquoi l'intégration des systèmes compte-t-elle ? Donnez un exemple.**
#
# Parce qu'un appel transmet aussi les défauts du voisin : lenteur, pannes, changements de contrat. Exemple : l'achat qui attend le système de fidélité et finit par bloquer la consultation du programme (cours 2). Le désalignement vient ici d'un
# appel synchrone entre deux systèmes dont la disponibilité et la charge ne sont pas comparables.
#
# **A5. Qu'appelle-t-on isomorphisme entre domaine et architecture ?**
#
# La correspondance de forme entre le problème et la solution. Un domaine fait d'étapes successives s'accorde au pipeline ; un produit à options, au micronoyau ; des événements indépendants, à une architecture pilotée par les événements. Cela vaut aussi pour
# la situation de l'entreprise : budget serré et style coûteux ne vont pas ensemble.
#
# **A6. Donnez un exemple de désalignement avec l'entreprise.**
#
# L'équipe Placement écrit un service dans un troisième langage alors que le groupe en autorise deux. Techniquement, c'est brillant. Mais aucune autre équipe ne peut l'astreindre la nuit, les outils de sécurité ne le lisent pas, et le service est réécrit un
# an plus tard. La bonne démarche : demander une exception motivée et datée, ou convaincre le groupe d'élargir sa règle.

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - Qui devrait se parler ?
#
# **Énoncé.** Les neuf modules de Backbeat appartiennent à cinq équipes. Voici les paires d'équipes qui se parlent chaque semaine : Catalogue-Commandes, Commandes-Billets, Commandes-Reversements, Catalogue-Billets. Calculez la **congruence** : parmi les paires dont le code
# dépend l'un de l'autre, combien se parlent ? Que proposez-vous ?
#
# **Rappels.** Une dépendance entre modules de deux équipes crée un besoin de conversation.

# %%
needed = c26.needed_talks()
fig, ax = plt.subplots(figsize=(7.4, 5.6))
c26.draw_congruence(needed, c26.TALKS, ax)
title(ax, t("c26_cg_title"), t("c26_cg_sub"))
fig.tight_layout()
plt.show()
print(t("c26_cg_row", x=fmt(c26.congruence(needed, c26.TALKS), 0, pct=True)))

# %% [markdown]
# **Solution.** Cinq paires en ont besoin, trois se parlent : 60 %. Les deux silences concernent **Placement**, dont Commandes dépend et qui dépend de Catalogue. C'est là que se préparent les mauvaises surprises : un format change, personne ne prévient.
#
# Deux remèdes, au choix. *Faire parler* : un contrat testé et un rendez-vous régulier. *Supprimer le besoin* : réduire la dépendance. La conversation Catalogue-Billets, sans dépendance, n'est pas une erreur : elle a peut-être une raison que le code ignore.
#
# **Vérification.** Avec les conversations Commandes-Placement et Catalogue-Placement en plus, on obtient $5/5 = 100\,\%$.
#
# > **À retenir.** Comparez deux cartes : celle des imports et celle des conversations. Les écarts annoncent les incidents.
#
# ### Exercice B2 - Écrire un test de structure
#
# **Énoncé.** Sans utiliser la boîte à outils, écrivez une fonction qui lit des fichiers source et renvoie la liste des imports interdits. Appliquez-la au code actuel et au code gouverné de Backbeat.
#
# **Rappels.** Le module `ast` de Python transforme un texte en arbre. Un `import x` y devient un nœud `ast.Import`.

# %%
def forbidden_imports(sources, allowed):
    """Pairs (module, imported module) found in the sources and absent from ``allowed``."""
    found = set()
    for module, text in sources.items():
        for node in ast.walk(ast.parse(text)):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else []
            if isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            found |= {(module, name) for name in names if name in sources}
    return sorted(found - set(allowed))


for sources in (c26.service_sources(c26.SHORTCUTS), c26.service_sources()):
    problems = forbidden_imports(sources, c26.ALLOWED)
    for a, b in problems:
        print(t("c26_x_rule", a=t("c26_s_" + a), b=t("c26_s_" + b)))
    for loop in cycles(imports_graph(sources)):
        print(t("c26_x_cycle", c=", ".join(t("c26_s_" + s) for s in loop)))
    if not problems:
        print(t("c26_x_clean"))
    assert problems == c26.forbidden(sources)

# %% [markdown]
# **Solution.** Quatre imports interdits et un cycle de cinq composants dans le premier cas, rien dans le second. En pratique, on place l'appel dans la suite de tests : la construction échoue dès qu'un raccourci apparaît, avec le nom du fichier.
#
# **Vérification.** L'instruction `assert` compare notre résultat à celui de la boîte à outils. Et surtout : ce test **échoue** sur le mauvais code. Un test de structure que l'on n'a jamais vu échouer ne prouve rien.
#
# > **À retenir.** Quinze lignes suffisent pour protéger un schéma. Le plus long est de se mettre d'accord sur la liste autorisée.
#
# ### Exercice B3 - Doubler la mémoire suffit-il ?
#
# **Énoncé.** Après la panne du cours 1, quelqu'un propose des instances plus grosses : 4, 8 ou 16 Go au lieu de 2. Chaque panier pèse 20 ko, le programme seul occupe 0,5 Go, et chaque instance sert 2 000 acheteurs. Combien d'acheteurs peut-on accueillir ? Est-ce une solution pour
# le festival, où l'on attend 300 000 acheteurs ?
#
# **Rappels.** Mémoire $= 0{,}5 + 20 \times 10^{-6} \times N$ (en Go).

# %%
for memory in (2, 4, 8, 16):
    top = c26.max_buyers(memory)
    print(t("c26_x_mem", gb=memory, n=fmt(top, 0), i=fmt(np.ceil(top / 2000), 0)))

# %% [markdown]
# **Solution.** Il faudrait 6,5 Go pour 300 000 acheteurs : avec 8 Go, cela passe (375 000). Mais il y aurait 150 instances, chacune avec la même copie de 6 Go, soit 900 Go pour ranger 6 Go de données. Le cache réparti en demande 12, avec deux copies, plus le programme.
#
# Agrandir est pourtant une **bonne réponse provisoire** : une ligne de configuration, tout de suite. Il faut seulement savoir que l'on repousse la limite sans la supprimer, et l'écrire.
#
# **Vérification.** $20 \times 10^{-6} \times 300\,000 = 6$ Go de paniers, et $150 \times 6 = 900$ Go.
#
# > **À retenir.** Demandez toujours : « cette ressource grandit-elle avec la charge *totale*, ou avec la charge *par instance* ? » Dans le premier cas, ajouter des instances n'aide pas.
#
# ### Exercice B4 - Le bus du groupe dans la vente
#
# **Énoncé.** Le groupe impose son bus d'entreprise. La vente seule est disponible à 99,95 %, le bus à 99,9 %, le système de fidélité à 99,5 %. Comparez un appel en chaîne pendant l'achat et un message gardé chez nous, transmis plus tard. Que répondez-vous au groupe ?
#
# **Rappels.** Les disponibilités d'une chaîne d'appels se multiplient. 1 % d'arrêt représente 87,6 heures par an.

# %%
own, bus, loyalty = 0.9995, 0.999, 0.995
for name, p in (("own", own), ("sync", c26.chain_through_bus(own, bus, loyalty, buffered=False)),
                ("msg", c26.chain_through_bus(own, bus, loyalty, buffered=True))):
    print(t("c26_x_bus", name=t("c26_x_bus_" + name), p=fmt(p, 2, pct=True), h=fmt(downtime_minutes(p) / 60, 1)))

# %% [markdown]
# **Solution.** L'appel en chaîne fait passer l'arrêt de 4,4 à 56,9 heures par an : treize fois plus, pour des points de fidélité. Le message gardé chez nous laisse la vente intacte.
#
# **Réponse au groupe** : « Nous utilisons votre bus, mais jamais *pendant* l'achat. La vente écrit l'événement chez elle, un processus le transmet au bus. Les points arrivent en général en quelques secondes. » La norme est respectée, le quantum de la vente aussi. C'est une négociation du chapitre 25 : l'intérêt du groupe
# est de recevoir l'information, pas de la recevoir de façon synchrone.
#
# **Vérification.** $0{,}9995 \times 0{,}999 \times 0{,}995 \approx 0{,}9935$. Limite du calcul : la version à message suppose que l'événement est écrit dans la même transaction que la vente (*outbox*), sinon il peut se perdre.
#
# > **À retenir.** Respecter une norme et s'y coupler sont deux choses différentes.
#
# ### Exercice B5 - La revue d'alignement
#
# **Énoncé.** Rassemblez les contrôles du chapitre dans un tableau unique, avec une mesure et une limite par ligne. Quelle intersection traitez-vous en premier ? Lesquelles manquent ?
#
# **Rappels.** Un bon contrôle se calcule sans opinion. La limite, elle, est une décision.

# %%
c26.draw_review(c26.review(np.random.default_rng(5)))

# %% [markdown]
# **Solution.** Une seule ligne est verte : la limite de temps de l'appel au partenaire. Pour l'ordre, croisez l'impact et l'urgence (chapitre 22). Les 53 % de requêtes refusées à l'ouverture passent en premier : l'effet est immédiat, le remède (préparer les machines) simple, et la date connue. Ensuite les données
# exportées hors de la région, qui sont un risque juridique. Puis les imports : rien ne casse aujourd'hui, mais tout ralentit.
#
# **Il manque** le métier, les pratiques de livraison et l'IA. Les pratiques se mesurent (temps avant production). L'IA se mesure par ses évaluations, si l'on en a. Le métier ne se calcule pas : il se *discute*, deux fois par an, avec la direction.
#
# **Vérification.** Changez une donnée (par exemple `boot=20`) et regardez la ligne bouger. Un tableau qui ne change jamais n'est pas branché sur la réalité.
#
# > **À retenir.** L'alignement n'est pas un état, c'est une habitude : peu de contrôles, calculés souvent, regardés ensemble.
#
# **Retour aux cours :** [cours 1](26_lecture_1_technical_alignment.ipynb), [cours 2](26_lecture_2_organisation_and_business.ipynb).
