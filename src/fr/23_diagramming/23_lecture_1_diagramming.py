# %% [markdown]
# # Chapitre 23 - Cours : dessiner une architecture
#
# [English version](../../en/23_diagramming/23_lecture_1_diagramming.ipynb)
#
# Une architecture que personne ne comprend ne sera ni financée, ni construite correctement. Le schéma est
# souvent le seul document que tout le monde regarde vraiment. Il mérite donc le même soin que le code : un
# message, des conventions, une relecture.
#
# Plan :
# 1. Le même système, mal dessiné
# 2. Montrer où l'on se trouve : la cohérence de représentation
# 3. C4 : quatre niveaux de zoom sur Backbeat
# 4. UML et ArchiMate : à quoi servent-ils encore ?
# 5. Six règles de dessin
# 6. Des couches qui ont un sens
# 7. Ne pas tomber amoureux de son schéma
# 8. Le schéma comme code
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 23. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch23_diagramming as c23
from archkit.diagrams import Sequence
from archkit.plotting import set_style, title
set_style()

# %% [markdown]
# ## 1. Le même système, mal dessiné
#
# Backbeat en est à l'étape « festival » : cinq services de domaine, une base partagée, une grille en mémoire
# pour les sièges, des événements après l'achat. Voici le schéma accroché au mur. Regardez-le dix secondes et
# essayez de répondre : que se passe-t-il quand la banque est en panne ?

# %%
c23.draw_poor()

# %% [markdown]
# Impossible de répondre, et ce n'est pas votre faute. Le dessin a pourtant demandé du travail. Ses défauts :
#
# - **pas de titre** : on ne sait pas quelle question il traite ;
# - **des noms vides** : « Core », « Service 1 », « App » ne disent pas ce que fait la boîte ;
# - **des traits sans flèche** : qui appelle qui ?
# - **des épaisseurs et des tirets sans raison** : le lecteur cherche un sens qui n'existe pas ;
# - **des couleurs décoratives** : deux boîtes rouges ont-elles un point commun ?
# - **pas de légende**, et la banque n'apparaît même pas.
#
# Le danger n'est pas que l'on ne comprenne rien. C'est que **chacun comprenne autre chose** et reparte
# convaincu d'être d'accord. Un schéma ambigu est pire qu'une absence de schéma.
#
# ## 2. Montrer où l'on se trouve : la cohérence de représentation
#
# Un schéma unique ne peut pas tout montrer. On en fait donc plusieurs, et un nouveau problème apparaît : le
# lecteur se perd en passant de l'un à l'autre. La **cohérence de représentation** consiste à montrer le lien
# entre une partie et l'ensemble *avant* de changer de vue.

# %%
c23.draw_zoom()

# %% [markdown]
# > **Intuition.** Dans un plan de métro affiché en station, le point « vous êtes ici » vaut plus que tous les
# > détails. La deuxième image joue ce rôle : elle coûte une diapositive et évite une question sur deux.
#
# En pratique, trois habitudes suffisent : garder **le même nom** pour la même chose, garder autant que
# possible **la même disposition** d'une vue à l'autre, et garder **la même couleur** entre la partie surlignée et le cadre de son agrandissement
# (ici, l'ambre).
#
# ## 3. C4 : quatre niveaux de zoom sur Backbeat
#
# Le modèle **C4**, créé par Simon Brown, organise ces vues en quatre niveaux : *Context, Containers,
# Components, Code* (le livre dit *Class* pour le dernier). Chaque niveau est l'agrandissement d'une boîte du
# précédent, et chacun répond à une question différente.
#
# ### Niveau 1 : le contexte

# %%
c23.draw_context()

# %% [markdown]
# Une boîte pour nous, et tout ce avec quoi nous parlons. C'est le schéma à montrer à la direction, à un nouvel
# arrivant, à un juriste. Il révèle déjà un point important : **deux entreprises que nous ne maîtrisons pas** (la
# banque et l'envoi d'e-mails) participent à la vente.
#
# ### Niveau 2 : les conteneurs
#
# Attention au mot : un *conteneur* C4 n'est pas un conteneur Docker. C'est **une chose qui s'exécute ou qui
# stocke des données séparément** : une application, un service, une base, une file.

# %%
c23.draw_containers()

# %% [markdown]
# Nous pouvons enfin répondre à la question du début. Si la banque est en panne, *Commandes* ne peut plus
# encaisser : la vente s'arrête. En revanche, si *Billets* est en panne, les achats confirmés attendent dans la
# file (tirets) et la vente continue. **Le style du trait porte la réponse.**
#
# Ce schéma montre le parcours habituel. La file placée devant la banque pour absorber les pics (chapitre 22) se
# verrait tout de suite : le trait plein entre *Commandes* et *Banque* deviendrait un tiret qui passe par une file.
#
# C'est le niveau où développeurs et exploitants se retrouvent. Si vous ne deviez tenir à jour que deux schémas,
# prenez les deux premiers.
#
# ### Niveau 3 : les composants

# %%
c23.draw_components()

# %% [markdown]
# On ouvre une seule boîte, *Commandes*. Ses voisins directs restent visibles autour du cadre : c'est la
# cohérence de représentation à l'œuvre. Le catalogue a disparu, car aucun composant de *Commandes* ne lui parle
# dans ce modèle.
#
# Ces trois vues ne sont pas trois dessins indépendants. Elles sont **calculées à partir d'un seul modèle** : une
# liste d'éléments emboîtés, et une liste de relations entre les éléments les plus fins. Pour obtenir une vue, on
# « remonte » chaque relation jusqu'à la boîte visible la plus proche.

# %%
print([r for r in c23.RELATIONS if "bank" in r])
for name, view in (("context", c23.CONTEXT), ("containers", c23.CONTAINERS), ("components", c23.COMPONENTS)):
    print(f"{name:<11}", [r for r in c23.lift(view) if "bank" in r])

# %% [markdown]
# La même relation s'appelle `payment_client -> bank`, puis `orders -> bank`, puis `backbeat -> bank` selon le
# niveau. Deux vues ne peuvent donc pas se contredire.
#
# ### Niveau 4 : le code

# %%
c23.draw_code()

# %% [markdown]
# Ce niveau reprend le diagramme de classes d'UML. Il vieillit en quelques jours : on ne le dessine que pour
# expliquer **une idée** (ici, un contrat qui permet de tester sans la vraie banque), et l'on laisse les outils
# le générer le reste du temps.
#
# | Niveau | Question | Lecteur | Durée de vie | À maintenir ? |
# |---|---|---|---|---|
# | 1. Contexte | avec qui parlons-nous ? | tout le monde | des années | oui |
# | 2. Conteneurs | qu'est-ce qui tourne, où sont les données ? | développeurs, exploitants | des mois | oui |
# | 3. Composants | qu'y a-t-il dans cette boîte ? | l'équipe qui la modifie | des semaines | pour les boîtes délicates |
# | 4. Code | comment cette idée est-elle codée ? | celui qui code | des jours | non, à générer |
#
# **Limites de C4.** Il décrit bien une structure, mal un déroulement : il faut le compléter par des séquences.
# Il suppose un emboîtement propre ; un composant partagé entre plusieurs services s'y dessine mal. Enfin, ses
# boîtes standard deviennent vite monotones, d'où l'intérêt de couleurs choisies.
#
# ## 4. UML et ArchiMate : à quoi servent-ils encore ?
#
# **UML** est né dans les années 1990 de la fusion de plusieurs méthodes (Booch, Jacobson, Rumbaugh). Il
# voulait tout décrire ; il reste surtout deux dessins très utiles. Le diagramme de classes, vu à l'instant. Et
# le **diagramme de séquence**, imbattable pour montrer *l'ordre* des échanges et *qui attend qui*.

# %%
s = Sequence([t("c23_n_" + n) for n in ("web", "orders", "seating", "bank", "tickets")],
             title=t("c23_seq_title"), subtitle=t("c23_seq_sub"),
             kinds=["primary", "primary", "primary", "neutral", "primary"])
s.call(0, 1, t("c23_s_buy")).call(1, 2, t("c23_s_confirm")).reply(2, 1, t("c23_s_ok"))
s.call(1, 3, t("c23_s_charge")).reply(3, 1, t("c23_s_paid"))
s.send(1, 4, t("c23_s_event")).reply(1, 0, t("c23_s_done")).work(4, t("c23_s_ticket"))
s.show()

# %% [markdown]
# Le site répond « merci » *avant* que les billets soient prêts. Le schéma des conteneurs le laissait deviner ;
# la séquence le montre.
#
# **ArchiMate**, de The Open Group, change d'échelle : il relie le métier, les applications et la technique de
# toute une entreprise. Il intéresse Backbeat depuis son rachat par un grand groupe, qui doit cartographier des
# dizaines de systèmes. Voici l'idée, dessinée librement.

# %%
c23.draw_archimate()

# %% [markdown]
# Lu de bas en haut, il répond à la question d'une direction informatique : « si nous arrêtons le traitement de
# nuit, quel métier s'arrête ? » Réponse : le paiement des salles.
#
# | | C4 | UML | ArchiMate |
# |---|---|---|---|
# | Portée | un système | un système, jusqu'au code | une entreprise |
# | Point fort | simple, quelques règles | séquence et classes connues de tous | relie métier et technique |
# | Point faible | déroulements, vues d'entreprise | vaste, beaucoup de diagrammes peu utilisés | vocabulaire à apprendre |
# | À choisir si | on part de zéro | on explique un échange précis | on cartographie un parc d'applications |
# | À éviter si | un seul croquis suffit | on veut « tout modéliser » | l'équipe est petite, le système unique |
#
# **Autre option : votre propre notation.** Elle est légitime si elle est constante et si elle a une légende.
# Les auteurs du livre eux-mêmes empruntent un peu partout. Un standard d'entreprise aide à se comprendre, à
# condition d'accepter des exceptions quand il ne sait pas exprimer l'idée.
#
# ## 5. Six règles de dessin
#
# | Élément | Règle | Faute fréquente |
# |---|---|---|
# | **Titre** | dire la question ou le message, pas « Architecture v3 » | aucun titre |
# | **Traits** | épais, fléchés ; plein = synchrone, tirets = asynchrone | un trait simple pour tout |
# | **Formes** | une forme par nature (cylindre = données) | des formes variées « pour égayer » |
# | **Noms** | chaque élément porte un nom du métier | « Core », « Manager » |
# | **Couleur** | un sens par couleur, doublé d'un autre signe | un arc-en-ciel |
# | **Légende** | dès qu'un doute est possible | « c'est évident » |
#
# La règle « plein ou tirets » est l'une des rares conventions presque universelles : ne la détournez jamais.
#
# La règle sur la couleur mérite une expérience. Une part notable des hommes (environ 8 % dans les populations
# d'origine européenne) distingue mal le rouge et le vert. Le tableau de bord ci-dessous montre l'état de cinq
# services, tel que le voit la majorité, puis tel qu'une simulation de la **deutéranopie** (absence des cônes
# sensibles au vert) le restitue.

# %%
fig, axes = plt.subplots(2, 2, figsize=(12, 4.6))
for i, symbols in enumerate((False, True)):
    for j, seen in enumerate((lambda c: c, c23.deuteranopia)):
        c23.draw_status(axes[i, j], symbols, seen, t(f"c23_cb_{i}{j}"))
fig.tight_layout()
plt.show()

# %% [markdown]
# En haut à droite, les deux teintes deviennent deux bruns voisins : il faut les comparer pour deviner lesquels
# sont en panne. En bas, le signe suffit, avec ou sans couleur. C'est le principe des feux pour piétons :
# la couleur **et** la silhouette. Le même signe sauve aussi une impression en noir et blanc.
#
# ## 6. Des couches qui ont un sens
#
# Presque tous les outils proposent des calques. On s'en sert souvent pour décorer ; mieux vaut leur donner un
# **sens**. La couche de base porte la topologie, sans nom de produit. Les suivantes ajoutent, une à la fois,
# ce que l'on veut comparer à cette topologie.

# %%
c23.draw_layers()

# %% [markdown]
# La base du dessin n'a pas bougé d'un pixel. La deuxième couche s'adresse à ceux qui construisent. La troisième
# pose une question d'architecture : la transaction couvre *Commandes* et la base, mais **pas** la file. Que se
# passe-t-il si l'écriture réussit et que l'envoi échoue ? Un seul grand schéma aurait noyé cette question.
#
# Les autres fonctions à attendre d'un outil : une **bibliothèque de formes** (la même boîte pour le même type de
# service dans toute l'entreprise), des **points d'ancrage** pour que les traits suivent les boîtes, et un export
# dans des formats ouverts.
#
# ## 7. Ne pas tomber amoureux de son schéma
#
# Plus on a passé de temps sur un objet, plus on a du mal à le jeter, *même s'il est faux*. Les auteurs du
# livre appellent ce piège l'**attachement irrationnel à l'artefact**. Le remède : commencer par des dessins si
# rapides que les jeter ne coûte rien (tableau blanc, papier, tablette).
#
# Mettons l'idée en modèle. Une première conception contient 12 défauts. Chaque relecture repère chaque défaut
# restant avec 35 % de chances. L'auteur accepte de corriger avec une probabilité $e^{-h/4}$, où $h$ est le nombre
# d'heures déjà passées **sur ce fichier**. Trois façons de dépenser 16 heures :

# %%
fig, ax = plt.subplots(figsize=(8.4, 4.4))
left = {}
for strategy, (x, y) in {"tool": (9.0, 9.7), "sketch": (5.0, 1.0), "both": (10.6, 2.0)}.items():
    hours, flaws = c23.flaws_left(strategy, np.random.default_rng(5))
    left[strategy] = flaws[-1]
    ax.plot(hours, flaws, color=c23.STRATEGY_COLORS[strategy])
    ax.text(x, y, t("c23_att_" + strategy), color=c23.STRATEGY_COLORS[strategy], fontsize=9.5)
ax.set(xlabel=t("c23_att_x"), ylabel=t("c23_att_y"), ylim=(0, 12.8), xlim=(0, 16))
title(ax, t("c23_att_title"), t("c23_att_sub"))
fig.tight_layout()
plt.show()
print({t("c23_att_" + k): fmt(v, 1) for k, v in left.items()})

# %% [markdown]
# **Lecture.** Avec l'outil soigné dès le départ, la première version arrive au bout de 4 heures et la courbe
# s'aplatit vite, avec plus de la moitié des défauts encore en place : on défend le dessin au lieu de le corriger. Les croquis éliminent presque tout. La
# voie médiane (vert) obtient presque le même résultat **et** livre un beau schéma.
#
# **Ce que le modèle ignore.** Sa conclusion est contenue dans son hypothèse : nous avons *supposé* que
# l'attachement croît avec les heures. Il ne prouve donc pas l'antipattern, il en montre la conséquence : ce
# n'est pas le bel outil qui nuit, c'est **le moment où on le sort**. Il oublie aussi qu'un croquis illisible fait
# rater des défauts, et qu'à distance un tableau blanc virtuel est souvent plus pratique qu'une photo.
#
# ## 8. Le schéma comme code
#
# Dernière piste, en plein essor : décrire le schéma par du texte, versionné avec le code, et laisser un outil le
# dessiner (PlantUML, Mermaid, Structurizr pour C4). Notre modèle sait déjà produire du Mermaid :

# %%
print(c23.to_mermaid(c23.CONTEXT))

# %% [markdown]
# Du texte se compare et se relit, y compris par un programme. Voici nos règles de dessin transformées en
# relecteur automatique, appliqué au mauvais schéma, puis à la vue des conteneurs :

# %%
for name, spec in ((t("c23_rv_poor"), c23.POOR), (t("c23_rv_good"), c23.spec_of_view(c23.CONTAINERS, t("c23_cont_title")))):
    issues = c23.review(spec)
    print(t("c23_rv_head", name=name, n=len(issues)))
    for rule, detail in issues:
        print("  -", t("c23_rv_" + rule, x=detail))

# %% [markdown]
# Ce contrôle ne dit pas si le schéma est *bon*. Il dit s'il est *lisible*, ce qui est le minimum.
#
# | | Croquis | Outil de dessin | Schéma comme code |
# |---|---|---|---|
# | Coût de départ | nul | élevé | moyen |
# | Correction | on jette, on refait | on déplace tout à la main | une ligne |
# | Mise en page | libre | parfaite | décidée par l'outil, parfois médiocre |
# | Relecture, historique | non | difficile | comme du code |
# | À choisir pour | explorer | présenter, publier | les schémas qui doivent rester vrais |
#
# **Perspective.** Le vrai ennemi d'un schéma n'est pas la laideur, c'est l'oubli. Générer les vues depuis un
# modèle, puis comparer ce modèle au code, permet de détecter un schéma périmé (exercice B4). Il restera
# toujours une part humaine : décider **quoi ne pas montrer**.
#
# > **À retenir.** Un schéma répond à une question, qui est son titre. On montre l'ensemble avant la partie. C4
# > fournit quatre niveaux de zoom, dont les deux premiers suffisent souvent ; la séquence UML montre l'ordre et
# > l'attente ; ArchiMate parle à l'échelle de l'entreprise. Trait plein : synchrone ; tirets : asynchrone. La couleur
# > ne porte jamais seule une information. Et l'on commence par ce que l'on peut jeter sans regret.
#
# **Suite :** [exercices](23_exercises.ipynb), puis [chapitre 24, des équipes efficaces](../24_effective_teams/README.md).
