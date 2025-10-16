# %% [markdown]
# # Chapitre 12 - Cours 2 : goulet, pannes et gouvernance
#
# [English version](../../en/12_pipeline/12_lecture_2_bottleneck_and_governance.ipynb)
#
# Le pipeline du cours 1 fonctionne. Reste à le faire vivre : que se passe-t-il quand les ventes doublent, quand il
# s'arrête à trois heures du matin, quand quelqu'un renomme un champ ?
#
# Plan :
# 1. Le filtre le plus lent donne le rythme
# 2. Dédoubler le goulet
# 3. Des tuyaux qui débordent
# 4. Quand la nuit se passe mal
# 5. Les contrats entre filtres
# 6. Gouverner les rôles
# 7. Une unité ou plusieurs : données et cloud
# 8. Équipes, fiche du style, et quand le choisir
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 12. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch12_pipeline as c12
from archkit import styles
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED, INK2
set_style()

# %% [markdown]
# ## 1. Le filtre le plus lent donne le rythme
#
# Donnons une durée à chaque filtre. « Ajouter le contrat » interroge un autre service : 8 ms. Les autres prennent de 1 à
# 3 ms. Au total, 17 ms par vente. Que gagne-t-on si tous les filtres travaillent en même temps, chacun sur une vente
# différente ?

# %%
c12.draw_gantt()

# %% [markdown]
# **Lecture.** Une couleur par vente. À gauche, cinq ventes durent 5 × 17 = 85 ms. À droite, 49 ms : la première vente met
# toujours 17 ms, puis il en sort une toutes les **8 ms**, la durée du filtre le plus lent.
#
# Deux notions à ne pas confondre :
#
# - la **latence**, le temps qu'une vente passe dans le pipeline : au moins la **somme** des durées ;
# - le **débit**, le nombre de ventes par seconde : limité par la durée du filtre **le plus lent**, le *goulet*.
#
# Travailler en même temps améliore le débit, pas la latence. Accélérer « Découper les lignes » ne changerait rien au
# débit. Tout effort placé ailleurs qu'au goulet est perdu.
#
# ## 2. Dédoubler le goulet
#
# Mettons deux, trois, puis plus d'ouvriers sur « Ajouter le contrat ». La courbe vient d'une simulation, les points d'une
# **vraie exécution** avec des threads et des files, où le travail est remplacé par une pause de la même durée.

# %%
times = list(c12.STAGE_MS.values())
workers = [1, 2, 3, 4, 5, 6]
crews = [[1, 1, 1, w, 1, 1] for w in workers]
fig, ax = plt.subplots(figsize=(8.8, 4.4))
ax.plot(workers, [c12.throughput(times, c) for c in crews], color=GREEN, marker="o", label=t("c12_thr_sim"))
ax.scatter(workers, [c12.run_threads(times, c) for c in crews], color=AMBER, s=70, marker="D", zorder=4,
           label=t("c12_thr_real"))
ax.axhline(1000 / 3, color=INK2, lw=1, ls="--")
ax.text(6.1, 345, t("c12_thr_new"), ha="right", fontsize=9.5, color=INK2)
ax.set(ylim=(0, 400), xlabel=t("c12_thr_x"), ylabel=t("c12_thr_y"))
ax.legend(loc="lower right")
title(ax, t("c12_thr_title"), t("c12_thr_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Un ouvrier : 125 ventes par seconde. Deux : 250, le double. Trois : 333 seulement, et ensuite plus rien. Le
# goulet a **déménagé** : c'est maintenant « Total par salle », avec ses 3 ms. Les points mesurés sont un peu en dessous de
# la courbe : passer d'un thread à l'autre n'est pas gratuit.
#
# Pourquoi des threads suffisent-ils, en Python ? Parce que ce filtre *attend* une réponse. Pour un calcul lourd, il
# faudrait plusieurs processus.
#
# Un filtre se duplique facilement s'il est **sans mémoire**. « Total par salle » additionne : deux copies donneraient
# deux totaux partiels, qu'il faudrait réunir. C'est possible, et c'est exactement le principe de MapReduce, mais il faut
# le prévoir. L'exercice B3 montre ce qui arrive quand on l'oublie.
#
# ## 3. Des tuyaux qui débordent
#
# Devant le goulet, les ventes s'accumulent. Un tuyau sans limite les garde toutes en mémoire. Un tuyau **limité** bloque
# le filtre d'avant quand il est plein : c'est la **contre-pression**.

# %%
free, capped = c12.bounded_run(times), c12.bounded_run(times, capacity=20)
grid = np.linspace(0, free[1].max(), 400)
fig, ax = plt.subplots(figsize=(8.8, 4.2))
for (enter, leave), color, key in ((free, RED, "free"), (capped, GREEN, "cap")):
    ax.plot(grid / 1000, c12.pipe_content(enter, leave, 3, grid), color=color, label=t(f"c12_bp_{key}"))
ax.set(xlabel=t("c12_bp_x"), ylabel=t("c12_bp_y"))
ax.legend(loc="upper right")
title(ax, t("c12_bp_title"), t("c12_bp_sub"))
fig.tight_layout()
plt.show()
print(t("c12_bp_print", a=fmt(free[1].max() / 1000, 1), b=fmt(capped[1].max() / 1000, 1)))

# %% [markdown]
# **Lecture.** Sans limite, 750 ventes sur 1 000 attendent au plus fort. Avec une limite de 20, la durée totale est la même,
# 8,0 s : les filtres rapides n'avaient rien à gagner à prendre de l'avance.
#
# Ce résultat suppose des durées régulières. Si elles varient beaucoup, un tuyau trop court laisse parfois le goulet sans
# travail et ralentit l'ensemble. Et si la source ne peut pas attendre (des clients en direct), la contre-pression
# remonte jusqu'à eux : il faut alors une vraie file, ou refuser une partie des demandes.
#
# ## 4. Quand la nuit se passe mal
#
# Le livre insiste sur ce risque : une fois lancé, un pipeline est difficile à arrêter proprement et à reprendre. Trois
# questions se posent avant d'écrire la première ligne.
#
# | Question | Réponse simple | Réponse plus solide |
# |---|---|---|
# | Un enregistrement est mauvais | tout arrêter | l'écarter dans un tuyau de rejets, et alerter au-delà d'un seuil |
# | Le contrat ne répond pas | tout arrêter | réessayer, puis écarter |
# | Le programme s'arrête à 3 h | tout recommencer | reprendre au dernier point de sauvegarde |
#
# La troisième mérite un calcul. Le travail d'une grosse nuit dure 3 heures, et il doit être fini dans les 6 heures avant
# l'ouverture des bureaux. Comparons les deux stratégies.

# %%
rates = np.linspace(0, 0.8, 41)
fig, ax = plt.subplots(figsize=(8.8, 4.4))
for parts, color, key, y in ((1, RED, "restart", 8.4), (12, GREEN, "save", 2.3)):
    ax.plot(rates, [c12.night_hours(r, parts=parts) for r in rates], color=color)
    ax.text(0.5, y, t(f"c12_err_{key}"), color=color, fontsize=10, ha="center")
ax.axhline(6, color=INK2, lw=1, ls="--")
ax.text(0.005, 6.2, t("c12_err_limit"), color=INK2, fontsize=9.5)
ax.set(ylim=(0, 13), xlabel=t("c12_err_x"), ylabel=t("c12_err_y"))
title(ax, t("c12_err_title"), t("c12_err_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Avec une interruption toutes les deux heures (0,5 par heure), tout recommencer prend 7 heures en moyenne :
# on manque l'ouverture. Avec une sauvegarde tous les quarts d'heure, 3,4 heures. Sans interruption, les sauvegardes
# coûtent 11 minutes.
#
# Deux précautions. Ce sont des moyennes : une nuit donnée peut être bien pire. Et reprendre signifie que certains
# enregistrements passeront **deux fois** : l'étape finale doit le supporter, par exemple en remplaçant le reversement de la
# salle au lieu de l'ajouter. On dit qu'elle est **idempotente**. Sans cela, Backbeat paierait deux fois le même club.
#
# ## 5. Les contrats entre filtres
#
# Les filtres ne se connaissent pas, mais ils dépendent des **champs** qui circulent. Chaque filtre de Backbeat déclare ce
# qu'il lit et ce qu'il ajoute. On peut donc vérifier la chaîne sans traiter une seule vente. Un collègue renomme le
# champ `amount` en `price` à la sortie de `parse`.

# %%
renamed = c12.Filter(c12.parse.fn, "transformer", needs=["line"], gives=["sale", "venue", "price", "channel"])
broken = c12.Pipeline([renamed if f is c12.parse else f for f in c12.settlement.filters])
print(t("c12_con_ok", x=c12.check_contracts(c12.settlement) or t("c12_none")))
print(t("c12_con_bad", x=", ".join(name for name, _ in c12.check_contracts(broken))))
c12.draw_contracts(broken, t("c12_con_title"), t("c12_con_sub"))

# %% [markdown]
# **Lecture.** Lisez de haut en bas, dans le sens du flux. Un champ doit être ajouté (vert foncé) avant d'être lu (vert
# clair). Les trois cases rouges attendent `amount`, que plus personne ne fournit. Le contrôle le dit en un instant ; la
# production l'aurait dit à trois heures du matin.
#
# Remarquez aussi `add_terms` : il n'est pas touché, bien qu'il soit au milieu. Moins un filtre lit de champs,
# mieux il se porte.
#
# ## 6. Gouverner les rôles
#
# Le risque le plus courant est le filtre **surchargé** : un transformateur qui, « tant qu'on y est », écarte aussi des
# lignes. Le livre conseille d'**étiqueter** chaque filtre avec son type (une annotation en Java, un attribut en C#, un
# décorateur en Python). L'étiquette n'empêche rien, mais elle rappelle l'intention à celui qui modifie le code. Il ajoute
# qu'un contrôle automatique du rôle est difficile à écrire.
#
# On peut tout de même en faire une partie : passer quelques lignes d'essai et **observer**. Un testeur ne doit pas
# modifier l'enregistrement ; un transformateur doit rendre un enregistrement pour chacun reçu.

# %%
def tidy_and_check(r):
    r["venue"] = r["venue"].title()
    return r["amount"] is not None


def share_or_skip(r):
    return c12.compute_share.fn(r) if r["amount"] else None


overloaded = (c12.read_sales | c12.parse | c12.Filter(tidy_and_check, "tester") | c12.is_valid | c12.add_terms
              | c12.Filter(share_or_skip, "transformer") | c12.total_by_venue)
sample = [f"{line.split(';')[0]};{line.split(';')[1].lower()};{';'.join(line.split(';')[2:])}"
          for line in c12.sales_lines(300)]
for pipeline in (c12.settlement, overloaded):
    print(t("c12_shape", x=t("c12_yes" if c12.check_shape(pipeline) else "c12_no")))
for name, what in c12.check_roles(overloaded, sample):
    print(t("c12_misdeed", name=name, what=t(f"c12_{what}")))

# %% [markdown]
# **Lecture.** Les deux pipelines ont la bonne *forme*. Mais le second contient deux filtres qui sortent de leur rôle, et
# l'essai les trouve. Limite : le contrôle ne voit que ce que l'échantillon provoque. Sans vente gratuite dans les 300
# lignes, le second serait passé inaperçu.
#
# L'autre dérive à surveiller est la **communication dans les deux sens** : un filtre qui rappelle le précédent pour lui
# demander une précision. Si le besoin est réel, c'est que le découpage est mauvais, ou que le problème n'est pas un
# pipeline.
#
# ## 7. Une unité ou plusieurs : données et cloud
#
# Presque tous les pipelines sont livrés en un seul bloc. Mais comme les filtres ne partagent rien, chacun peut
# devenir une unité séparée.

# %%
c12.draw_deployments()

# %% [markdown]
# **Données.** Un pipeline peut n'avoir qu'une base, ou en avoir plusieurs : ici, les ventes à l'entrée, les contrats pour
# l'enrichissement, les reversements à la sortie. La règle utile : un filtre qui a besoin d'une base est le **seul** à la
# connaître.
#
# **Cloud.** La version du bas correspond bien aux fonctions à la demande : un filtre, une fonction, et un service
# d'orchestration qui les enchaîne (AWS Step Functions, par exemple). Mais chaque tuyau devient un trajet réseau.

# %%
batches = np.array([1, 2, 5, 10, 20, 50, 100, 200, 500])
fig, ax = plt.subplots(figsize=(9, 4.4))
ax.axhline(c12.minutes_for(100_000, 8), color=BLUE, lw=2)
ax.plot(batches, c12.minutes_for(100_000, 8, 5, batches), color=RED, marker="o")
ax.plot(batches, c12.minutes_for(100_000, 3, 5, batches), color=GREEN, marker="o")
ax.text(500, 11.9, t("c12_hop_one"), color=BLUE, fontsize=10, ha="right")
ax.text(1.35, 20.5, t("c12_hop_many"), color=RED, fontsize=10)
ax.text(5.5, 6.8, t("c12_hop_copies"), color=GREEN, fontsize=10)
ax.set(xscale="log", ylim=(0, 24), xlabel=t("c12_hop_x"), ylabel=t("c12_hop_y"))
ax.set_xticks(batches, [str(b) for b in batches])
ax.minorticks_off()
title(ax, t("c12_hop_title"), t("c12_hop_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Une seule unité met 13,3 minutes. Répartir en envoyant les ventes une par une prend 21,7 minutes : le réseau
# coûte et rien n'est gagné. Regrouper par 100 ramène au point de départ. Le gain n'arrive que si l'on **duplique** le
# goulet : 5,1 minutes avec trois copies et des lots de 100.
#
# Mais trois ouvriers dans une seule unité donnaient déjà ce résultat (partie 2). Répartir se justifie quand un filtre doit
# monter en charge bien au-delà d'une machine, quand on ne veut payer que la nuit, ou quand une panne doit rester isolée.
#
# ## 8. Équipes, fiche du style, et quand le choisir
#
# | Type d'équipe | Avec un pipeline |
# |---|---|
# | Alignée sur un flux | idéal : le pipeline *est* le flux, une équipe le suit de bout en bout |
# | Facilitatrice | branche un filtre d'essai à côté d'un filtre existant, sans gêner la nuit |
# | Sous-système compliqué | prend en charge le filtre difficile (détection de fraude, par exemple) |
# | Plateforme | fournit l'ordonnancement, la surveillance, les reprises |

# %%
styles.scorecard("pipeline", compare="layered")

# %% [markdown]
# **Comment lire ces notes.** Cercles bleus : l'architecture en couches.
#
# - **Coût minimal, simplicité 4/5** : peu de pièces, un seul sens de lecture.
# - **Modularité 2/5** : comme pour le monolithe modulaire, c'est une force relative. Un filtre se remplace facilement, mais
#   tout est livré ensemble.
# - **Testabilité et évolutivité 3/5** : tester un filtre revient à lui donner une entrée et à regarder la sortie.
# - **Déployabilité 2/5** : un cran de plus que les couches, mais c'est toujours un bloc.
# - **Réactivité 3/5**, **scalabilité, élasticité, tolérance aux pannes 1/5** : notes de la version en un seul bloc. Avec des
#   filtres répartis et des tuyaux asynchrones, elles montent, et le coût aussi.
#
# Le partitionnement est **technique** : les filtres sont rangés par type de traitement, pas par domaine. Notre pipeline
# entier, lui, appartient au domaine Reversements : le style décrit l'intérieur, pas la place dans l'entreprise.
#
# | Choisir un pipeline si | Chercher ailleurs si |
# |---|---|
# | étapes distinctes, ordonnées, toujours dans le même sens | allers-retours entre étapes |
# | échanges de fichiers, extraction et chargement de données, traitement de mesures | parcours qui change selon mille conditions |
# | budget et délai serrés | forte élasticité ou résistance aux pannes, sans vouloir répartir |
# | étapes à réutiliser dans plusieurs chaînes | utilisateur qui dialogue avec chaque étape |
#
# **Alternatives.** Si le chemin dépend du cas (remboursement, litige, échange), empiler des testeurs complique tout :
# l'architecture **pilotée par les événements** (chapitre 15) est faite pour cela. Si les règles varient d'une salle à
# l'autre, le **micronoyau** (chapitre 13) convient mieux.
#
# **Perspectives.** L'idée est partout : compilateurs, traitement d'images, préparation de données pour l'apprentissage
# automatique, outils comme Apache Camel, chaînes d'intégration continue. Elle s'emboîte aussi volontiers dans un autre
# style : chez Backbeat, ce pipeline est l'intérieur d'un module du monolithe du chapitre 11.
#
# > **À retenir.** Le débit d'un pipeline est celui de son filtre le plus lent ; en le dédoublant, on déplace le goulet. Un
# > tuyau doit avoir une limite. Les pannes se préparent avant : rejets, sauvegardes, dernière étape idempotente. Les
# > contrats entre filtres et la forme de la chaîne se vérifient par du code. Répartir les filtres n'accélère rien en
# > soi : c'est la duplication du goulet qui accélère.
#
# **Suite :** [exercices](12_exercises.ipynb), puis [chapitre 13, le micronoyau](../13_microkernel/README.md).
