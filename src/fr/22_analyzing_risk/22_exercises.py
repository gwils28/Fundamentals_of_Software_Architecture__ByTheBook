# %% [markdown]
# # Chapitre 22 - Exercices
#
# [English version](../../en/22_analyzing_risk/22_exercises.ipynb)
#
# La partie A répond aux questions de discussion que le livre pose pour ce chapitre (reformulées ici). La partie B propose des
# exercices originaux, qui suivent le plan **énoncé, rappels, solution, vérification, à retenir**.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A6 | Questions du livre | matrice, risk storming, inconnu |
# | B1 | Noter six situations | gravité, probabilité |
# | B2 | Animer une séance | consensus |
# | B3 | La chaîne de disponibilité d'un achat | SLA, calcul |
# | B4 | Répartir 100 k€ | réduction des risques |
# | B5 | Une itération trop risquée | risque des tâches |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch22_risk as c22
from archkit import sim
from archkit.plotting import set_style, title, GREEN, AMBER, RED, INK2, NEUTRAL
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Quelles sont les deux dimensions de la matrice des risques ?**
#
# La **gravité** de l'effet si le risque se réalise, et la **probabilité** qu'il se réalise. Chacune va de 1 à 3 et l'on multiplie :
# 1 et 2 sont faibles, 3 et 4 moyens, 6 et 9 élevés.
#
# **A2. Décrivez les trois activités du risk storming.**
#
# 1. **Identification** : chacun, seul, note les risques du schéma avec la matrice.
# 2. **Consensus** : on affiche toutes les notes sur le schéma et l'on discute les écarts jusqu'à s'accorder.
# 3. **Réduction** : on cherche ensemble des changements d'architecture qui baissent les risques, on les chiffre, et les responsables
#    métier arbitrent.
#
# **A3. Pourquoi faut-il être plusieurs ?**
#
# Parce qu'une personne seule oublie des risques, et que personne ne connaît toutes les parties du système en détail. Les développeurs
# apportent l'expérience de ce qui casse. Ils repartent aussi avec une meilleure compréhension de l'architecture.
#
# **A4. Pourquoi l'identification doit-elle être individuelle ?**
#
# Pour que les avis ne s'influencent pas. Une première note annoncée à voix haute attire les suivantes, et l'attention se porte sur
# un seul endroit du schéma. Dans la simulation du cours 2, une alerte isolée est entendue à coup sûr en silence, et dans moins d'une
# séance sur deux quand on donne en moyenne un poids de 0,5 à ce que l'on entend.
#
# **A5. Trois participants notent un risque élevé (6), un quatrième le note moyen (3). Que faire ?**
#
# Ni voter, ni faire la moyenne : **demander à chacun d'expliquer sa note**, en séparant gravité et probabilité. 6 peut venir de
# 3 × 2 et 3 de 3 × 1 : le désaccord porte alors seulement sur la probabilité. Peut-être le quatrième connaît-il une protection que les
# autres ignorent ; peut-être lui manque-t-il une information. On retient la note que tous peuvent défendre, et l'on écrit pourquoi. Si le
# doute sur la probabilité demeure, on garde la plus haute.
#
# **A6. Quelle note donner à une technologie inconnue ou qui n'a pas fait ses preuves ?**
#
# **9**, la plus haute. On ne sait estimer ni ce qui peut casser, ni la fréquence. La note baissera avec l'expérience : un prototype,
# une formation, un premier usage sans enjeu.

# %% [markdown]
# ## Partie B - Exercices
#
# ### Exercice B1 - Noter six situations
#
# **Énoncé.** Donnez une gravité et une probabilité à chacune de ces situations, puis classez-les.
#
# 1. Le fournisseur d'e-mails tombe pendant une heure. Les messages attendent dans une file durable.
# 2. Un employé qui a quitté l'entreprise garde son accès à la gestion des salles. Aucune procédure ne le retire.
# 3. Le calcul des reversements arrondit mal : quelques centimes d'écart par salle, chaque nuit.
# 4. L'équipe veut utiliser une base de données que personne n'a jamais exploitée.
# 5. Un météore détruit le centre de données principal ; les données sont copiées ailleurs chaque heure.
# 6. Le nouveau contrat de la banque n'indique aucune limite de débit.
#
# **Rappels.** La gravité d'abord. Si la probabilité est inconnue : 3. Si la technologie est inconnue : 9.

# %%
answers = [(1, 2), (3, 3), (2, 3), (3, 3), (3, 1), (3, 3)]
for k, (impact, likelihood) in enumerate(answers, start=1):
    value = impact * likelihood
    print(t("c22_x_cell", n=k, score=value, level=t(f"c22_{c22.level(value)}")))

# %% [markdown]
# **Solution.** Discutons les cas délicats.
#
# - **2** : sans procédure, il est presque certain qu'un ancien compte traîne. Gravité 3, car ce compte peut annuler un concert.
# - **3** : chaque écart est minuscule, mais il se produit **à coup sûr** et touche la confiance des salles. Gravité 2, probabilité 3.
# - **5** : l'événement est spectaculaire et très improbable. 3 × 1 = 3. Le spectaculaire attire l'attention plus que le quotidien :
#   c'est le piège de l'exercice.
# - **6** : une information manque. On met 3, et l'on envoie un message à la banque. La note peut tomber le lendemain.
#
# **Vérification.** Votre 3 à la place d'un 2 n'est pas une faute. Pouvez-vous le défendre en une phrase ? Un collègue qui a choisi 2
# comprend-il pourquoi ? C'est tout ce que l'on demande à une note.
#
# > **À retenir.** Trois de ces six risques (2, 4, 6) valent 9 parce que l'on **ne sait pas** ou que l'on **n'a rien prévu**. Ce sont
# > aussi les moins chers à faire baisser : une procédure, un essai, un e-mail.
#
# ### Exercice B2 - Animer une séance
#
# **Énoncé.** Séance « intégrité des données ». Voici les notes collées. Dans quel ordre traiter les composants, et que demander à
# chacun ?

# %%
session = {
    "grid": {"Nadia": 3, "Karim": 9, "Inès": 3, "Tom": 6},
    "bank": {"Nadia": 2, "Karim": 2, "Inès": 2, "Tom": 2},
    "database": {"Inès": 6},
    "topic": {"Nadia": 6, "Karim": 6, "Tom": None},
}
order = ["unknown", "alone", "debate", "agreed"]
ranked = sorted(session, key=lambda c: order.index(c22.triage(session[c])))
print(t("c22_x_order", names=" > ".join(t(f"c22_comp_{c}") for c in ranked)))
for c in ranked:
    print("-", t("c22_line", a=t(f"c22_comp_{c}"), b=t("c22_do_" + c22.triage(session[c]))))

# %% [markdown]
# **Rappels.** Inconnu : 9 d'office. Seul : l'écouter en premier. Désaccord : faire parler les extrêmes. Accord : passer au suivant.
#
# **Solution.**
#
# 1. **Sujet « achat confirmé »** : Tom ne connaît pas cette technologie. « Qu'est-ce qui n'est pas clair pour toi ? » Peut-être
#    ignore-t-il qu'un événement peut arriver deux fois, ce qui concerne directement l'intégrité des données.
# 2. **Base** : seule Inès a noté quelque chose. « Qu'as-tu vu ? » Les autres n'ont pas dit « aucun risque » : ils n'ont rien dit.
# 3. **Grille** : de 3 à 9, c'est le plus grand écart de la séance. Karim d'abord, puis Nadia. Gravité ou probabilité ?
# 4. **Banque** : tout le monde met 2. Une minute suffit... avec une dernière question : « quelqu'un voit-il une raison de mettre plus ? »
#
# **Vérification.** La grille porte la note écrite la plus haute, et pourtant elle ne passe qu'en troisième. L'ordre suit ce que la discussion peut
# **apprendre**, pas la taille des chiffres.
#
# > **À retenir.** L'absence de note est une donnée. Elle veut dire « je n'y ai pas pensé » bien plus souvent que « tout va bien ».
#
# ### Exercice B3 - La chaîne de disponibilité d'un achat
#
# **Énoncé.** Un achat a besoin de quatre éléments à la fois : Ventes (99,95 %), la base (99,95 %), la grille (99,9 %) et la banque
# (99,9 %). Quelle disponibilité peut-on promettre ? Combien gagne-t-on avec un second prestataire de paiement, lui aussi à 99,9 % ?
#
# **Rappels.** Tous nécessaires : on **multiplie** les disponibilités. Un seul suffit : on multiplie les **indisponibilités**. Une année
# compte 525 600 minutes.

# %%
parts = {"sales": 0.9995, "db": 0.9995, "grid": 0.999, "bank": 0.999}
chain = sim.availability_series(list(parts.values()))
better = sim.availability_series([0.9995, 0.9995, 0.999, sim.availability_parallel([0.999, 0.999])])
bars = [*parts.items(), ("all", chain), ("better", better)]
fig, ax = plt.subplots(figsize=(9.6, 4))
minutes = [sim.downtime_minutes(a) for _, a in bars]
ax.barh(range(6), minutes, color=[NEUTRAL[400]] * 4 + [RED, GREEN], height=0.62)
for i, v in enumerate(minutes):
    ax.text(v + 20, i, fmt(v, 0), va="center", color=INK2)
ax.set_yticks(range(6), [t(f"c22_x_c_{key}") for key, _ in bars])
ax.invert_yaxis()
ax.set_xlim(0, 1800)
ax.set_xlabel(t("c22_x_chain_x"))
ax.grid(axis="y", visible=False)
title(ax, t("c22_x_chain_title"), t("c22_x_chain_sub"))
fig.tight_layout()
plt.show()
print(t("c22_x_avail", a=fmt(chain, 2, pct=True), b=fmt(better, 2, pct=True)))

# %% [markdown]
# **Solution.** $0{,}9995 \times 0{,}9995 \times 0{,}999 \times 0{,}999 \approx 0{,}997$, soit environ 26 heures d'arrêt par an, alors que le
# pire maillon n'en a que 9. Un second prestataire ramène la banque à presque zéro et la chaîne à 99,80 % (17,5 heures).
#
# **Vérification.** Pour de petites pannes, les minutes **s'additionnent** presque : 263 + 263 + 526 + 526 = 1 578, pour 1 575 calculées.
# Voilà un calcul que l'on peut faire de tête en réunion.
#
# **Limites.** Le calcul suppose des pannes indépendantes. Si les deux prestataires utilisent le même réseau bancaire, ils tomberont
# ensemble, et le second n'aura servi à rien.
#
# > **À retenir.** Personne ne peut promettre 99,9 % en dépendant de façon synchrone de deux éléments à 99,9 %. Chaque élément ajouté dans
# > la chaîne se paie en minutes.
#
# ### Exercice B4 - Répartir 100 k€
#
# **Énoncé.** Vous disposez de 100 k€. Votre collègue propose une méthode simple : prendre la mesure qui retire le plus de points par
# euro, puis la suivante, et ainsi de suite. Comparez avec l'examen de toutes les combinaisons.
#
# **Rappels.** `c22.one_at_a_time(budget)` et `c22.best_plan(budget)` renvoient (coût, risque restant, mesures).

# %%
budgets = np.arange(0, 181, 1)
greedy = [c22.one_at_a_time(b)[1] for b in budgets]
curve = c22.frontier()
exact = [min(p[1] for p in curve if p[0] <= b) for b in budgets]
fig, ax = plt.subplots(figsize=(9.8, 4.2))
ax.plot(budgets, greedy, color=AMBER, ls="--", label=t("c22_x_greedy"))
ax.plot(budgets, exact, color=GREEN, label=t("c22_x_exact"))
ax.axvline(100, color=NEUTRAL[400], lw=1.2, ls=":")
ax.set_xlabel(t("c22_front_x"))
ax.set_ylabel(t("c22_front_y"))
ax.set_ylim(14, 44)
ax.legend(loc="upper right")
title(ax, t("c22_x_budget_title"), t("c22_x_budget_sub"))
fig.tight_layout()
plt.show()
g, e = c22.one_at_a_time(100), c22.best_plan(100)
print(t("c22_x_plan", b=100, g=t("c22_x_left", left=g[1], cost=g[0]), e=t("c22_x_left", left=e[1], cost=e[0])))

# %% [markdown]
# **Solution.** La méthode simple dépense 77 k€ et laisse 23 points. L'examen complet trouve 22 points pour 92 k€. L'écart est mince, et il
# vient d'un seul choix : la méthode simple achète très tôt l'engagement écrit de la banque, imbattable à 2 k€. Elle ne revient jamais
# dessus pour prendre le second prestataire.
#
# **Vérification.** Jusqu'à 90 k€, les deux courbes se confondent presque partout (elles diffèrent entre 14 et 18 k€). Au-delà, la méthode
# simple reste bloquée à 23 points, même avec 180 k€.
#
# **Faut-il pour autant un calcul exact ?** Les notes sont des estimations : un point d'écart ne signifie pas grand-chose. L'intérêt du
# calcul est ailleurs. Il montre la question à poser : *sommes-nous prêts à remplacer une petite mesure par une grande ?*
#
# > **À retenir.** Commencer par le plus rentable est une bonne habitude, à condition d'accepter de **remettre en cause** les premiers
# > choix quand le budget grandit.
#
# ### Exercice B5 - Une itération trop risquée
#
# **Énoncé.** L'équipe prépare une itération de deux semaines avec les sept tâches du cours 2. Le plan de salle est noté 9, le contrôle
# d'accès 6. Que changer au programme ? Vous n'avez pas une personne de plus.
#
# **Rappels.** On peut agir sur la **gravité** (que se passe-t-il si c'est en retard ?) ou sur la **probabilité** (pourquoi serait-ce en
# retard ?).
#
# **Solution.** Plusieurs réponses se défendent. En voici une.
#
# | Tâche | Action | Effet |
# |---|---|---|
# | Plan de salle (3, 3) | la commencer le premier jour, à deux ; livrer d'abord une version sans zones debout | probabilité 3 → 2 : note 6 |
# | Plan de salle, suite | garder l'ancien plan disponible par un simple réglage | gravité 3 → 2 : note 4 |
# | Contrôle d'accès (3, 2) | tester le matériel dès le deuxième jour | probabilité 2 → 1 : note 3 |
# | Points de fidélité (1, 3) | la retirer de l'itération et l'annoncer | libère deux jours pour le reste |
#
# **Vérification.** Le risque élevé a disparu du programme sans travailler plus : on a changé l'**ordre**, le **découpage** et la **solution
# de repli**. Le total a baissé, mais surtout, les surprises arriveront le deuxième jour et non le dernier.
#
# > **À retenir.** Une tâche risquée se met au début. Le réflexe inverse (commencer par le facile pour « avancer ») garde le danger pour
# > le moment où il ne reste plus de temps.
#
# **Retour au** [cours 1](22_lecture_1_measuring_risk.ipynb) ou au [cours 2](22_lecture_2_risk_storming.ipynb).
