# %% [markdown]
# # Chapitre 21 - Exercices
#
# [English version](../../en/21_architectural_decisions/21_exercises.ipynb)
#
# La partie A répond aux questions de discussion que le livre pose pour ce chapitre (reformulées ici). La partie B propose des
# exercices originaux, qui suivent le plan **énoncé, rappels, solution, vérification, à retenir**.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A7 | Questions du livre | antipatterns, facteurs, sections, statuts |
# | B1 | Reconnaître le piège | trois antipatterns |
# | B2 | Réécrire un brouillon | fiche de décision |
# | B3 | Ajouter une règle au vérificateur | contrôle de forme |
# | B4 | Un prototype vaut-il ses 10 k€ ? | dernier moment raisonnable |
# | B5 | Enquêter sur une décision que personne n'a écrite | système existant |

# %%
from IPython.display import Markdown, display
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch21_decisions as c21
from archkit.plotting import set_style, title, label_line, GREEN, BLUE
set_style()
book = c21.load()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Qu'est-ce que l'antipattern « se couvrir » (*Covering Your Assets*) ?**
#
# C'est éviter ou repousser une décision par peur de se tromper. On en sort de deux façons : décider au **dernier moment
# raisonnable**, quand le coût de l'attente rattrape le risque d'erreur ; et travailler avec les équipes de développement, qui
# verront vite si la décision ne tient pas. Le piège opposé est la paralysie de l'analyse : étudier sans jamais décider.
#
# **A2. Comment éviter l'architecture par e-mail ?**
#
# Garder chaque décision à **un seul endroit** (dépôt, wiki, dossier partagé). Dans l'e-mail, n'écrire que la nature et le
# contexte de la décision, avec un lien, jamais la décision elle-même. N'écrire qu'aux personnes réellement concernées, en
# disant pourquoi elles le sont.
#
# **A3. Quels sont les cinq facteurs de Michael Nygard qui rendent une décision significative pour l'architecture ?**
#
# Elle touche la **structure**, les **caractéristiques** non fonctionnelles, les **dépendances**, les **interfaces** ou les
# **techniques de construction**. Un seul suffit.
#
# **A4. Quelles sont les cinq sections de base d'une fiche de décision ?**
#
# Titre, statut, contexte, décision, conséquences. Les auteurs conseillent d'y ajouter la conformité et les notes.
#
# **A5. Dans quelle section écrit-on la justification ?**
#
# Dans la section **Décision**, juste après l'énoncé du choix : c'est la partie la plus précieuse de la fiche. L'analyse des
# compromis trouve sa place dans les Conséquences.
#
# **A6. Sans section « Options » séparée, où citer les autres possibilités ?**
#
# Dans le **Contexte** : la situation et les options envisagées vont ensemble. « Le Placement doit retenir un siège. On peut le
# faire par un verrou en base ou en mémoire. »
#
# **A7. Dans quels cas une décision doit-elle rester « Proposée » ?**
#
# Quand l'architecte ne peut pas l'approuver seul. Trois cas de départ : son **coût** dépasse la limite convenue, elle **touche
# d'autres équipes** ou systèmes, elle a des conséquences sur la **sécurité**.

# %% [markdown]
# ## Partie B - Exercices
#
# ### Exercice B1 - Reconnaître le piège
#
# **Énoncé.** Voici six phrases entendues chez Backbeat. Quel antipattern (se couvrir, jour sans fin, e-mail), ou aucun ? Que
# proposez-vous ?
#
# 1. « On a déjà choisi le sujet durable l'an dernier. Mais Paul vient d'arriver et il préfère les appels directs. »
# 2. « J'ai demandé trois études de plus avant de choisir la grille. L'ouverture est dans cinq semaines. »
# 3. « La règle ? Cherche dans tes messages, Nadia a dû l'écrire au printemps. »
# 4. « Nous attendons l'essai de charge de jeudi pour trancher. »
# 5. « Je t'ai mis la décision complète en pièce jointe, version finale 3. »
# 6. « Les services sont découplés, voilà pourquoi. » « Oui, mais qu'est-ce que cela nous rapporte ? »
#
# **Rappels.** Se couvrir : personne ne décide. Jour sans fin : on décide sans dire pourquoi. E-mail : on ne sait plus où.
#
# **Solution.**
#
# | # | Diagnostic | Réponse |
# |---|---|---|
# | 1 | Jour sans fin | envoyer le lien vers la décision 8 ; la rouvrir seulement si Paul apporte un fait nouveau |
# | 2 | Se couvrir | fixer la date de décision, et prévoir la salle d'attente en secours |
# | 3 | E-mail | créer la fiche, puis répondre avec le lien |
# | 4 | Aucun | l'attente a une date et apporte une information : c'est le dernier moment raisonnable |
# | 5 | E-mail | la « version finale 3 » prouve à elle seule qu'il y a plusieurs copies |
# | 6 | Jour sans fin (en germe) | la raison métier manque |
#
# **Vérification.** La différence entre 2 et 4 n'est pas la durée. Posez la question : *quelle information attendons-nous, et
# quand arrive-t-elle ?* En 4 il y a une réponse, en 2 non.
#
# > **À retenir.** Attendre est un choix respectable quand on sait dire ce que l'on attend.
#
# ### Exercice B2 - Réécrire un brouillon
#
# **Énoncé.** Le brouillon 11 du cours 2 dit en substance : « l'appli mobile est lente, je pense qu'il faudrait sans doute passer
# en binaire, c'est plus rapide et plus moderne ». Quelles questions poser à Tom, son auteur ? Réécrivez la fiche pour qu'elle
# passe tous les contrôles.
#
# **Rappels.** Un contexte mesuré, des options, une voix ferme, deux raisons, un inconvénient, un contrôle.

# %%
for key in ("draft", "fixed"):
    broken = c21.lint({11: c21.parse(t(f"c21_adr_{key}"))})[11]
    rules = ", ".join(t(f"c21_r_{r}").replace("\n", " ") for r in broken) or t("c21_x_none")
    print(t("c21_x_rules", name=t(f"c21_x_{key}"), rules=rules))
display(Markdown(c21.as_markdown(t("c21_adr_fixed"))))

# %% [markdown]
# **Solution.** Les questions qui ont permis cette version :
#
# - *Lente comment ?* 4 secondes, dont deux tiers de transfert. Sans cette mesure, le protocole aurait pu ne rien changer.
# - *Quelles autres options ?* Compresser, paginer. La pagination est écartée pour une raison précise.
# - *Qu'est-ce que cela rapporte ?* Moins de visiteurs qui abandonnent.
# - *Qu'est-ce que l'on y perd ?* La lisibilité, et de la souplesse dans le contrat.
# - *Qui d'autre est touché ?* Deux équipes : la fiche reste donc « Proposée ».
#
# **Vérification.** Le vérificateur ne signale plus rien. Mais c'est la relecture humaine qui compte : une option citée n'est pas
# discutée (compresser le texte). Un bon relecteur le remarquera, et c'est peut-être la solution la moins chère !
#
# > **À retenir.** « Plus moderne » n'est jamais une raison. Écrire la fiche a surtout servi à **poser les questions** que le
# > brouillon évitait.
#
# ### Exercice B3 - Ajouter une règle au vérificateur
#
# **Énoncé.** Une fiche doit citer au moins **deux** options dans son contexte (la solution retenue et une autre). Écrivez une
# fonction qui les compte, en supposant que la liste commence par « Options : » et que des virgules séparent les options.
# Appliquez-la aux dix fiches.
#
# **Rappels.** `book[n].sections["context"]` contient le texte. Attention aux retours à la ligne.

# %%
def count_options(record):
    """Number of options listed after the word "Options" in the context (0 when there is none)."""
    text = " ".join(record.sections["context"].split())
    _, found, tail = text.partition(t("c21_x_opts_word"))
    return len(tail.split(".")[0].split(",")) if found else 0

for n, record in {**book, 11: c21.parse(t("c21_adr_draft"))}.items():
    print(t("c21_x_opts", n=n, k=count_options(record)))

# %% [markdown]
# **Solution.** Les dix fiches passent, avec deux ou trois options chacune. Le brouillon 11 n'en cite aucune.
#
# **Vérification.** Un contrôle doit échouer au moins une fois pour être crédible : c'est le cas sur le brouillon. Ses limites
# sont visibles : une option contenant une virgule serait comptée deux fois, et « Options : ne rien faire, faire bien » passerait
# sans difficulté.
#
# > **À retenir.** Une règle de forme se contourne facilement. Elle sert à aider les gens de bonne foi, pas à surveiller les
# > autres.
#
# ### Exercice B4 - Un prototype vaut-il ses 10 k€ ?
#
# **Énoncé.** Reprenez le modèle du cours 1 : 200 k€ d'enjeu, 4 k€ par semaine d'attente, chaque semaine d'étude donne une mesure
# trois fois plus dispersée que l'écart à mesurer. Un prototype coûte 10 k€, mais ses mesures sont deux fois plus précises
# (dispersion de 1,5). Faut-il le faire ? Et si l'enjeu n'est que de 40 k€ ?
#
# **Rappels.** `c21.total_cost(weeks, stakes, noise, delay)` et `c21.best_week(...)`.

# %%
weeks = np.linspace(0, 20, 201)
fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
for ax, stakes in zip(axes, (200, 40)):
    for key, noise, fixed, color in (("study", 3.0, 0, BLUE), ("proto", 1.5, 10, GREEN)):
        y = c21.total_cost(weeks, stakes, noise) + fixed
        best = c21.best_week(stakes, noise)
        low = c21.total_cost(best, stakes, noise) + fixed
        ax.plot(weeks, y, color=color)
        ax.scatter([best], [low], color=color, s=60, zorder=4)
        label_line(ax, weeks[-1], y[-1], t(f"c21_x_{key}"), color=color, dy=7 if key == "proto" else -7)
        print(t("c21_x_stakes", s=stakes), "|", t("c21_x_proto_line", name=t(f"c21_x_{key}"), w=fmt(best, 1), c=fmt(low, 0)))
    ax.set_xlim(0, 27)
    ax.set_ylim(0, 110)
    ax.set_xlabel(t("c21_lrm_x"))
    title(ax, t("c21_x_stakes", s=stakes), t("c21_x_proto_sub"))
axes[0].set_ylabel(t("c21_lrm_y"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Avec 200 k€ d'enjeu, le total passe de 52 à 41 k€ : le prototype se justifie. Avec 40 k€, il coûte plus
# qu'il ne rapporte (21 contre 14 k€) : on décide presque tout de suite, sur ce que l'on sait.
#
# **Vérification.** À la semaine 0, les deux courbes sont séparées d'exactement 10 k€ : le prix du prototype, avant qu'il ait
# rien appris à personne.
#
# > **À retenir.** « Faisons un prototype » n'est pas toujours la réponse sage. Il se justifie quand l'enjeu est grand **et**
# > qu'il apprend nettement plus vite que la réflexion.
#
# ### Exercice B5 - Enquêter sur une décision que personne n'a écrite
#
# **Énoncé.** Dans Backbeat, trois services utilisent une bibliothèque commune de calcul des tarifs. Chaque changement de prix
# oblige à livrer les trois le même jour. Aucune fiche n'existe ; l'auteur est parti. Quelqu'un propose d'en faire un service.
# Comment procéder ?
#
# **Rappels.** On n'accuse pas le passé : on refait l'analyse comme si la décision était à prendre aujourd'hui.
#
# **Solution.**
#
# 1. **Chercher des traces.** L'historique du code montre que la bibliothèque a été créée juste après une panne du réseau
#    interne. Hypothèse : on voulait que le calcul marche sans appel extérieur.
# 2. **Refaire l'analyse des options.**
#
# | Option | Gain | Perte |
# |---|---|---|
# | Garder la bibliothèque | calcul en mémoire, sans panne de réseau | livraisons groupées à chaque changement |
# | En faire un service | un prix change en un seul endroit | un appel réseau de plus par panier, une panne possible |
# | Garder le calcul, sortir les **prix** dans des données | on change un prix sans livrer | la formule elle-même reste partagée |
#
# 3. **Mesurer.** Sur les vingt derniers changements, combien touchaient la formule, et combien seulement les prix ? Si dix-huit
#    ne touchaient que les prix, la troisième option répond à la douleur, sans nouveau service.
# 4. **Écrire la fiche**, avec le statut « Acceptée » si l'on confirme l'existant, en notant honnêtement : « décision d'origine non
#    documentée, reconstituée ».
#
# **Vérification.** La fiche doit répondre à la question de départ : « pourquoi une bibliothèque ? ». Même si l'on ne change rien,
# l'enquête a servi : la prochaine personne ne la refera pas.
#
# > **À retenir.** Dans un système existant, une fiche n'est pas une formalité de plus : c'est l'occasion de découvrir si une
# > vieille décision est encore bonne.
#
# **Retour au** [cours 1](21_lecture_1_deciding.ipynb) ou au [cours 2](21_lecture_2_decision_records.ipynb).
