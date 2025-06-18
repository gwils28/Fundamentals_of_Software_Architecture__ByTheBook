# %% [markdown]
# # Chapitre 1 - Exercices
#
# [English version](../../en/01_introduction/01_exercises.ipynb)
#
# La partie A répond aux questions de discussion que le livre pose pour ce chapitre (reformulées ici). La partie
# B propose des exercices originaux sur Backbeat, qui suivent le plan **énoncé, rappels, solution,
# vérification, à retenir**. Cherchez d'abord seul, puis poursuivez la lecture.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A4 | Questions du livre | définition, décisions, attentes, lois |
# | B1 | Classer dix phrases d'un cahier des charges | quatre dimensions |
# | B2 | Prévoir la saturation avant de simuler | premier compromis |
# | B3 | Vérifier une règle par du code | conformité |
# | B4 | Trouver le point de bascule d'une décision | deuxième loi |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import backbeat
from archkit import ch01_intro as c1
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, INK2
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Quelles dimensions faut-il décrire pour définir une architecture ?**
#
# Quatre : les **caractéristiques** (les qualités attendues), les **composants logiques** (le comportement), le
# **style** (la forme générale) et les **décisions** (les règles de construction). Une description à laquelle il
# manque une dimension laisse une question sans réponse. Par exemple, un schéma de services sans les
# caractéristiques ne dit pas pourquoi les services sont séparés.
#
# **A2. En quoi une décision d'architecture diffère-t-elle d'un principe de conception ?**
#
# Une **décision** est une règle : on la respecte ou on la viole, et une exception se demande. « Seul le module
# Paiements appelle la banque. » Un **principe** est une préférence qui guide les cas que la règle ne couvre pas.
# « Préférer les messages asynchrones entre modules quand c'est possible. » Test pratique : si l'on peut écrire
# un contrôle automatique qui répond oui ou non, c'est une décision.
#
# **A3. Quelles sont les huit attentes envers un architecte ?**
#
# Prendre des décisions qui guident, réexaminer l'architecture en continu, suivre les évolutions du secteur,
# vérifier que les décisions sont suivies, connaître des techniques variées, comprendre le métier, animer une
# équipe avec de bonnes qualités humaines, naviguer dans la politique de l'entreprise. Pour les retenir :
# **décider** (3), **savoir** (3), **convaincre** (2).
#
# **A4. Que dit la première loi ?**
#
# Que tout, en architecture, est affaire de compromis. Son usage le plus utile est un réflexe : devant une option
# sans défaut apparent, la bonne question n'est pas « on y va ? » mais « **qu'est-ce que nous n'avons pas vu ?** ».

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - Classer dix phrases
#
# **Énoncé.** Voici des phrases entendues en réunion. À quelle dimension appartient chacune (caractéristique,
# composant, style, décision), ou à aucune ?
#
# 1. « À l'ouverture d'un festival, on passe de 40 à 600 requêtes par seconde. »
# 2. « Il faut pouvoir bloquer un siège pendant dix minutes. »
# 3. « Les modules ne lisent jamais les tables d'un autre module. »
# 4. « On part sur un monolithe modulaire. »
# 5. « Un achat ne doit jamais être perdu, même en cas de panne. »
# 6. « Toute nouvelle dépendance entre modules doit être validée. »
# 7. « Le reversement aux salles se fait tous les lundis. »
# 8. « Le bouton d'achat doit être vert. »
# 9. « Les modules échangeront par événements. »
# 10. « On doit pouvoir corriger un bug et le livrer dans la journée. »
#
# **Rappels.** Caractéristique : une qualité du système. Composant : un comportement. Style : la forme générale.
# Décision : une règle de construction.

# %% [markdown]
# **Solution.**
#
# | # | Dimension | Pourquoi |
# |---|---|---|
# | 1 | Caractéristique | élasticité : absorber une hausse brutale |
# | 2 | Composant | comportement du module Placement |
# | 3 | Décision | règle vérifiable |
# | 4 | Style | forme générale |
# | 5 | Caractéristique | fiabilité et intégrité des données |
# | 6 | Décision | règle de gouvernance |
# | 7 | Composant | comportement du module Reversements |
# | 8 | Aucune | choix d'interface, sans effet sur la structure |
# | 9 | Style *et* décision | décrit la forme ; devient une règle si l'on interdit les appels directs |
# | 10 | Caractéristique | déployabilité et testabilité |
#
# **Vérification.** La phrase 9 est volontairement ambiguë. La question qui tranche : *peut-on la violer ?* Tant
# que l'appel direct reste permis, c'est une orientation ; dès qu'il est interdit, c'est une décision.
#
# > **À retenir.** Les phrases 1, 5 et 10 sont des caractéristiques, mais aucune n'emploie les mots
# > « élasticité » ou « déployabilité ». Traduire le langage du métier fait partie du travail (chapitre 5).
#
# ### Exercice B2 - Prévoir la saturation avant de simuler
#
# **Énoncé.** Dans le cours, 8 achats peuvent être traités en même temps. Un achat dure 200 ms, un e-mail 60 ms.
#
# a) Combien d'achats par seconde le système peut-il absorber si l'e-mail part pendant la requête ? Après ?
# b) Le festival de l'été amènera 34 achats par seconde. Que se passe-t-il dans chaque cas ?
# c) Votre collègue propose de garder l'e-mail dans la requête et d'ajouter 2 processus. Est-ce raisonnable ?
#
# **Rappels.** Un processus occupé pendant $s$ secondes par achat en traite $1/s$ par seconde. Avec $c$
# processus, la capacité est $c/s$. Au-delà, la file s'allonge sans fin.

# %%
inside, after = c1.WEB_WORKERS / (c1.PURCHASE_S + c1.EMAIL_S), c1.WEB_WORKERS / c1.PURCHASE_S
print(t("c1_x_cap", a=fmt(inside, 1), b=fmt(after, 1)))
for rps in (10, 25, 34):
    p95 = [np.percentile(c1.checkout(m, rps, np.random.default_rng(3)).response, 95) for m in ("inside", "after")]
    print(t("c1_x_table", rps=rps, a=fmt(p95[0], 2), b=fmt(p95[1], 2)))

# %% [markdown]
# **Solution.**
#
# a) Pendant : $8 / 0{,}26 \approx 30{,}8$ achats par seconde. Après : $8 / 0{,}20 = 40$.
#
# b) À 34 achats par seconde, la première version est **au-delà** de sa capacité : la file s'allonge tant que
# dure le pic, et l'attente se compte en dizaines de secondes. La seconde tient, avec une charge de 85 %.
#
# c) Oui, si le pic est rare : $10 / 0{,}26 \approx 38{,}5$ achats par seconde suffisent, sans file à exploiter.
# Mais une panne du service d'e-mail continuerait à bloquer les ventes. Le choix dépend donc de ce que l'on
# craint le plus : la charge (deux processus suffisent) ou la panne (il faut découpler).
#
# **Vérification.** La simulation retrouve le calcul : à 10 et 25 achats par seconde, les deux versions
# restent proches ; à 34, seule la seconde reste sous la seconde.
#
# > **À retenir.** Un calcul de deux lignes donne souvent l'ordre de grandeur. La simulation sert ensuite à voir
# > ce que la moyenne cache : l'attente explose *avant* la limite théorique.
#
# ### Exercice B3 - Vérifier une règle par du code
#
# **Énoncé.** Backbeat décide : *seul Commandes a le droit d'appeler Paiements*. Écrivez un contrôle qui liste
# les violations dans le graphe des dépendances. Le graphe actuel est-il conforme ?
#
# **Rappels.** `backbeat.DEPENDENCIES` est une liste de couples (appelant, appelé).

# %%
allowed = {"orders"}
violations = [(a, b) for a, b in backbeat.DEPENDENCIES if b == "payments" and a not in allowed]
for a, b in violations:
    print(t("c1_x_viol", a=t("bb_" + a), b=t("bb_" + b)))

# %% [markdown]
# **Solution.** Le module Reversements appelle Paiements directement. Trois réponses sont possibles :
#
# - **corriger le code** : Reversements passe par Commandes ;
# - **accorder une exception écrite** : Reversements a une bonne raison (rapprocher les encaissements) ;
# - **changer la règle** : elle était trop stricte, par exemple « personne ne *déclenche* un paiement sauf
#   Commandes », et la lecture reste permise.
#
# **Vérification.** Ajoutez un couple `("reporting", "payments")` : le contrôle doit le signaler. Un contrôle
# que l'on n'a jamais vu échouer n'est pas encore un contrôle.
#
# > **À retenir.** Une violation n'est pas forcément une faute du développeur : c'est parfois la règle qui est
# > mal écrite. Sans contrôle, on ne saurait même pas que la question se pose.
#
# ### Exercice B4 - Trouver le point de bascule
#
# **Énoncé.** Avec les notes du cours, et les poids de la tenue des pics et de l'autonomie fixés à 1, à partir de
# quel poids de la simplicité faut-il préférer un seul bloc ? Que répondre à quelqu'un qui affirme que les petits
# services sont « meilleurs » ?
#
# **Rappels.** La note d'une option est la somme des (poids × note).

# %%
weights = np.linspace(0, 4, 401)
fig, ax = plt.subplots(figsize=(8, 4.2))
curves = {}
for (name, s), color in zip(c1.OPTIONS.items(), (BLUE, AMBER, GREEN)):
    curves[name] = (weights * s["simplicity"] + s["peak"] + s["autonomy"]) / (weights + 2)
    ax.plot(weights, curves[name], color=color, label=t(f"c1_opt_{name}"))
winner = [c1.best_option({"simplicity": w, "peak": 1, "autonomy": 1}) for w in weights]
flip = next(w for w, best in zip(weights, winner) if best == "monolith")
ax.axvline(flip, color=INK2, lw=1, ls="--")
ax.set_xlabel(t("c1_x_w_simple"))
ax.set_ylabel(t("c1_x_score"))
ax.legend()
title(ax, t("c1_x_flip_title"), t("c1_x_flip_sub"))
fig.tight_layout()
plt.show()
print(t("c1_x_flip", w=fmt(flip, 1)))

# %% [markdown]
# **Solution.** Par le calcul : un seul bloc vaut $9w + 5$, quelques services $6w + 12$, beaucoup de petits
# services $2w + 18$. Les petits services gagnent tant que $w < 1{,}5$ ; ensuite, quelques services l'emportent
# jusqu'à $9w + 5 = 6w + 12$, soit $w \approx 2{,}3$ ; au-delà, c'est le bloc unique.
#
# À la personne qui affirme que les petits services sont meilleurs, on peut répondre : « **meilleurs tant que la
# simplicité ne pèse pas une fois et demie la tenue des pics. Est-ce notre cas ?** » La discussion passe
# d'une opinion à une priorité.
#
# **Vérification.** Les courbes se croisent bien aux abscisses 1,5 et 2,3 sur la figure.
#
# > **À retenir.** Les notes elles-mêmes sont discutables. L'intérêt de l'exercice n'est pas le chiffre 2,3, mais
# > la question qu'il pose : *qu'est-ce qui nous ferait changer d'avis ?* Une décision dont personne ne connaît le
# > point de bascule n'est pas vraiment comprise.
#
# **Retour au** [cours](01_lecture_1_what_is_architecture.ipynb).
