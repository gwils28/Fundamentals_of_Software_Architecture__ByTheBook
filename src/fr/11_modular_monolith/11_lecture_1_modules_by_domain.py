# %% [markdown]
# # Chapitre 11 - Cours 1 : ranger le code par domaine
#
# [English version](../../en/11_modular_monolith/11_lecture_1_modules_by_domain.ipynb)
#
# Backbeat a grandi : 18 développeurs, 150 salles. L'application en couches du chapitre 10 fonctionne encore, mais
# chaque demande du métier traverse tous les étages et trois équipes se marchent sur les pieds. Faut-il tout découper
# en services ? Il existe une étape plus simple : garder **un seul bloc** et le ranger **par domaine**. C'est le
# **monolithe modulaire**.
#
# Plan :
# 1. Du rangement par couche au rangement par module
# 2. Quel rangement pour quels changements ?
# 3. Deux structures : un dépôt ou des paquets
# 4. Faire parler les modules : pair à pair ou médiateur
# 5. Et les données ?
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 11. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch11_modular_monolith as c11
from archkit.diagrams import Sequence
from archkit.plotting import set_style, title, BLUE, GREEN, AMBER, INK2
set_style()

# %% [markdown]
# ## 1. Du rangement par couche au rangement par module
#
# Prenons neuf fichiers de Backbeat et rangeons-les de deux façons. Aucun fichier ne change : seuls les dossiers
# bougent.

# %%
c11.draw_two_foldings()

# %% [markdown]
# **Lecture.** Les couleurs indiquent la nature technique, le gras tout ce qui concerne les commandes. À gauche, les
# commandes sont dispersées dans trois dossiers. À droite, elles tiennent dans un seul.
#
# La différence se lit dans les noms. En couches, on écrit `backbeat.pages.orders` : la technique d'abord. En modules, on
# écrit `backbeat.orders.pages` : **le domaine d'abord**. Les couches n'ont pas disparu, elles sont passées à
# l'intérieur de chaque module.
#
# Trois mots à fixer :
#
# - **monolithe** : tout est livré ensemble, en une seule unité ;
# - **module** : un domaine ou un sous-domaine (Commandes, Placement), qui contient un ou plusieurs composants ;
# - **modulaire** : les modules ont des frontières que l'on fait respecter. Sans elles, il ne reste que des dossiers.
#
# > **Intuition.** Une maison en colocation. En couches, on range par type d'objet : tous les livres au salon, tous
# > les vêtements dans un placard commun. En modules, chacun a sa chambre avec ses livres et ses vêtements. C'est toujours
# > une seule maison, avec une seule porte d'entrée et une seule chaudière.
#
# ## 2. Quel rangement pour quels changements ?
#
# Comptons les dossiers principaux à ouvrir pour un changement. Backbeat a 4 couches ou 9 modules, selon le rangement.
#
# - Un changement **métier** (« ajouter un motif d'annulation ») traverse les 4 couches. En modules, il en touche un seul,
#   ou deux dans un cas sur cinq (hypothèse).
# - Un changement **technique** (« changer d'outil d'affichage ») touche 1 couche, mais les 9 modules.
#
# Le résultat dépend donc de la proportion des deux.

# %%
share = np.linspace(0, 1, 201)
layered, modular = c11.folders_touched(share)
flip = share[np.argmax(modular < layered)]
fig, ax = plt.subplots(figsize=(8.4, 4.4))
ax.plot(share, layered, color=BLUE)
ax.plot(share, modular, color=GREEN)
ax.axvline(flip, color=INK2, lw=1, ls="--")
ax.text(0.25, 1.1, t("c11_fold_layer"), color=BLUE, fontsize=10)
ax.text(0.24, 7.6, t("c11_fold_module"), color=GREEN, fontsize=10)
ax.set_ylim(0, 9.5)
ax.set_xlabel(t("c11_fold_x"))
ax.set_ylabel(t("c11_fold_y"))
title(ax, t("c11_fold_title"), t("c11_fold_sub"))
fig.tight_layout()
plt.show()
print(t("c11_fold_print", w=fmt(flip, 0, pct=True)))

# %% [markdown]
# **Lecture.** Le rangement par module ne gagne pas toujours. Avec ces hypothèses, il faut environ trois quarts de
# changements métier pour qu'il l'emporte. C'est le cas de la plupart des entreprises en activité, pas d'un projet dont
# l'essentiel consiste à remplacer sans cesse l'interface ou la base de données. Dans ce cas-là, le livre recommande de rester
# en couches.
#
# Le modèle compte des dossiers, pas des heures. Il oublie aussi qu'un même changement technique peut être préparé une
# fois puis appliqué neuf fois. Retenez la forme, pas le chiffre.
#
# ## 3. Deux structures : un dépôt ou des paquets
#
# On peut construire ce style de deux manières.

# %%
c11.draw_structures()

# %% [markdown]
# - **Structure monolithique** : un seul dépôt, un dossier par module. Très simple à lire, à tester, à livrer.
# - **Structure modulaire** : chaque module est un **paquet** autonome (un JAR en Java, une DLL en .NET, un paquet Python),
#   parfois dans son propre dépôt. On les assemble au moment de livrer.
#
# Dans les deux cas, **une seule unité est déployée**. Ce qui change est la solidité des murs. Vérifions-le vraiment :
# nous écrivons les fichiers sur le disque, puis un nouvel interpréteur Python importe un module. En structure
# monolithique, tout le code est visible. En structure modulaire, seules les dépendances **déclarées** sont installées.

# %%
code = c11.clean_code()
cases = [("clean", "orders", code),
         ("undeclared", "seating", c11.with_import(code, "seating.rules", "orders.store")),
         ("private", "orders", c11.with_import(code, "orders.rules", "seating.store"))]
for case, module, sources in cases:
    for structure in ("monolithic", "modular"):
        out = c11.build(module, sources, structure)
        result = t("c11_build_ok") if out == "ok" else t("c11_build_ko", m=out)
        print(t("c11_build_row", what=t(f"c11_case_{case}"), structure=t(f"c11_{structure}"), result=result))

# %% [markdown]
# **Lecture.** Le deuxième cas montre l'intérêt des paquets : Placement n'a pas le droit d'utiliser Commandes, et le code
# ne s'exécute même pas. En structure monolithique, la même faute passe inaperçue.
#
# Le troisième cas montre leur limite, que l'on oublie souvent. Commandes a bien le droit d'utiliser Placement, mais elle
# passe par un fichier **privé**. Un paquet Python ne cache pas son intérieur : la faute passe dans les deux structures.
# Certains outils ferment cette porte (le système de modules de Java, par exemple). Ailleurs, il faut un contrôle écrit
# par l'équipe : c'est le sujet du cours 2.
#
# | | Structure monolithique | Structure modulaire |
# |---|---|---|
# | Mise en place | immédiate | un paquet, une version et une construction par module |
# | Frontières | reposent sur la discipline ou un contrôle | en partie garanties par la construction |
# | Tentation de tout réutiliser | forte | plus faible |
# | Modules très liés | confortable | pénible : paquets partagés, versions à accorder (« DLL Hell », « JAR Hell ») |
# | À choisir si | peu d'équipes, modules qui se parlent | plusieurs équipes, modules bien indépendants |
#
# ## 4. Faire parler les modules : pair à pair ou médiateur
#
# L'idéal serait que les modules s'ignorent. En pratique, un achat a besoin du plan de salle, du prix, du paiement et des
# billets. Deux façons de faire.

# %%
c11.draw_communication()

# %% [markdown]
# - **De pair à pair** : un module appelle directement les autres. C'est le plus simple, et un appel dans le même
#   programme coûte presque rien. Cette facilité est aussi le danger : chacun finit par appeler tout le monde.
# - **Avec un médiateur** : un composant reçoit la demande et appelle chaque module à son tour. Les modules ne se
#   connaissent plus.
#
# Voici un achat mené par le médiateur (le calcul du prix et l'e-mail de confirmation sont omis).

# %%
s = Sequence([t("customer"), t("c11_hub_line"), t("bb_seating"), t("bb_payments"), t("bb_tickets")],
             title=t("c11_seq_title"), subtitle=t("c11_seq_sub"), width=12,
             kinds=["neutral", "accent", "primary", "primary", "primary"])
s.call(0, 1, t("c11_seq_buy")).call(1, 2, t("c11_seq_hold")).reply(2, 1, t("c11_seq_ok"))
s.call(1, 3, t("c11_seq_pay")).reply(3, 1, t("c11_seq_paid"))
s.call(1, 4, t("c11_seq_issue")).reply(4, 1, t("c11_seq_done")).reply(1, 0, t("c11_seq_done"))
s.show()

# %% [markdown]
# Le médiateur supprime-t-il le couplage ? Comptons, pour chaque module, combien d'autres il doit connaître.

# %%
graph = c11.module_graph(code)
peer = {"mediator": 0, **{m: graph.out_degree(m) for m in graph}}
hub = {"mediator": len(graph), **{m: 0 for m in graph}}
fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharex=True)
for ax, values, key in ((axes[0], peer, "peer"), (axes[1], hub, "mediator")):
    c11.bars(ax, values, color=[AMBER] + [GREEN] * len(graph))
    ax.set_xlabel(t("c11_coupling_x"))
    title(ax, t(f"c11_{key}"), t(f"c11_{key}_sub"))
fig.suptitle(t("c11_coupling_title"), x=0.01, ha="left", fontsize=13)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** De pair à pair, il y a 12 liens, dont 5 partent de Commandes. Avec un médiateur pour tout, il n'en reste que
# 9, et aucun module n'en connaît un autre. Mais les 9 partent du **même endroit**. Le savoir « comment se déroule un
# achat » n'a pas disparu : il a déménagé.
#
# | | Pair à pair | Médiateur |
# |---|---|---|
# | Lire le code d'un module | il faut connaître ses voisins | il se lit seul |
# | Comprendre un parcours complet | suivre les appels de module en module | **tout est au même endroit** |
# | Remplacer un module | corriger chaque appelant | corriger le médiateur |
# | Risque principal | la pelote de dépendances | un médiateur qui absorbe toutes les règles |
# | À choisir si | peu de liens, simples et stables | parcours à plusieurs étapes, modules à garder indépendants |
#
# Les deux se combinent : un médiateur pour l'achat, des appels directs pour une simple lecture du catalogue. Et un
# médiateur par **parcours** vaut mieux qu'un médiateur unique qui saurait tout. Une troisième voie existe, publier des
# événements dans le programme ; les modules réagissent sans être appelés. Le chapitre 15 développera cette idée.
#
# ## 5. Et les données ?

# %%
c11.draw_data()

# %% [markdown]
# - **Schéma partagé** : le plus courant. Peu d'appels entre modules, puisque chacun lit ce qu'il veut. C'est justement le
#   piège : deux modules qui lisent la même table sont couplés, sans qu'aucun `import` ne le montre.
# - **Un schéma par module** : même serveur, mais chaque module possède ses tables et les autres passent par sa porte.
#   On garde une seule base à sauvegarder. C'est un très bon compromis pour ce style.
# - **Une base par module** : l'indépendance maximale. On perd la transaction qui couvre tout l'achat et les requêtes qui
#   croisent les domaines. Justifié si un module a des besoins très particuliers.
#
# > **À retenir.** Un monolithe modulaire, c'est un seul bloc livré et des dossiers rangés par domaine, avec des frontières
# > tenues. Il l'emporte quand la plupart des changements viennent du métier. Des paquets séparés empêchent les liens non
# > prévus, pas les accès privés. Un médiateur ne supprime pas le couplage, il le regroupe. Et la frontière la plus
# > souvent oubliée passe au milieu des tables.
#
# **Suite :** [cours 2, tenir les frontières et préparer la suite](11_lecture_2_boundaries_and_evolution.ipynb).
