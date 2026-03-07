# %% [markdown]
# # Chapitre 22 - Cours 2 : chercher les risques à plusieurs
#
# [English version](../../en/22_analyzing_risk/22_lecture_2_risk_storming.ipynb)
#
# Le [cours 1](22_lecture_1_measuring_risk.ipynb) a donné un instrument. Qui doit le tenir ? Pas l'architecte seul. Ce cours
# présente le **risk storming**, un atelier où l'on cherche les risques ensemble, puis l'applique à Backbeat en trois séances.
#
# Plan :
# 1. Pourquoi à plusieurs
# 2. Trois phases
# 3. Pourquoi commencer en silence
# 4. S'accorder
# 5. Réduire : combien, et pour quel prix ?
# 6. Trois séances chez Backbeat
# 7. Au-delà de l'architecture
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 22. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch22_risk as c22
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, INK2, NEUTRAL, SECONDARY
set_style()

# %% [markdown]
# ## 1. Pourquoi à plusieurs
#
# Deux raisons : on oublie toujours quelque chose, et personne ne connaît en détail toutes les parties d'un système.
#
# **Un petit modèle.** Vingt risques sont répartis dans cinq domaines (réseau, données, paiement, sécurité, métier). Chacun
# maîtrise un domaine : il y voit un risque sept fois sur dix. Ailleurs, une fois sur dix. Combien de risques sont notés par **au
# moins une personne** ?

# %%
n = np.arange(1, 11)
fig, ax = plt.subplots(figsize=(9, 4.3))
for diverse, key, color in ((True, "div", GREEN), (False, "same", NEUTRAL[500])):
    y = np.array([100 * c22.coverage(k, diverse) for k in n])
    ax.plot(n, y, color=color, marker="o")
    ax.text(10.2, y[-1], t(f"c22_cov_{key}"), color=color, va="center")
    ax.annotate(fmt(y[4] / 100, 0, pct=True), (5, y[4]), xytext=(0, 9 if diverse else -16), textcoords="offset points", ha="center", color=color)
ax.set_xlim(0.7, 12.4)
ax.set_xticks(n)
ax.set_ylim(0, 102)
ax.set_xlabel(t("c22_cov_x"))
ax.set_ylabel(t("c22_cov_y"))
title(ax, t("c22_cov_title"), t("c22_cov_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Seul, on voit 22 % des risques. Cinq personnes aux spécialités variées en voient 81 % ; cinq personnes du même
# métier, 53 %. Il faut dix semblables pour égaler quatre personnes différentes. Au-delà de cinq, chaque participant de plus apporte
# peu.
#
# **Qui inviter ?** Des architectes, et surtout des développeurs expérimentés et des responsables techniques : ils savent ce qui
# casse vraiment, et ils comprendront mieux l'architecture en repartant.
#
# ## 2. Trois phases

# %%
d = Diagram(13, 3.4, title=t("c22_ph_title"), subtitle=t("c22_ph_sub"))
previous = None
for i, kind in enumerate(("neutral", "blue", "primary", "primary")):
    box = d.box(1.7 + 3.2 * i, 1.6, t(f"c22_ph_{i}"), w=2.7, h=1.7, kind=kind)
    if previous:
        d.arrow(previous, box)
    previous = box
d.show()

# %% [markdown]
# Un **facilitateur** prépare la séance. Il envoie à l'avance le schéma à jour, **un seul critère** (« où sont nos risques de
# disponibilité ? ») ou un seul domaine, la date et le lieu. Pourquoi un seul ? Parce que deux personnes peuvent noter 6 sur la même
# base, l'une pour la disponibilité, l'autre pour la performance, et croire qu'elles sont d'accord.
#
# ## 3. Pourquoi commencer en silence
#
# On serait tenté de faire un tour de table. Mais ce que l'on vient d'entendre attire notre propre estimation : c'est l'**ancrage**,
# un biais bien connu en psychologie. Mesurons ses dégâts.
#
# **Un petit modèle.** Six personnes notent à voix haute, à tour de rôle. Chacune annonce un mélange de son avis et de la moyenne
# de ce qu'elle a entendu. Le poids de ce qu'elle a entendu va de 0 (elle écrit en silence) à 0,8 en moyenne ; il varie un peu
# d'une personne à l'autre. Deux situations :
#
# - **à gauche**, une seule personne connaît un grave danger (elle pense 9) ; les cinq autres voient un petit risque (2) ;
# - **à droite**, un risque ordinaire, que tous estiment avec une petite erreur.

# %%
pull = np.arange(0, 0.81, 0.1)
error, heard = np.array([c22.round_table(a) for a in pull]).T
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
axes[0].plot(pull, 100 * heard, color=RED, marker="o")
axes[1].plot(pull, error, color=BLUE, marker="o")
for ax, key, y in zip(axes, "ab", (100 * heard[0], error[0])):
    ax.annotate(t("c22_anc_silent"), (0, y), xytext=(12, -26 if key == "a" else 22), textcoords="offset points", color=INK2,
                arrowprops=dict(arrowstyle="-", color=INK2))
    ax.set_xlabel(t("c22_anc_x"))
    ax.set_ylabel(t(f"c22_anc_y_{key}"))
    title(ax, t(f"c22_anc_title_{key}"), t(f"c22_anc_sub_{key}"))
    ax.title.set_fontsize(11.5)
axes[0].set_ylim(0, 105)
axes[1].set_ylim(0, 1.25)
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** À gauche, l'alerte est toujours entendue en silence. Quand on donne en moyenne un poids de 0,5 à ce que l'on entend, elle ne
# l'est plus que dans 44 % des séances : la personne informée « tempère » d'elle-même son 9 en 5 ou 6. À 0,7, il ne reste que les cas où
# elle parle la première. À droite, l'effet est plus doux : l'erreur du groupe passe de 0,61 à 0,79, car les premiers à parler
# comptent plus que les autres.
#
# Le silence protège donc surtout ce qui est **rare et précieux** : l'avis de la seule personne qui sait. Le modèle suppose tout le
# monde à peu près également influençable ; dans la vie, la hiérarchie s'en mêle, et l'avis du chef pèse plus lourd encore.
#
# > **Règle pratique.** Les notes s'écrivent **avant** la réunion, et se collent toutes en même temps.
#
# ## 4. S'accorder
#
# Première séance chez Backbeat, sur la disponibilité. Nadia, Karim, Inès et Tom ont collé leurs notes sur le schéma.

# %%
d = Diagram(13.4, 7, title=t("c22_notes_title"), subtitle=t("c22_notes_sub"))
c22.draw_system(d)
spots = {"grid": (5.25, 6.74), "bank": (12.0, 4.6), "database": (10.45, 1.75), "topic": (8.35, 6.74)}
for component, notes in c22.NOTES.items():
    x, y = spots[component]
    for k, (name, value) in enumerate(notes.items()):
        c22.sticky(d, x + 0.65 * k, y, value, name)
d.show()
order = ["unknown", "alone", "debate", "agreed"]
for component, notes in sorted(c22.NOTES.items(), key=lambda kv: order.index(c22.triage(kv[1]))):
    print(f"{t(f'c22_comp_{component}'):<26} {t('c22_do_' + c22.triage(notes))}")

# %% [markdown]
# Quatre situations, quatre conduites :
#
# - **La grille : « je ne connais pas ».** Tom demande : « c'est quoi, une grille en mémoire ? » Ce n'est pas une question gênante,
#   c'est **l'information la plus importante de la séance**. Une technologie inconnue vaut 9 tant qu'elle le reste. Réponse possible :
#   former, ou choisir plus simple. Ici, on décide une formation et un essai de charge, puis le groupe retient 6.
# - **La banque : une seule personne.** Karim a mis 9 : il a vu ce prestataire tomber un soir de grand concert, chez son
#   ancien employeur. Personne d'autre ne le savait. Sans lui, Backbeat l'aurait appris en production.
# - **La base : un désaccord.** Nadia a mis 6, Karim et Inès 3. On fait parler les extrêmes. Nadia pense à une panne de tout le
#   centre de données ; les deux autres ne pensaient qu'à une panne de machine, couverte par le secours. Cette fois, c'est la
#   minorité qui convainc : ce sera 6. L'inverse arrive tout aussi souvent.
# - **Le sujet d'événements : accord à 2.** On ne perd pas de temps.
#
# > **S'accorder n'est pas faire la moyenne.** La moyenne de 6, 3 et 3 est 4 : une note que personne ne défend, et qui efface la
# > raison du désaccord. Le résultat utile n'est pas le chiffre, c'est la phrase qui l'explique.
#
# ## 5. Réduire : combien, et pour quel prix ?
#
# Après les trois séances racontées plus bas, Backbeat retient six risques élevés, soit 42 points. Neuf mesures sont possibles, de
# 2 à 60 k€. Chacune baisse la gravité ou la probabilité d'un risque. Combinons-les de toutes les façons possibles.

# %%
everything = c22.plans()
best = c22.frontier()
fig, ax = plt.subplots(figsize=(10, 4.8))
ax.scatter([p[0] for p in everything], [p[1] for p in everything], s=22, color=NEUTRAL[300], label=t("c22_front_all"))
ax.plot([p[0] for p in best], [p[1] for p in best], color=GREEN, marker="o", drawstyle="steps-post", label=t("c22_front_best"))
for budget, dx, dy in ((19, -14, -34), (34, -14, -34), (110, -20, -30)):
    cost, left, _ = c22.best_plan(budget)
    ax.scatter([cost], [left], s=110, color=AMBER, zorder=4)
    ax.annotate(t("c22_front_mark", b=cost, left=left), (cost, left), xytext=(dx, dy), textcoords="offset points", color=SECONDARY[800],
                ha="center", arrowprops=dict(arrowstyle="-", color=SECONDARY[600]))
ax.set_xlabel(t("c22_front_x"))
ax.set_ylabel(t("c22_front_y"))
ax.set_ylim(12, 44)
ax.legend(loc="upper right")
title(ax, t("c22_front_title"), t("c22_front_sub"))
fig.tight_layout()
plt.show()
for budget in (19, 34, 110):
    print(t("c22_plan", b=budget, names=", ".join(t(f"c22_a_{m.name}") for m in c22.best_plan(budget)[2])))

# %% [markdown]
# **Lecture.** La courbe descend vite, puis s'aplatit. Les 19 premiers k€ retirent 11 points ; la dernière marche, de 128 à 170 k€, n'en retire
# qu'un (de 19 à 18). Et le risque ne tombe jamais à zéro. Chaque point vert est un choix **défendable** ; les points gris coûtent plus cher pour
# un résultat égal ou moins bon.
#
# Où s'arrêter sur la courbe ? **Ce n'est pas à l'architecte de le décider seul.** C'est une question de budget et d'appétit pour le
# risque : il faut dans la salle quelqu'un qui a le pouvoir de dire « oui, nous payons » ou « non, nous acceptons ce risque ».
#
# **La négociation, chez Backbeat.** L'architecte propose une grappe de bases à 60 k€. La directrice financière refuse. Au lieu de
# plaider, Nadia lui demande ce qui compte pour elle : pouvoir vendre et payer les salles. Elle revient avec une base séparée pour les
# reversements, à 18 k€ : une panne arrête encore les ventes, mais plus les paiements aux salles. La gravité baisse, faute de pouvoir
# baisser la probabilité. Accepté. C'est la décision 10 du [chapitre 21](../21_architectural_decisions/README.md) : proposée pour un
# audit, elle trouve ici une seconde raison.
#
# Il y a toujours quatre réponses à un risque :
#
# | Réponse | Exemple | Quand |
# |---|---|---|
# | Réduire | copier la grille sur deux sites | le coût est inférieur à ce que l'on évite |
# | Éviter | renoncer à une technologie inconnue | une solution plus simple suffit |
# | Transférer | engagement écrit du prestataire, assurance | quelqu'un d'autre maîtrise mieux le risque |
# | Accepter | l'e-mail en retard de dix minutes | réduire coûterait plus cher ; **on l'écrit** (chapitre 21) |
#
# ## 6. Trois séances chez Backbeat
#
# **Séance 1, disponibilité.** Karim a noté la banque 9 : gravité 3, probabilité inconnue, donc 3. Première mesure, presque
# gratuite : **demander**. Un fournisseur publie souvent un engagement de disponibilité. S'il est dans le contrat, avec des
# pénalités, on parle de **SLA** ; s'il n'est qu'un objectif annoncé, de **SLO**. La banque s'engage sur 99,9 %, soit 8,8 heures
# d'arrêt par an. La probabilité passe de « inconnue » à « moyenne ». Pour descendre encore, il faut un second prestataire. La
# grille est copiée sur deux sites, et les Reversements reçoivent leur base.
#
# **Séance 2, élasticité.** La banque accepte 50 paiements par seconde. Or, dans les premières minutes d'une ouverture, il en arrive jusqu'à 100.
# Premier réflexe : mettre une file, pour ne rien perdre. Regardons ce que vivent les deux publics : les acheteurs en ligne, et les
# guichets des salles, où une personne attend debout.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.1), sharey=True)
for ax, priority in zip(axes, (False, True)):
    times, waits, desk = c22.bank_queue(priority)
    ax.plot(times[~desk] / 60, waits[~desk], color=BLUE)
    ax.plot(times[desk] / 60, waits[desk], color=AMBER, lw=2.4, ls="--" if not priority else "-")
    ax.text(4.3, 26, t("c22_q_online"), color=BLUE)
    ax.text(5.6, 2.5 if priority else 12, t("c22_q_desk"), color=AMBER)
    ax.set_xlim(0, 10)
    ax.set_xlabel(t("c22_q_x"))
    title(ax, t(f"c22_q_title_{int(priority)}"), t("c22_q_sub") if not priority else None)
    ax.title.set_fontsize(11.5)
axes[0].set_ylabel(t("c22_q_y"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Avec une seule file, l'attente monte à 46 secondes pour tout le monde. Avec deux files et une priorité, le guichet
# n'attend plus (moins d'un dixième de seconde). Le prix pour les acheteurs en ligne est faible : 49 secondes au lieu de 46, car les
# guichets sont peu nombreux. Autre prix : le paiement devient asynchrone, et la page de l'acheteur doit savoir dire « paiement en
# cours ». Le livre appelle cela le patron de l'**ambulance** : une voie pour ceux qui ne peuvent pas attendre.
#
# Mais regardez la courbe bleue : elle n'a **pas** disparu. Une file ne crée pas de capacité. Il faut encore réduire ce qui arrive (une
# salle d'attente virtuelle qui laisse entrer par vagues) ou augmenter ce qui sort (le second prestataire, déjà prévu à la séance 1). Une
# mesure en appelle une autre.
#
# **Séance 3, sécurité.** Nadia est confiante : chaque appel est contrôlé par la passerelle. Elle a noté 2. Tous les autres ont noté 6.
# Leur raison : spectateurs, guichets et équipe interne passent par **la même** passerelle. Une seule erreur de réglage, et la gestion des
# salles est ouverte au public. Elle se laisse convaincre : trois passerelles séparées, et l'écran interne n'est plus joignable depuis
# Internet.

# %%
d = Diagram(13.4, 7, title=t("c22_final_title"), subtitle=t("c22_final_sub"))
c22.draw_system(d, stage=3)
d.show()

# %% [markdown]
# Comparez avec le schéma de la partie 4. L'architecte le croyait terminé. Trois séances d'une heure et demie ont changé la grille, la
# base, le chemin des paiements et l'entrée du système. Cet ensemble correspond au plan à 110 k€ de la partie 5, qui laisse 20 points de
# risque.
#
# **Le revers de la médaille.** Ce schéma est plus sûr **et plus compliqué**. Trois passerelles à régler, deux files à surveiller, deux
# prestataires à rapprocher : chaque protection est une pièce qui peut tomber en panne à son tour. C'est pourquoi l'on refait une séance
# après des changements importants.
#
# ## 7. Au-delà de l'architecture
#
# La même matrice sert ailleurs. Au moment de préparer une itération, une équipe peut noter chaque tâche : quelle gravité **si elle n'est
# pas finie à temps**, et quelle probabilité que cela arrive ?

# %%
c22.draw_matrix([(i, p, t(f"c22_st_{name}")) for name, (i, p) in c22.STORIES.items()], t("c22_story_title"), t("c22_story_sub"))

# %% [markdown]
# Le nouveau plan de salle (9) commence le premier jour, à deux. Le contrôle d'accès (6) se découpe en deux tâches. Les points de fidélité
# (3) seront probablement en retard, et ce n'est pas grave : autant le dire tout de suite.
#
# **À quel rythme ?** Le risk storming n'est pas un événement unique. Bons moments : après une fonction importante, avant un pic prévu,
# à la fin d'une itération. Chaque séance porte sur un critère ; on les fait tourner.
#
# **Quand s'en passer ?** Un petit système, facile à réparer, dont une panne ne gêne que trois collègues n'a pas besoin d'un atelier. Et
# si personne n'a le pouvoir de décider d'une dépense, la séance produira surtout de la frustration.
#
# **Limites et perspectives.** On ne trouve que les risques que quelqu'un **peut imaginer**. Deux compléments : provoquer de vraies pannes
# dans un environnement contrôlé pour voir ce qui se passe, et relire les incidents passés, les siens et ceux des autres. Les mesures
# continues du cours 1, elles, disent si les protections tiennent.
#
# > **À retenir.** Invitez des regards différents ; un critère à la fois ; notez **en silence** ; discutez les écarts, sans faire de
# > moyenne ; écoutez d'abord la personne seule et celle qui « ne connaît pas ». Puis chiffrez les réponses, et laissez choisir ceux qui
# > paient. Un risque accepté par écrit est une décision ; un risque ignoré est une surprise.
#
# **Suite :** [exercices](22_exercises.ipynb), puis [chapitre 23, dessiner l'architecture](../23_diagramming/README.md).
