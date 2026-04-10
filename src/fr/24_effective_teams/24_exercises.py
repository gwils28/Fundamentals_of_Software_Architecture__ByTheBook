# %% [markdown]
# # Chapitre 24 - Exercices
#
# [English version](../../en/24_effective_teams/24_exercises.ipynb)
#
# La partie A répond aux questions de discussion du livre (reformulées). La partie B propose des exercices
# originaux sur Backbeat : **énoncé, rappels, solution, vérification, à retenir**.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A4 | Questions du livre | personnalités, implication, signaux, listes |
# | B1 | Quelle présence pour l'application mobile ? | cinq facteurs |
# | B2 | Découper 60 développeurs | perte de processus |
# | B3 | Jusqu'à quand accepter du renfort ? | loi de Brooks |
# | B4 | Liste, procédure ou machine ? | listes de contrôle |
# | B5 | Écrire un contrôle qui raccourcit une liste | automatisation |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import ast
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch24_teams as c24
from archkit.plotting import set_style, title, BLUE, GREEN, AMBER, INK2
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Quels sont les trois types de personnalité d'architecte, et quelles limites chacun crée-t-il ?**
#
# Le **contrôleur** décide de tout : ses limites sont trop serrées. L'**architecte de salon** (l'absent) reste trop loin
# du code : ses limites sont trop lâches. L'**architecte efficace** pose des limites adaptées à l'équipe et lève les
# obstacles. Ce sont des postures plus que des caractères : on peut glisser de l'une à l'autre dans la même semaine.
#
# **A2. Quels sont les cinq facteurs qui déterminent le niveau d'implication ?**
#
# La **familiarité** des membres entre eux, la **taille** de l'équipe, son **expérience**, la **complexité** du projet et
# sa **durée**. Une équipe soudée, petite, confirmée, sur un projet simple et court a peu besoin de l'architecte.
#
# **A3. Citez trois signes d'une équipe devenue trop grande.**
#
# La **perte de processus** (conflits de fusion, coordination qui dévore le temps), l'**ignorance pluraliste** (unanimité
# de façade), la **responsabilité diluée** (des tâches tombent entre deux chaises). Le premier se mesure dans
# l'historique du code, les deux autres s'observent en réunion.
#
# **A4. Donnez trois listes de contrôle utiles à une équipe de développement.**
#
# **Code terminé** (exceptions avalées, journal écrit, conventions du projet), **tests** (caractères spéciaux, bornes,
# champs absents, cas extrêmes), **mise en production** (configuration, nouvelles bibliothèques, migrations de base).
# Dans les trois, tout point vérifiable par une machine doit finir dans la machine.

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - Quelle présence pour l'application mobile ?
#
# **Énoncé.** L'équipe de l'application mobile compte 9 développeurs. La moitié ont déjà travaillé ensemble, 30 % sont
# expérimentés, le projet est assez simple (0,3 sur 1) et dure 8 mois. a) Quelle posture recommande le score ? b) Le
# directeur ajoute la vente hors ligne : la complexité monte à 0,9. Et maintenant ? c) Que feriez-vous vraiment ?
#
# **Rappels.** Chaque facteur va de -20 à +20 en ligne droite. En dessous de -33 : en retrait. Au-dessus de +33 : guider de
# près. Entre les deux : faciliter.

# %%
for complexity in (0.3, 0.9):
    scores = c24.involvement(c24.Team(known=0.5, size=9, senior=0.3, complexity=complexity, months=8))
    for factor, value in scores.items():
        print(t("c24_x_score", f=t("c24_f_" + factor).replace("\n", " "), v=fmt(value, 0)))
    total = sum(scores.values())
    print("=>", t("c24_x_total", v=fmt(total, 0), p=t("c24_p_" + c24.posture(total))), "\n")

# %% [markdown]
# **Solution.** a) Le total est proche de zéro : **faciliter**, c'est-à-dire être là sans diriger. b) Il gagne 24 points, sans
# changer de zone. c) La vente hors ligne est justement le genre de décision (que faire de deux billets vendus pour le même
# siège ?) que des débutants ne devraient pas affronter seuls. On reste facilitateur au quotidien, et l'on s'implique
# **fortement sur ce seul sujet**.
#
# **Vérification.** Complexité : $-20 + 40 \times 0{,}3 = -8$, puis $-20 + 40 \times 0{,}9 = +16$. L'écart est bien de 24.
#
# > **À retenir.** Le score dose la présence *moyenne*. La présence réelle se concentre là où une erreur coûte cher.
#
# ### Exercice B2 - Découper 60 développeurs
#
# **Énoncé.** À l'étape « festival », Backbeat compte 60 développeurs. Avec le modèle du cours (30 heures utiles, 1 heure par
# collègue de l'équipe, 1 lien entre chaque paire d'équipes), quelle taille d'équipe donne le plus d'heures utiles ? Pourquoi
# ne pas faire des équipes de deux ?
#
# **Rappels.** Une équipe de $s$ personnes a $s(s-1)/2$ liens internes. $k$ équipes ont $k(k-1)/2$ liens entre elles.

# %%
sizes = np.arange(2, 31)
useful = np.array([c24.weekly_output(60, team=s) for s in sizes])
fig, ax = plt.subplots(figsize=(8.8, 4))
ax.plot(sizes, useful, color=BLUE, marker="o")
ax.scatter([sizes[useful.argmax()]], [useful.max()], marker="D", s=100, color=GREEN, zorder=4)
ax.set(xlabel=t("c24_x_split_x"), ylabel=t("c24_x_split_y"), ylim=(0, 1800))
title(ax, t("c24_x_split_title"), t("c24_x_split_sub"))
fig.tight_layout()
plt.show()
for s in (2, 5, 10, 20):
    teams = -(-60 // s)
    print(t("c24_x_split_row", s=s, k=teams, c=teams * c24.channels(s), o=fmt(c24.weekly_output(60, team=s), 0)))

# %% [markdown]
# **Solution.** Le sommet se trouve vers 5 personnes, avec une plage confortable de 4 à 8. Avec des équipes de deux, il y a 30
# équipes et 435 paires d'équipes à coordonner : la perte s'est déplacée de l'intérieur vers l'extérieur.
#
# Le modèle suppose un seul lien par paire d'équipes. Si l'architecture est emmêlée, chaque paire en demande dix, et le
# découpage n'apporte plus rien. **C'est l'architecture qui fixe le prix des liens entre équipes.**
#
# **Vérification.** À la main, pour 12 équipes de 5 : $60 \times (30 - 4) = 1\,560$, moins $2 \times 66 = 132$, soit 1 428 heures.
#
# > **À retenir.** On ne supprime pas la coordination, on choisit où la placer. Découper les équipes sans découper le code ne
# > fait que la cacher.
#
# ### Exercice B3 - Jusqu'à quand accepter du renfort ?
#
# **Énoncé.** Le projet de 24 semaines du cours a une équipe de 6. Le directeur offre 4 personnes. Jusqu'à quelle semaine
# faut-il accepter, si elles rejoignent la même équipe ? Comparez trois durées d'apprentissage : 2, 8 et 12 semaines.
#
# **Rappels.** `finish_week(join, extra, ramp=...)` donne la semaine de fin. Sans renfort : 24.

# %%
weeks = np.arange(0, 25)
fig, ax = plt.subplots(figsize=(8.8, 4.2))
for ramp, color, xy in ((2, GREEN, (8.4, 3.9)), (8, BLUE, (5.4, 1.9)), (12, AMBER, (0.1, -1.7))):
    gain = np.array([24 - c24.finish_week(s, 4, ramp=ramp) for s in weeks])
    ax.plot(weeks, gain, color=color, marker="o", ms=4)
    ax.text(*xy, t("c24_x_be_ramp", n=ramp), color=color)
    good = weeks[gain > 1e-6]
    print(t("c24_x_be_row", n=ramp, w=good.max() if len(good) else t("c24_x_be_never")))
ax.axhline(0, color=INK2, lw=1.2, ls="--")
ax.set(xlabel=t("c24_brooks_x"), ylabel=t("c24_x_be_y"), xlim=(-0.5, 24.5), ylim=(-3.6, 6.5))
title(ax, t("c24_x_be_title"), t("c24_x_be_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Avec 8 semaines d'apprentissage, la limite est la semaine 10. Avec 2 semaines, on peut accepter jusqu'à la
# semaine 20. Avec 12 semaines, il faut refuser dès la semaine 4.
#
# La conclusion pratique n'est donc pas « jamais de renfort », mais : **que pouvons-nous faire pour raccourcir
# l'apprentissage ?** Une documentation à jour, des modules indépendants, un environnement installé en une heure déplacent
# la limite de dix semaines.
#
# **Vérification.** Les trois courbes finissent à zéro en semaine 24 : un renfort qui arrive à la fin ne change plus rien.
#
# > **À retenir.** Bien ranger son architecture, c'est aussi se donner le droit de recruter tard.
#
# ### Exercice B4 - Liste, procédure ou machine ?
#
# **Énoncé.** Pour chaque situation, choisissez : liste de contrôle, procédure, automatisation, ou rien.
#
# 1. Créer la base d'un nouveau festival : schéma, puis droits, puis données, puis vérification.
# 2. Avant de fusionner : journal d'audit écrit, message d'erreur compréhensible, cas « salle complète » essayé.
# 3. Vérifier que le code est bien formaté.
# 4. Faire sa saisie d'heures du vendredi, que personne n'oublie jamais.
# 5. Avant l'ouverture d'un festival : contact de la banque joignable, seuils d'alerte relevés, page d'attente prête.
#
# **Rappels.** Des étapes dépendantes font une procédure. Une tâche fréquente et jamais oubliée n'a pas besoin de liste.

# %%
cases = [(["schema", "rights", "data", "check"], [("schema", "rights"), ("rights", "data"), ("data", "check")], ()),
         (["audit", "message", "full house"], [], ()),
         (["format"], [], ("format",)),
         (["bank contact", "thresholds", "waiting page"], [], ("thresholds",))]
for number, case in zip((1, 2, 3, 5), cases):
    print(number, t("c24_kind_" + c24.kind_of_list(*case)))

# %% [markdown]
# **Solution.** 1 : **procédure**, et même un script. 2 : **liste de contrôle**. 3 : **machine**. 4 : **rien**, la liste serait du
# bruit. 5 : **liste de contrôle**, dont un point (les seuils) peut devenir automatique.
#
# **Vérification.** La règle programmée retrouve les réponses 1, 2, 3 et 5. Elle ne sait pas répondre « rien » : savoir qu'une
# tâche n'est jamais oubliée demande de connaître l'équipe.
#
# > **À retenir.** Une liste coûte de l'attention, la ressource la plus rare de l'équipe. Réservez-la à ce qui est
# > indépendant, important et oubliable.
#
# ### Exercice B5 - Écrire un contrôle qui raccourcit une liste
#
# **Énoncé.** Après un incident, l'équipe ajoute à sa liste : « ne pas utiliser l'heure locale du serveur, toujours préciser le
# fuseau ». (Un concert à Tokyo a été annoncé la veille.) Remplacez ce point par du code : signalez tout appel à
# `datetime.now()` sans argument.
#
# **Rappels.** `ast.walk` parcourt le code ; un appel est un nœud `ast.Call` avec `func`, `args` et `keywords`.

# %%
def naive_dates(source):
    calls = [n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Call)]
    return [c.lineno for c in calls
            if ast.unparse(c.func).endswith("datetime.now") and not (c.args or c.keywords)]

sample = """opens = datetime.now()
closes = datetime.now(tz=venue.timezone)
printed = dt.datetime.now()
"""
print(sample, naive_dates(sample))

# %% [markdown]
# **Solution.** Le contrôle signale les lignes 1 et 3, et laisse passer la ligne 2. Placé dans l'intégration continue, il
# permet de rayer le point de la liste.
#
# **Limite.** Il ne voit pas `now = datetime.now; now()`. Un contrôle simple qui attrape l'essentiel vaut mieux qu'une ligne
# de plus que personne ne lit.
#
# **Vérification.** On l'a vu signaler deux fautes et ignorer un appel correct : les deux sens sont testés.
#
# > **À retenir.** Une bonne liste **rétrécit**. Chaque incident y ajoute un point ; chaque point est une demande adressée à
# > la machine.
#
# **Retour aux cours :** [cours 1](24_lecture_1_boundaries_and_involvement.ipynb),
# [cours 2](24_lecture_2_team_size_and_checklists.ipynb).
