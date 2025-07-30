# %% [markdown]
# # Chapitre 5 - Exercices
#
# [English version](../../en/05_identifying_characteristics/05_exercises.ipynb)
#
# La partie A répond aux questions de discussion que le livre pose pour ce chapitre (reformulées ici). La partie
# B commence par le kata du livre, puis propose des exercices originaux sur Backbeat, qui suivent le plan **énoncé,
# rappels, solution, vérification, à retenir**. Cherchez d'abord seul, puis poursuivez la lecture.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A5 | Questions du livre | liste courte, sources, délais, élasticité, composites |
# | B1 | Kata Silicon Sandwiches | explicite, implicite, architecture ou conception |
# | B2 | Un pic qui n'en est pas un | ordre de grandeur |
# | B3 | Quand commander les machines ? | élasticité |
# | B4 | « L'entrée doit être fluide » | composite, mesure |
# | B5 | Quelle ligne sacrifier ? | tensions |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch05_identifying as c5
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, INK2
from archkit.sim import mmc_wait
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Pourquoi limiter le nombre de caractéristiques qu'une architecture doit servir ?**
#
# Parce que chacune complique la conception, et qu'elles agissent les unes sur les autres. Le nombre de paires à
# arbitrer augmente comme le carré de la liste : 3 paires pour 3 caractéristiques, 21 pour 7, 55 pour 11. Une
# architecture qui vise tout devient compliquée avant même d'avoir traité le métier, et n'excelle nulle part.
#
# **A2. Vrai ou faux : la plupart des caractéristiques viennent-elles des besoins du métier et des récits d'utilisateurs ?**
#
# **Plutôt vrai**, avec une précision. Elles viennent surtout de l'écoute du métier et des exigences, mais rarement sous
# leur nom : il faut les *traduire*. Et une part importante n'est écrite nulle part : la disponibilité, la sécurité ou
# l'intégrité sont implicites, et viennent de la connaissance du domaine. Un architecte qui ne lirait que les récits
# d'utilisateurs manquerait celles-là.
#
# **A3. Un responsable affirme que le plus important est de livrer très vite nouveautés et corrections. Quelles
# caractéristiques en découlent ?**
#
# L'**agilité**, qui est composite, donc en réalité : la **déployabilité** (livrer souvent, sans cérémonie), la
# **testabilité** (savoir vite si l'on a cassé quelque chose) et la **modularité** (modifier un endroit sans toucher aux
# autres). La performance n'en fait pas partie : « vite » parle ici de l'équipe, pas de l'écran.
#
# **A4. Quelle différence entre scalabilité et élasticité ?**
#
# La **scalabilité** est la capacité de servir un grand nombre d'utilisateurs sans dégradation sérieuse. L'**élasticité** est
# la capacité d'encaisser une rafale. Un système peut avoir la première sans la seconde : dans le cours 2, le même groupe
# de machines ne perd rien si la charge monte en 2 heures, et en perd environ 8 % (sur 20 minutes) si elle monte en 1 minute.
#
# **A5. Qu'est-ce qu'une caractéristique composite ? Un exemple ?**
#
# Une qualité sans mesure propre, formée de plusieurs caractéristiques mesurables. L'agilité en est une (voir A3). La
# **fiabilité perçue** par un spectateur en est une autre : disponibilité, intégrité (mon siège est bien à moi), reprise
# après panne. On ne l'optimise jamais directement : on agit sur ses ingrédients.

# %% [markdown]
# ## Partie B - Exercices
#
# ### Exercice B1 - Le kata Silicon Sandwiches
#
# Un **kata d'architecture** est un entraînement inventé par Ted Neward : un problème décrit en termes métier, un temps
# limité, une analyse comparée entre équipes. Celui-ci vient du livre ; nous résumons l'énoncé avec nos mots.
#
# **Énoncé.** Une chaîne nationale de sandwicheries veut ajouter la commande en ligne à la prise de commande par
# téléphone. Elle attend des milliers d'utilisateurs, peut-être un jour des millions. On commande, on retire sur place
# (heure et itinéraire fournis, avec le trafic) ou l'on se fait livrer. Le service doit marcher sur mobile, proposer des
# promotions nationales *et* locales, accepter le paiement en ligne, au comptoir ou à la livraison. Les boutiques sont des
# franchises, la maison mère vise l'étranger, et elle veut employer du personnel peu qualifié.
#
# Quelles sont les caractéristiques explicites ? Les implicites ? Lesquelles méritent une structure d'architecture ?
# Laquelle abandonneriez-vous en premier ?
#
# **Rappels.** Trois critères : une qualité et non un comportement, une influence sur la structure, une importance
# critique.

# %%
rows = [("scalability", 0), ("elasticity", 1), ("availability", 1), ("customizability", 2), ("security", 3)]
d = Diagram(12.5, 6.4, title=t("c5_x_ss_title"), subtitle=t("c5_x_ss_sub"))
for i, (name, verdict) in enumerate(rows):
    y = 5.75 - 1.25 * i
    kind = "primary" if verdict < 2 else "blue"
    clue = d.box(2.1, y, t(f"c5_x_ss_c{i}"), w=3.8, h=0.95)
    char = d.box(6.3, y, c5.cname(name), w=2.9, h=0.8, kind=kind, bold=True)
    d.arrow(clue, char)
    d.arrow(char, d.box(10.5, y, t(f"c5_x_ss_v{verdict}"), w=3.6, h=0.95, kind=kind))
d.show()

# %% [markdown]
# **Solution.** Il n'existe pas de réponse unique ; voici un raisonnement défendable, proche de celui du livre.
#
# *Explicites*
# - **Scalabilité** : le nombre d'utilisateurs la désigne, sans prononcer le mot.
# - **Performance** : pages rapides sur mobile, surtout aux heures de pointe. Elle ne se chiffre qu'avec une charge :
#   « moins de 2 secondes *pour tant de commandes simultanées* ».
# - **Personnalisation** : promotions, recettes, itinéraires varient selon la boutique.
#
# *Implicites*
# - **Élasticité** : personne ne l'écrit, mais on mange des sandwichs à midi.
# - **Disponibilité** : un site fermé à 12 h 15 ne sert à rien.
# - **Sécurité** : nécessaire, mais si la carte est confiée à un prestataire, la conception suffit.
#
# *Ce qui n'est pas une caractéristique d'architecture ici*
# - retrait ou livraison, envoi du livreur : du comportement ;
# - personnel peu qualifié : un sujet d'ergonomie ;
# - l'étranger : surtout de la traduction et de l'interface ;
# - le service de trafic : un point d'intégration. Le piège serait d'en **dépendre** : s'il est en panne, on affiche
#   l'itinéraire sans le trafic, on ne ferme pas la boutique.
#
# *À abandonner en premier* : la **personnalisation** comme élément d'*architecture*. On la garde, mais dans le code
# (patron de méthode). Si les franchises divergent vraiment, une architecture à micronoyau redevient intéressante
# ([chapitre 13](../13_microkernel/README.md)). L'autre candidate est la performance : on ne visera pas la lenteur, on
# refusera seulement de lui sacrifier la disponibilité.
#
# **Vérification.** Pour chaque ligne gardée, dites ce qui arriverait sans elle. Si la réponse est « rien de grave »,
# elle n'avait pas sa place.
#
# > **À retenir.** Une grande partie de l'exposé ne débouche sur aucune caractéristique. Savoir écarter est aussi
# > important que savoir trouver.
#
# ### Exercice B2 - Un pic qui n'en est pas un
#
# **Énoncé.** Un festival partenaire recrute 2 400 bénévoles par un formulaire ouvert pendant 5 jours. On sait par
# expérience que 40 % des gens s'inscrivent dans la dernière heure. Un collègue s'alarme : « il nous faut un système
# élastique ! » A-t-il raison ?
#
# **Rappels.** Calculez le débit moyen, puis celui de la dernière heure, et comparez le second à la capacité d'**une**
# machine du cours 2 (50 requêtes par seconde).

# %%
mean_rate = 2400 / (5 * 24 * 3600)
last_hour = 0.4 * 2400 / 3600
print(t("c5_x_need", a=fmt(mean_rate, 4), b=fmt(last_hour, 2), k=fmt(last_hour / mean_rate, 0)))

# %% [markdown]
# **Solution.** Le pic est 48 fois plus haut que la moyenne : le collègue a bien repéré le **comportement**. Mais 0,27
# inscription par seconde, même à vingt requêtes par inscription, fait à peine 5 requêtes par seconde : une seule machine
# de 50 suffit largement. Aucune élasticité n'est nécessaire.
#
# **Vérification.** Refaites le calcul avec 240 000 bénévoles : 27 inscriptions par seconde, soit plus de 500 requêtes. Là,
# le collègue aurait raison.
#
# > **À retenir.** Un rapport impressionnant n'est pas un besoin. Comparez toujours le pic à une capacité, pas à la
# > moyenne.
#
# ### Exercice B3 - Quand commander les machines ?
#
# **Énoncé.** Pour l'ouverture de midi (40 à 600 requêtes par seconde), Backbeat commande à l'avance les 12 machines du pic.
# Une machine met 2 minutes à démarrer chez l'hébergeur actuel, 4 minutes chez un concurrent moins cher. Combien de minutes
# avant midi faut-il commander ? Que perd-on si l'on commande à midi pile ?
#
# **Rappels.** `c5.lost_with_lead(avance, démarrage)` simule la demi-heure qui précède et celle qui suit l'ouverture.

# %%
leads = np.arange(0, 6.5, 0.5)
fig, ax = plt.subplots(figsize=(8.8, 4.2))
for boot, color in ((2, GREEN), (4, AMBER)):
    lost = [c5.lost_with_lead(lead, boot) / 1000 for lead in leads]
    ax.plot(leads, lost, color=color, marker="o", label=t("c5_x_lead_boot", n=boot))
    ax.axvline(boot, color=color, lw=1, ls=":")
    print(t("c5_x_lead_boot", n=boot), "|", " ".join(fmt(v, 0) for v in lost))
ax.legend()
ax.set_xlabel(t("c5_x_lead_x"))
ax.set_ylabel(t("c5_x_lead_y"))
title(ax, t("c5_x_lead_title"), t("c5_x_lead_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Il faut commander **au moins** le délai de démarrage à l'avance : 2 minutes chez le premier, 4 chez le second.
# En commandant à midi pile, on perd environ 47 000 requêtes chez l'hébergeur actuel et 77 000 chez l'autre. Les
# premières minutes sont les plus chères : la foule est au plus haut, et les 2 machines du départ n'en servent qu'une
# petite part.
#
# **Vérification.** Ordre de grandeur pour 2 minutes : (environ 500 arrivées − 100 servies) × 120 s = 48 000. La
# simulation trouve un peu moins, car certains visiteurs patientent au lieu de partir.
#
# En pratique, on prend de la marge : une machine peut démarrer lentement, et la foule arrive souvent en avance pour
# rafraîchir la page. Le quart d'heure du cours 2 coûte à peine quelques heures-machine.
#
# > **À retenir.** Quand la date du pic est connue, l'élasticité s'achète avec un calendrier. Et le délai de démarrage
# > d'un hébergeur est un critère de choix, au même titre que son prix.
#
# ### Exercice B4 - « L'entrée doit être fluide »
#
# **Énoncé.** La responsable des salles demande que « l'entrée des spectateurs soit fluide ». Au festival, 2 000 personnes
# arrivent en 45 minutes ; contrôler un billet prend 8 secondes.
#
# a) Décomposez cette demande en caractéristiques, avec une mesure pour chacune.
# b) Un calcul rapide donne 6 portillons. Est-ce suffisant ?
#
# **Rappels.** Débit d'arrivée : $2\,000 / 2\,700 \approx 0{,}74$ personne par seconde. `mmc_wait(débit, durée,
# guichets)` donne l'attente moyenne d'une file en régime établi.

# %%
rate = 2000 / 2700
for gates in (5, 6, 7, 8, 10):
    w = mmc_wait(rate, 8, gates)
    wait = t("c5_x_endless") if np.isinf(w) else fmt(w, 0) + " s"
    print(t("c5_x_gate", n=f"{gates:>2}", u=fmt(rate * 8 / gates, 0, pct=True), w=wait))

# %% [markdown]
# **Solution.**
#
# a) « Fluide » est un mot composite :
#
# | Ingrédient | Question | Mesure possible |
# |---|---|---|
# | Performance | combien de temps devant le portillon ? | 95 % des contrôles en moins de 8 s |
# | Disponibilité | et si le réseau de la salle tombe ? | contrôle possible 1 heure sans réseau |
# | Intégrité | un billet peut-il entrer deux fois ? | 0 double entrée acceptée |
# | Simplicité d'usage | qui tient le lecteur ? | prise en main en 10 minutes |
#
# b) Non. Avec 6 portillons, ils sont occupés à 99 % et l'attente moyenne dépasse la minute et demie ; le calcul rapide
# donne la limite, pas un bon réglage. Avec 7, elle tombe à 4 secondes : un seul portillon de plus change tout.
#
# La deuxième et la troisième ligne du tableau se contredisent : sans réseau, un portillon ne sait pas si le billet
# vient d'être présenté à l'autre entrée. Il faut choisir, et c'est une décision du **métier** : refuser des gens, ou
# accepter quelques fraudes.
#
# **Vérification.** Le modèle suppose des arrivées régulières en moyenne et un régime établi. Si la foule arrive par
# rames de métro, il faudra davantage de portillons.
#
# > **À retenir.** Décomposer une demande fait apparaître des contradictions que le mot vague cachait. C'est
# > désagréable, et c'est exactement le but.
#
# ### Exercice B5 - Quelle ligne sacrifier ?
#
# **Énoncé.** La fiche de Backbeat contient sept caractéristiques. Le directeur demande d'en retirer une. Laquelle
# simplifierait le plus l'architecture, au sens des tensions du cours 2 ? Est-ce celle qu'il faut retirer ?
#
# **Rappels.** `c5.count_tensions(liste)` compte les paires en tension.

# %%
full = c5.count_tensions(c5.DRIVING)
left = {c: c5.count_tensions([x for x in c5.DRIVING if x != c]) for c in c5.DRIVING}
left = dict(sorted(left.items(), key=lambda kv: kv[1]))
top = list(c5.tally())[:3]
fig, ax = plt.subplots(figsize=(8.8, 4))
ax.barh([c5.cname(c) for c in left], left.values(), color=[AMBER if c in top else BLUE for c in left], height=0.6)
ax.axvline(full, color=INK2, lw=1.2, ls="--")
for i, v in enumerate(left.values()):
    ax.text(v + 0.08, i, v, va="center", fontweight="bold")
ax.invert_yaxis()
ax.grid(axis="y", visible=False)
ax.set_xlabel(t("c5_x_drop_x"))
title(ax, t("c5_x_drop_title"), t("c5_x_drop_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Les barres ambre sont les trois priorités choisies ensemble ; les bleues, les autres. Retirer la
# **performance** ou l'**intégrité** fait tomber le nombre de tensions de 6 à 3. Mais l'intégrité fait partie du trio :
# vendre deux fois le même siège détruirait la confiance. La performance, elle, peut descendre d'un cran : on vise « assez
# rapide », sans structure spéciale pour gagner les derniers dixièmes de seconde. C'est aussi l'une des deux réponses que
# le livre envisage pour Silicon Sandwiches.
#
# **Vérification.** Le graphique dit ce que l'on **gagne** en simplicité, jamais ce que l'on **perd** en valeur. Il faut
# les deux pour décider.
#
# > **À retenir.** « Laquelle abandonner ? » oblige à regarder à la fois le coût d'une caractéristique (ses tensions) et
# > sa valeur (ses voix). Une ligne qui coûte cher et que peu de gens défendent est la candidate naturelle.
#
# **Retour au** [cours 1](05_lecture_1_from_business_words.ipynb) **ou au** [cours 2](05_lecture_2_elasticity_and_priorities.ipynb).
