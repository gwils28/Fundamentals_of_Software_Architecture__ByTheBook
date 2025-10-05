# %% [markdown]
# # Chapitre 11 - Cours 2 : tenir les frontières, préparer la suite
#
# [English version](../../en/11_modular_monolith/11_lecture_2_boundaries_and_evolution.ipynb)
#
# Dessiner des modules prend une journée. Les garder séparés prend des années. Dans un seul programme, franchir une
# frontière ne demande qu'une ligne d'`import`, et rien ne se passe... tout de suite. Ce cours montre à quelle vitesse un
# monolithe modulaire se noue, comment l'empêcher avec quelques contrôles, et ce que l'on y gagne : des tests plus courts
# et une porte de sortie vers les services.
#
# Plan :
# 1. Une porte et des pièces privées
# 2. Quatre contrôles automatiques
# 3. Que se passe-t-il sans contrôle ?
# 4. Le premier bénéfice : tester moins
# 5. Le second bénéfice : pouvoir extraire un service
# 6. Risques, cloud, équipes
# 7. La fiche du style, et quand le choisir
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 11. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import backbeat, styles
from archkit import ch11_modular_monolith as c11
from archkit.plotting import set_style, title, GREEN, RED, BLUE
set_style()

# %% [markdown]
# ## 1. Une porte et des pièces privées
#
# Chaque module de Backbeat contient des pages, des règles, un stockage, et un fichier spécial : `api`, sa **porte
# publique**. Elle liste ce que les autres ont le droit de demander. Tout le reste est privé.

# %%
c11.draw_boundary()

# %% [markdown]
# **Lecture.** Commandes demande de tenir un siège par la porte de Placement. Rapports, lui, voudrait lire directement le
# stockage. Il obtiendrait bien ses chiffres, mais il dépendrait du format interne : le jour où Placement réorganise ses
# tables, les rapports cassent, et personne ne comprend pourquoi.
#
# La porte est un **contrat** : petite, stable, décrite dans les mots du métier (`hold(seat)`, pas `update_row`).
#
# ## 2. Quatre contrôles automatiques
#
# Le livre propose trois familles de contrôles, à écrire avec un outil (ArchUnit en Java, PyTestArch en Python...) ou à la
# main. Nous en ajoutons une quatrième.
#
# 1. **Tout fichier appartient à un module prévu.** Sinon, un dossier `utils` apparaît, puis avale tout.
# 2. **On n'entre que par la porte.** Aucun import vers un fichier privé d'un autre module.
# 3. **Seuls les liens prévus existent.** Commandes peut appeler Placement ; l'inverse n'a pas été décidé.
# 4. **Pas de boucle.** Si A dépend de B qui dépend de A, les deux modules n'en font plus qu'un.
#
# Ajoutons trois entorses au code propre, puis lançons les contrôles.

# %%
code = c11.with_import(c11.clean_code(), "reporting.rules", "seating.store")
code = c11.with_import(code, "orders.rules", "pricing.store")
code["utils.dates"] = "TODAY = 0\n"
known = {f: s for f, s in code.items() if c11.module_of(f) in backbeat.MODULES}


def show(items):
    return ", ".join(f"{a} -> {b}" for a, b in items) or t("c11_none")


print(t("c11_check_unknown", x=", ".join(c11.unknown_modules(code, backbeat.MODULES))))
print(t("c11_check_private", x=show(c11.private_access(known))))
print(t("c11_check_undeclared", x=show(c11.undeclared(known))))
print(t("c11_check_knot", x=", ".join(c11.knot(c11.module_graph(known))) or t("c11_none")))
c11.draw_matrix(known)

# %% [markdown]
# **Lecture.** Une ligne appelle, une colonne est appelée. Les 12 cases marquées d'un point ou d'un « ? » sont les liens
# prévus. La case rouge est un lien que personne n'a décidé (Rapports vers Placement). La case ambre est plus sournoise : le
# lien est prévu, mais il passe par la fenêtre. Les deux accès sont privés, un seul est aussi non prévu.
#
# Une alerte n'est pas une condamnation. Peut-être que Rapports a vraiment besoin de Placement : on ajoute alors le lien au
# plan, *en le décidant*. C'est toute la différence entre une architecture qui évolue et une architecture qui dérive.
#
# ## 3. Que se passe-t-il sans contrôle ?
#
# Voici le plan de départ. Tous les appels vont dans un sens, aucun ne revient.

# %%
plan = backbeat.graph()
c11.draw_graph(plan, [], t("c11_clean_title"), t("c11_clean_sub"))

# %% [markdown]
# Simulons la vie de l'équipe. Chaque mois, environ quatre fois, un développeur a besoin de quelque chose dans un autre
# module, tiré au hasard. Dans 30 % des cas, il est pressé et importe directement ce qu'il lui faut. Ces taux sont
# inventés. Regardons un tirage, après six mois.

# %%
_, _, eroded, extra = c11.erosion("none", np.random.default_rng(5), months=6)
c11.draw_graph(eroded, extra, t("c11_dirty_title", n=len(extra), k=len(c11.knot(eroded))), t("c11_dirty_sub"))

# %% [markdown]
# **Lecture.** Quatre raccourcis ont suffi pour nouer cinq modules. Regardez Tarifs, qui appelle désormais Commandes, qui
# l'appelait déjà : on ne peut plus comprendre, tester ou remplacer l'un sans l'autre. Ce qui fait mal n'est pas le
# *nombre* de raccourcis, mais leur **sens** : un seul lien vers l'arrière referme une boucle.
#
# Ce tirage n'a rien d'exceptionnel ; en voici 200, sur trois ans, avec trois politiques : aucun contrôle, une revue
# humaine chaque trimestre qui trouve la moitié des raccourcis, un contrôle automatique à chaque modification qui en
# arrête 95 %.

# %%
runs = {c: [c11.erosion(c, np.random.default_rng(s))[:2] for s in range(200)] for c in c11.CONTROL}
fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
for control, color in c11.CONTROL_COLOR.items():
    bad, knot = np.mean(runs[control], axis=0)
    axes[0].plot(bad, color=color)
    axes[1].plot(knot, color=color, label=t(f"c11_ctl_{control}"))
axes[1].legend(loc="center right", bbox_to_anchor=(1, 0.62))
axes[0].set_ylabel(t("c11_shortcuts"))
axes[1].set_ylabel(t("c11_knot_y"))
axes[1].set_ylim(0, 9.4)
for ax in axes:
    ax.set_xlabel(t("c11_month"))
title(axes[0], t("c11_ero_title"), t("c11_ero_sub"))
title(axes[1], t("c11_knot_title"), t("c11_knot_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, rien d'étonnant : le nombre de raccourcis découle directement de nos hypothèses. C'est la figure
# de droite qui apprend quelque chose. Sans contrôle, le nœud ne grandit pas doucement : il réunit en moyenne 5 modules
# sur 9 dès le sixième mois, et presque tous au bout d'un an et demi. Le système est devenu une **grosse boule de boue**
# avant que quiconque ne s'en plaigne.
#
# Deux nuances :
#
# - la revue trimestrielle fait bien mieux que rien : elle contient le nœud entre 3 et 5 modules, mais ne le défait pas ;
# - le contrôle automatique n'est pas magique : les quelques pour cent qui passent s'accumulent aussi (2 modules noués en
#   moyenne au bout de trois ans). **Automatiser et relire se complètent.**
#
# Le modèle ignore l'apprentissage de l'équipe, et suppose que les besoins sont tirés au hasard. En réalité, ils se
# concentrent sur les modules mal découpés.
#
# ## 4. Le premier bénéfice : tester moins
#
# On reproche au monolithe de devoir tout retester à chaque changement. Avec des frontières fiables, ce n'est plus vrai :
# si Rapports change, aucun autre module ne peut s'en apercevoir. Il suffit de retester le module modifié **et ceux
# qui dépendent de lui**, directement ou non.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.4), sharex=True)
shares = {}
for ax, g, color, key in ((axes[0], plan, GREEN, "clean"), (axes[1], eroded, RED, "dirty")):
    shares[key] = c11.tests_to_rerun(g)
    c11.bars(ax, shares[key], color=color)
    ax.set_xlim(0, 1)
    ax.set_xlabel(t("c11_tests_x"))
title(axes[0], t("c11_tests_title"), t("c11_tests_sub"))
fig.tight_layout()
plt.show()
print(t("c11_tests_print", a=fmt(np.mean(list(shares["clean"].values())), 0, pct=True),
        b=fmt(np.mean(list(shares["dirty"].values())), 0, pct=True)))

# %% [markdown]
# **Lecture.** Avec le plan, un changement demande de retester 41 % des modules en moyenne, et 11 % seulement pour Rapports,
# dont personne ne dépend. Après quatre raccourcis, on passe à 65 %. Une frontière n'est donc pas une question de
# propreté : elle se convertit en minutes d'attente.
#
# Remarquez aussi que Catalogue reste coûteux même dans le plan : beaucoup de modules dépendent de lui, directement ou
# non. Un module très utilisé doit changer rarement, ou garder une porte très stable.
#
# ## 5. Le second bénéfice : pouvoir extraire un service
#
# Un jour, un module devra peut-être vivre seul : parce qu'il doit absorber une charge que les autres n'ont pas, ou être
# livré à son rythme. Le chemin passe par des étapes utiles en elles-mêmes.

# %%
c11.draw_path()

# %% [markdown]
# Par quel module commencer ? Pour chacun, comptons les liens à transformer en appels réseau, et les raccourcis à
# supprimer avant tout le reste, dans la version après six mois.

# %%
cost = c11.extraction_cost(eroded, extra)
bad = {m: b for m, (_, b) in cost.items()}
calls = {m: a - b for m, (a, b) in cost.items()}
fig, ax = plt.subplots(figsize=(8.8, 4.8))
c11.bars(ax, calls, color=BLUE, label=t("c11_ext_calls"))
c11.bars(ax, bad, color=RED, label=t("c11_ext_bad"), left=list(calls.values()))
ax.set_xlabel(t("c11_ext_x"))
ax.legend(loc="lower right")
title(ax, t("c11_ext_title"), t("c11_ext_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Notifications n'a qu'un seul lien et aucun raccourci : c'est un excellent premier service, peu risqué, pour
# apprendre. Commandes a huit liens, dont un raccourci : l'extraire en premier serait la pire idée. Mais la facilité
# n'est que la moitié de la question. L'autre moitié est le **bénéfice** : à l'ouverture d'un festival, c'est Placement qui
# souffre, et c'est lui que l'on aura un jour intérêt à isoler (chapitre 16).
#
# Beaucoup d'équipes découvrent en route qu'elles peuvent s'arrêter à la troisième étape.
#
# ## 6. Risques, cloud, équipes
#
# **Quand le bloc devient-il trop gros ?** Il n'y a pas de seuil, mais des symptômes : les changements prennent trop de
# temps ; modifier un endroit en casse un autre ; les équipes se gênent ; le démarrage devient long. Les deux autres
# risques majeurs sont l'excès de **réutilisation** (tout le monde dépend d'un même fichier commun) et l'excès de
# **communication** entre modules, qui révèle souvent un mauvais découpage des domaines.
#
# **Cloud.** On peut y installer ce style et utiliser des services gérés (fichiers, base, messagerie). Mais un bloc unique
# profite peu de l'approvisionnement à la demande : pour tenir le pic sur Placement, il faut dupliquer les neuf modules.
#
# **Équipes** (types de *Team Topologies*) :
#
# | Type d'équipe | Avec un monolithe modulaire |
# |---|---|
# | Alignée sur un flux | idéal : une équipe mixte possède un ou plusieurs modules, de l'écran à la table |
# | Facilitatrice | peut ajouter un module d'essai sans gêner les autres |
# | Sous-système compliqué | un module difficile (plan de salle, tarification) lui revient naturellement |
# | Plateforme | outils communs de construction, de contrôle et de livraison |
#
# À l'inverse, des équipes par technique (écrans, serveur, données) s'accordent mal avec ce style : chaque demande les
# mobilise toutes.
#
# ## 7. La fiche du style, et quand le choisir

# %%
styles.scorecard("modular_monolith", compare="service_based")

# %% [markdown]
# **Comment lire ces notes.** Les cercles bleus montrent les services de domaine du chapitre 14, l'étape suivante
# possible.
#
# - **Simplicité 5/5, coût minimal** : un seul programme, pas de réseau entre les modules.
# - **Modularité, maintenabilité, testabilité, déployabilité, évolutivité 2/5** : mieux que les couches presque partout, sans
#   changer d'échelle, car on livre toujours un bloc. Le livre cite la modularité parmi les forces du style tout en lui
#   donnant 2 : c'est une force *pour un monolithe*, pas face à des services séparés.
# - **Scalabilité, élasticité, tolérance aux pannes 1/5** : un seul quantum. Une fuite de mémoire dans Rapports arrête la
#   vente. Les frontières entre modules sont dans le code ; à l'exécution, elles n'existent pas.
#
# Comparez avec les cercles : l'essentiel du gain opérationnel vient du passage à plusieurs unités déployées, et il se
# paie en simplicité et en coût.
#
# | Choisir le monolithe modulaire si | Chercher ailleurs si |
# |---|---|
# | budget et délai serrés, mais un système appelé à grandir | forte élasticité ou tolérance aux pannes exigée |
# | équipes organisées par domaine, ou pratique du DDD | équipes organisées par technique |
# | la plupart des changements viennent du métier | changements surtout techniques : les couches conviennent mieux |
# | on hésite entre plusieurs styles distribués | des modules doivent se livrer à des rythmes très différents |
#
# **Perspectives.** Ce style a gagné en popularité avec la conception pilotée par le domaine. Il répond à un regret
# fréquent : avoir commencé par des microservices, avec des frontières mal comprises et désormais figées par le réseau.
# Dans un monolithe, déplacer une frontière est une réorganisation de fichiers ; entre services, c'est un projet.
# **Il vaut mieux apprendre ses frontières là où l'erreur coûte le moins cher.**
#
# > **À retenir.** Des frontières non vérifiées ne tiennent pas : quelques raccourcis dans le mauvais sens suffisent à nouer
# > les modules. Quatre contrôles simples les protègent, et une relecture humaine les complète. Le gain se mesure : moins
# > de tests à relancer, une extraction possible. Mais à l'exécution, un monolithe modulaire reste un seul bloc, qui
# > monte en charge et tombe d'un coup.
#
# **Suite :** [exercices](11_exercises.ipynb), puis [chapitre 12, l'architecture en pipeline](../12_pipeline/README.md).
