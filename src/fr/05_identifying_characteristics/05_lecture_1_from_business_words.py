# %% [markdown]
# # Chapitre 5 - Cours 1 : traduire les mots du métier
#
# [English version](../../en/05_identifying_characteristics/05_lecture_1_from_business_words.ipynb)
#
# Le [chapitre 4](../04_characteristics_defined/README.md) a défini les caractéristiques d'architecture. Reste
# le plus difficile : trouver lesquelles comptent **pour ce système-là**. Personne ne viendra dire à l'architecte
# « il nous faut de l'élasticité ». On lui dira « samedi, on ouvre la vente de Jazz à l'Île ». Ce cours apprend à
# entendre la première phrase dans la seconde.
#
# Plan :
# 1. Deux langues dans la même réunion
# 2. Trois endroits où chercher
# 3. Une phrase, plusieurs caractéristiques
# 4. Les caractéristiques composites, et le piège du sucre sans la farine
# 5. Ce que personne n'a écrit : les caractéristiques implicites
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 5. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch05_identifying as c5
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, GRAY, INK, SEQ
set_style()

# %% [markdown]
# ## 1. Deux langues dans la même réunion
#
# La directrice commerciale de Backbeat parle d'ouvertures, de confiance des salles, de concurrents. L'architecte
# parle de scalabilité, de tolérance aux pannes, d'interopérabilité. Les deux ont raison, et ils ne se
# comprennent pas. Si personne ne traduit, l'architecte construira ce qu'il **croit** avoir entendu.
#
# La traduction se fait en trois pas : une **question** qui lève l'ambiguïté, un **nom** de caractéristique, puis
# une **mesure** sur laquelle tout le monde peut dire oui ou non.

# %%
d = Diagram(13, 6.6, title=t("c5_chain_title"), subtitle=t("c5_chain_sub"))
xs, kinds = [1.65, 5.0, 8.2, 11.35], ["neutral", "blue", "primary", "accent"]
for col, x in enumerate(xs):
    d.text(x, 6.25, t(f"c5_chain_h{col}"), fontsize=10.5, fontweight="bold")
for row in range(4):
    boxes = [d.box(x, 5.2 - 1.45 * row, t(f"c5_chain_{row}{col}"), w=(2.9, 2.8, 2.4, 2.8)[col], h=1.05,
                   kind=kinds[col], bold=col == 2) for col, x in enumerate(xs)]
    for a, b in zip(boxes, boxes[1:]):
        d.arrow(a, b)
d.show()

# %% [markdown]
# La troisième ligne montre pourquoi la question est indispensable. « Aller plus vite que TicketSwing » pouvait
# vouloir dire deux choses sans rapport : des pages rapides (performance) ou des nouveautés livrées plus tôt
# (déployabilité). Un architecte qui saute la question a une chance sur deux d'optimiser le mauvais système.
#
# > **Intuition.** Un médecin n'inscrit pas « j'ai mal au ventre » dans la case diagnostic. Il interroge, il nomme,
# > puis il mesure. Le patient décrit des symptômes, pas des causes ; le métier décrit des envies, pas des
# > caractéristiques.
#
# ## 2. Trois endroits où chercher
#
# - **Les préoccupations du métier** : ce qui empêche les responsables de dormir. Elles donnent les priorités.
# - **Les exigences écrites** : nombres d'utilisateurs, délais, contraintes légales. Elles donnent les chiffres.
# - **La connaissance implicite du domaine** : ce que tout habitué sait et n'écrira pas, parce que cela lui paraît
#   évident.

# %%
d = Diagram(13, 5.4, title=t("c5_src_title"), subtitle=t("c5_src_sub"))
sources = [d.box(1.95, 4.5 - 1.75 * i, t(f"c5_src_{i}"), w=3.6, h=1.3, kind=k)
           for i, k in enumerate(["primary", "blue", "plum"])]
found = d.box(5.7, 2.75, t("c5_src_list"), w=2.2, h=1.2)
sieve = d.box(8.55, 2.75, t("c5_src_filter"), w=2.5, h=1.6, kind="accent")
final = d.box(11.6, 2.75, t("c5_src_out"), w=2.3, h=1.2, kind="dark", bold=True)
for s in sources:
    d.arrow(s, found, src="right", dst="left")
d.arrow(found, sieve)
d.arrow(sieve, final)
d.show()

# %% [markdown]
# Le filtre au centre reprend les trois critères du chapitre 4 : la qualité sort-elle du pur comportement métier ?
# Influence-t-elle la **structure** ? Est-elle **critique** pour la réussite ? Une réponse négative ne supprime pas
# le besoin. Elle dit seulement qu'il se traitera ailleurs que dans l'architecture (dans le code, dans l'interface).
#
# ## 3. Une phrase, plusieurs caractéristiques
#
# L'erreur la plus courante est d'associer un seul mot à une seule caractéristique : « rapide » donne
# « performance », « international » donne « traduction ». Voici plutôt notre lecture des six préoccupations de
# Backbeat. Elle est discutable, et c'est le but : **une grille affichée au mur se conteste ligne par ligne, une
# intuition non.**

# %%
m = c5.concern_matrix()
fig, ax = plt.subplots(figsize=(11.5, 4.6))
ax.imshow(m, cmap=SEQ, vmin=0, vmax=3.2, aspect="auto")
for (i, j), v in np.ndenumerate(m):
    if v:
        ax.scatter(j, i, s=110, facecolors=INK if v == 2 else "none", edgecolors=INK, lw=1.4)
ax.set_xticks(range(m.shape[1]), [c5.cname(c) for c in c5.CONCERN_CHARS], rotation=35, ha="right")
ax.set_yticks(range(m.shape[0]), [t(f"c5_con_{c}") for c in c5.CONCERNS])
ax.grid(False)
ax.tick_params(length=0)
ax.spines[:].set_visible(False)
title(ax, t("c5_con_title"), t("c5_con_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Par ligne : aucune préoccupation ne se réduit à une caractéristique. Par colonne : la sécurité, la
# scalabilité et la modularité reviennent dans trois lignes sans que personne ne les ait demandées. Quand une
# colonne se remplit toute seule, c'est souvent le signe d'un besoin **structurel**.
#
# | Façon de faire | Avantage | Inconvénient |
# |---|---|---|
# | Tableau de correspondance tout fait | rapide, rappelle les oublis | ignore votre contexte, donne l'illusion d'avoir compris |
# | Atelier avec le métier | révèle les vraies priorités, crée l'adhésion | prend du temps, dépend des présents |
# | Lecture seule du cahier des charges | peu coûteuse | rate tout ce qui n'est pas écrit |
#
# En pratique : le tableau pour **préparer** l'atelier, l'atelier pour **décider**.
#
# ## 4. Les caractéristiques composites
#
# « Il faut être agile. » Très bien : combien d'agilité avez-vous aujourd'hui ? Personne ne peut répondre, car
# l'agilité n'a pas d'unité. C'est une **caractéristique composite** : un mot commode pour un groupe de
# caractéristiques qui, elles, se mesurent.

# %%
d = Diagram(12, 5.4, title=t("c5_agi_title"), subtitle=t("c5_agi_sub"))
root = d.box(6, 4.6, t("c5_agi_root"), w=2.6, h=0.95, kind="ghost", ls="--", bold=True)
for i, name in enumerate(["modularity", "testability", "deployability"]):
    part = d.box(2.2 + 3.8 * i, 2.75, c5.cname(name), w=2.8, h=0.8, kind="primary", bold=True)
    unit = d.box(2.2 + 3.8 * i, 0.95, t(f"c5_agi_m{i}"), w=2.8, h=1.0, kind="accent")
    d.arrow(root, part, src="bottom", dst="top")
    d.arrow(part, unit)
d.show()

# %% [markdown]
# Le risque est de n'en traiter qu'un morceau, le plus facile. Le livre compare cela à un gâteau dont on aurait
# oublié la farine. Mesurons ce que coûte cet oubli.
#
# **L'histoire.** La directrice financière dit : « *Les salles doivent être payées avant 8 heures, sans faute.* »
# Le calcul des reversements tourne la nuit et dispose de 6 heures. L'architecte pressé entend « performance » et
# rend le calcul quatre fois plus rapide. Mais la phrase contenait aussi :
#
# - « avant 8 heures » : la machine et la base doivent être **disponibles** cette nuit-là ;
# - « sans faute » : après une panne, il faut **reprendre** au lieu de tout recommencer ;
# - « payées » : avec les **bons** montants, vérifiables ensuite ;
# - et l'an prochain, il y aura six fois plus de salles.
#
# Notre modèle (paramètres inventés) : le calcul traite 50 salles par heure ; il plante en moyenne 0,15 fois par
# heure, avec une demi-heure de réparation ; 6 % des nuits, la base est indisponible pendant 1 à 8 heures ; 5 % des
# nuits, des données fausses arrivent. Nous simulons 4 000 nuits pour chaque point.

# %%
venues = np.arange(100, 901, 100)
fig, ax = plt.subplots(figsize=(9.5, 4.8))
for (name, system), color in zip(c5.SETTLEMENTS.items(), (GRAY, BLUE, AMBER, GREEN)):
    share = [100 * c5.on_time_share(system, v, np.random.default_rng(5)) for v in venues]
    ax.plot(venues, share, color=color, marker="o", label=t(f"c5_set_{name}"))
    print(t(f"c5_set_{name}"), "|", " ".join(fmt(s, 0) for s in share))
ax.set_ylim(0, 104)
ax.set_xlabel(t("c5_set_x"))
ax.set_ylabel(t("c5_set_y") + " (%)")
ax.legend(loc="lower left", bbox_to_anchor=(0.0, 0.05))
title(ax, t("c5_set_title"), t("c5_set_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Aller quatre fois plus vite (bleu) aide beaucoup : sans cela, la version actuelle s'effondre dès
# 300 salles. Mais la courbe bleue ne dépasse jamais 93 % environ, **même avec très peu de salles** : aucune vitesse
# ne compense une base éteinte ou un montant faux. La reprise et la base de secours (ambre) relèvent le plafond ; seul
# le contrôle des montants (vert) le supprime. À 900 salles, tout le monde baisse : la croissance finit par consommer
# la marge, et il faudra revoir la vitesse.
#
# Le modèle nuance aussi le livre : ici, la performance *était* le premier problème à régler. L'erreur n'est pas de
# commencer par elle, c'est de s'arrêter à elle.
#
# > **Méthode.** Devant un mot flou (fiable, agile, robuste, moderne), demandez : « *comment saurons-nous que c'est
# > raté ?* » Chaque réponse différente désigne un ingrédient.
#
# ## 5. Ce que personne n'a écrit
#
# Le cahier des charges du prochain festival dit : « 30 000 billets, vente ouverte 10 jours ». Faisons la division
# que ferait un débutant, puis celle que ferait un habitué des concerts.

# %%
rates = c5.required_rates()
fig, ax = plt.subplots(figsize=(9.5, 3.6))
ax.barh(range(3), list(rates.values()), color=[GRAY, BLUE, AMBER], height=0.6)
ax.set_xscale("log")
ax.set_xlim(0.01, 200)
for i, v in enumerate(rates.values()):
    ax.text(v * 1.15, i, fmt(v, 2 if v < 1 else 0), va="center", fontweight="bold")
ax.set_xticks([0.01, 0.1, 1, 10, 100], [fmt(0.01, 2), fmt(0.1, 1), "1", "10", "100"])
ax.set_yticks(range(3), [t(f"c5_rate_{k}") for k in rates])
ax.invert_yaxis()
ax.grid(axis="y", visible=False)
ax.set_xlabel(t("c5_rate_x"))
title(ax, t("c5_rate_title"), t("c5_rate_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# Entre la première et la troisième barre, il y a un facteur **864**, et la phrase du cahier des charges est la même.
# Rien d'écrit n'est faux ; il manque ce que tout le monde sait : les amateurs se connectent à la seconde de
# l'ouverture. (Les 60 % en dix minutes sont notre hypothèse ; une vente passée donnerait la vraie valeur.)
#
# Une caractéristique est **explicite** quand un document la demande, **implicite** quand elle est nécessaire sans être
# écrite. La plupart des implicites se situent sous la ligne de flottaison.

# %%
c5.draw_iceberg()

# %% [markdown]
# Comment faire remonter les implicites ?
#
# - **Assister à une ouverture** avec l'équipe d'exploitation, ou au contrôle des billets à l'entrée d'un club ;
# - demander « **racontez-moi la pire journée** » plutôt que « quels sont vos besoins ? » ;
# - relire les incidents passés : chacun est une caractéristique implicite qui s'est rappelée à notre souvenir ;
# - vérifier une courte liste de rappel : disponibilité, sécurité, intégrité, observabilité, simplicité.
#
# **Limite.** Toutes les implicites ne deviennent pas des priorités. La sécurité est nécessaire partout, mais elle ne
# devient *structurelle* que si elle change la forme du système. Backbeat confie les numéros de carte à un prestataire
# de paiement : une bonne hygiène dans le code suffit alors. Si elle les stockait, il faudrait isoler ce module, son
# réseau et ses accès, et la sécurité entrerait dans l'architecture.
#
# **Perspectives.** L'analyse n'est pas un document que l'on termine. Le métier change (une ouverture à Montréal, un
# rachat), et la mesure des ouvertures réelles vient confirmer ou contredire les hypothèses. Le
# [chapitre 6](../06_measuring_and_governing/README.md) transforme ces mesures en contrôles permanents.
#
# > **À retenir.** Le métier parle de ses soucis, pas de caractéristiques : c'est à l'architecte de traduire, en
# > passant par une question et en finissant par une mesure. Une phrase cache presque toujours plusieurs
# > caractéristiques. Une composite se décompose jusqu'à trouver des nombres, et n'en traiter qu'un morceau laisse un
# > plafond que rien ne fera bouger. Les plus dangereuses sont celles que personne n'a écrites.
#
# **Suite :** [cours 2, scalabilité, élasticité et priorités](05_lecture_2_elasticity_and_priorities.ipynb).
