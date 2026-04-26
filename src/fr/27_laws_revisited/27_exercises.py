# %% [markdown]
# # Chapitre 27 - Exercices
#
# [English version](../../en/27_laws_revisited/27_exercises.ipynb)
#
# Dernière série du parcours. La partie A répond aux questions de discussion du livre, reformulées. La partie B propose cinq
# exercices originaux et se termine par un kata complet : prenez une feuille, cherchez, puis seulement après, lisez.
#
# Il n'y a pas de « bonne » réponse à la plupart de ces questions. Il y a des réponses **bien défendues**.
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 27. Les textes,
# figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch27_laws as c27
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, DIV, INK, BG
set_style()

# %% [markdown]
# ## Partie A - Les questions du livre
#
# ### A1. Trois avantages de la bibliothèque
#
# **Énoncé.** Donnez trois avantages génériques d'une bibliothèque partagée sur un service partagé. Faut-il donc toujours la
# choisir ?
#
# **Solution.**
#
# 1. **Rapidité.** Le code s'exécute dans le même processus : pas de réseau, pas de queue de distribution lente.
# 2. **Disponibilité.** Aucune pièce de plus ne peut tomber en panne à l'exécution.
# 3. **Rythme choisi.** Chaque application adopte une nouvelle version quand elle est prête. (On peut ajouter
#    l'exploitation : rien à héberger, rien à dimensionner.)
#
# Non, il ne faut pas toujours la choisir, et c'est le mot « générique » qui trahit le piège. Ces avantages sont vrais
# partout, mais leur **importance** ne l'est pas. Trois langages différents, ou une règle qui doit changer partout le même
# jour, et le service l'emporte malgré ses défauts. Conclure à partir de la liste seule, c'est l'antipattern *Out of Context*.
#
# > **À retenir.** Une liste d'avantages dit ce que l'on gagne. Seul le contexte dit ce que cela vaut.

# %% [markdown]
# ### A2. Le premier corollaire
#
# **Énoncé.** Quel est le premier corollaire de la première loi ? Que demande-t-il de faire concrètement ?
#
# **Solution.** Si l'on croit avoir trouvé une décision sans compromis, c'est très probablement qu'on ne l'a **pas encore**
# identifié. Le corollaire transforme une bonne nouvelle en signal d'alarme.
#
# Concrètement, avant de valider une option « parfaite » :
#
# - demander qui sera **gêné** : l'exploitation, la sécurité, l'équipe voisine, le budget ;
# - demander ce qui devient **plus difficile à changer** ensuite ;
# - interroger quelqu'un qui l'a abandonnée ;
# - se fixer une durée. Si rien ne sort après une vraie recherche, le compromis est peut-être mineur, et l'on avance.
#
# L'exemple type est la réutilisation : l'effort économisé se voit, la coordination ajoutée ne se voit pas.
#
# > **À retenir.** « Je ne vois pas d'inconvénient » décrit celui qui parle, pas la solution.

# %% [markdown]
# ### A3. Pourquoi recommencer l'analyse ?
#
# **Énoncé.** Pourquoi le second corollaire insiste-t-il sur le fait de refaire les analyses de compromis régulièrement ?
#
# **Solution.** Pour trois raisons.
#
# 1. **Le contexte bouge.** Le pic de charge, les équipes, la loi, les outils : les poids d'hier ne sont plus ceux
#    d'aujourd'hui.
# 2. **Une ancienne réponse devient une règle.** « Chez nous, on fait toujours comme cela » : la conclusion survit, les raisons
#    disparaissent.
# 3. **Deux situations qui se ressemblent diffèrent souvent sur un détail décisif.** Les frais de vente et le code QR sont tous
#    deux « du code à partager », avec des verdicts opposés.
#
# Recommencer ne veut pas dire douter en permanence. On garde le tableau et l'ADR, on relit les hypothèses, et l'on ne rouvre
# que si l'une d'elles est tombée.
#
# > **À retenir.** On réutilise la **méthode**, pas la conclusion.

# %% [markdown]
# ### A4. Une gamme plutôt que deux camps
#
# **Énoncé.** Pourquoi les décisions d'architecture se comprennent-elles mieux sur une gamme que comme des choix binaires ?
#
# **Solution.**
#
# - Les options réelles sont **intermédiaires** : une base commune découpée en schémas, des services de domaine, un appel
#   synchrone avec repli asynchrone.
# - Une gamme rend la discussion plus calme. On ne demande plus « pour ou contre les microservices ? » mais « jusqu'où
#   découper, et pourquoi pas un cran de plus ? ».
# - Elle permet d'**avancer par étapes** : on peut se déplacer d'un cran, mesurer, puis recommencer.
# - Elle révèle les vraies décisions d'architecture : celles où chaque position a des conséquences sérieuses.
#
# *La limite* : quelques choix sont bel et bien binaires. Un message est chiffré ou ne l'est pas ; une loi s'applique ou non.
# Et même sur une gamme, il faut finir par **poser le curseur**.
#
# > **À retenir.** Remplacez « lequel ? » par « où, entre les deux ? ».

# %% [markdown]
# ## Partie B - Exercices originaux
#
# ### B1. Le compromis disparu
#
# **Énoncé.** Trois phrases entendues chez Backbeat. Pour chacune, trouvez le compromis passé sous silence, et la question à
# poser.
#
# 1. « Mettons un cache devant le catalogue : c'est plus rapide, point final. »
# 2. « Avec un modèle de données unique pour toute l'entreprise, on parlera enfin tous la même langue. »
# 3. « On automatise tous les contrôles, comme cela plus personne n'aura à relire. »
#
# **Rappel.** Premier corollaire : si le compromis ne se voit pas, il reste à le chercher.
#
# **Solution.**
#
# | Phrase | Ce qui se paie | La question à poser |
# |---|---|---|
# | Le cache | des informations périmées, et un démarrage à vide qui frappe la base d'un coup | « Combien de temps un prix faux est-il acceptable ? » |
# | Le modèle unique | chaque changement devient une négociation ; un « billet » n'a pas le même sens pour la vente et pour l'accès | « Qui devra donner son accord pour ajouter un champ ? » |
# | Tout automatiser | des règles à entretenir, de fausses alertes, et des problèmes nouveaux qu'aucune règle ne décrit | « Quel est le dernier problème trouvé par une relecture humaine ? » |
#
# **Vérification.** Une bonne question a une réponse qui peut **faire changer d'avis**. Relisez les vôtres avec ce filtre.
#
# > **À retenir.** « Point final », « enfin » et « plus personne » sont les mots qui annoncent un compromis oublié.

# %% [markdown]
# ### B2. Partager ou copier : tracer la frontière
#
# **Énoncé.** Reprenez le modèle du cours 1 : écrire un code coûte 40 heures, 60 s'il est partagé ; un changement coûte
# 4 heures, plus 3 heures de vérification par équipe si le code est partagé. (a) Combien de changements par an faut-il pour
# que le partage coûte plus cher, selon le nombre d'équipes et la part concernée par chaque changement ? (b) Quand le partage
# gagne-t-il toujours ?
#
# **Rappel.** Pour $n$ équipes et une part $p$ concernée, avec $k$ changements :
#
# $$
# \text{partagé} = 60 + k\,(4 + 3n) \qquad \text{copié} = 40n + 4\,k\,p\,n
# $$
#
# **Solution.** On égalise les deux coûts : $k^* = \dfrac{40n - 60}{4 + 3n - 4pn}$ quand le dénominateur est positif. S'il est
# négatif ou nul, le partage ne perd jamais.

# %%
teams, parts = [2, 3, 4, 6, 8, 12, 15], [0.1, 0.2, 0.4, 0.6, 0.8, 1.0]
limit = np.array([[c27.reuse_break_even(consumers=n, concerned=p) for p in parts] for n in teams])
fig, ax = plt.subplots(figsize=(9.4, 4.8))
ax.imshow(np.minimum(limit, 60), cmap=DIV, vmin=0, vmax=60, aspect="auto")
for (i, j), v in np.ndenumerate(limit):
    ax.text(j, i, "+" if v > 60 else fmt(v, 0), ha="center", va="center", fontsize=11, color=BG if v > 50 or v < 8 else INK)
ax.set_xticks(range(len(parts)), [f"{100 * p:.0f}" for p in parts])
ax.set_yticks(range(len(teams)), teams)
ax.set_xlabel(t("c27_x_even_x"))
ax.set_ylabel(t("c27_x_even_y"))
ax.grid(False)
ax.tick_params(length=0)
title(ax, t("c27_x_even_title"), t("c27_x_even_sub"))
fig.tight_layout()
plt.show()
for n, p in ((8, 0.2), (8, 1.0), (3, 0.2)):
    v = c27.reuse_break_even(consumers=n, concerned=p)
    case = t("c27_x_case", n=n, p=fmt(p, 0, pct=True))
    print(t("c27_x_even", case=case, n=t("c27_x_per_year", n=fmt(v, 0)) if np.isfinite(v) else t("c27_x_never")))

# %% [markdown]
# **Lecture.** (a) Teinte ambrée : le partage devient vite un mauvais calcul. Teinte verte : il reste rentable longtemps. Le bas
# et la droite de la carte favorisent le partage : beaucoup d'équipes, et des changements qui concernent presque tout le monde.
# En haut à gauche, deux ou trois équipes aux besoins différents : copiez sans honte.
#
# (b) Le partage gagne toujours si $4pn \ge 4 + 3n$. Pour huit équipes, il faut $p \ge 87{,}5\,\%$.
#
# **Vérification.** Pour $n = 8$ et $p = 0{,}2$ : $k^* = 260 / (28 - 6{,}4) \approx 12$. C'est bien la valeur du cours et de la
# première ligne imprimée.
#
# > **À retenir.** La question n'est pas « ce code est-il identique ? » mais « **changera-t-il pour les mêmes raisons ?** ».

# %% [markdown]
# ### B3. Jusqu'où le verdict tient-il ?
#
# **Énoncé.** Pour les frais de vente, le service l'emporte sur la bibliothèque. Un collègue conteste vos poids. Pour chaque
# critère, calculez la valeur du poids qui ferait basculer le verdict, les autres restant fixes. Votre décision est-elle
# solide ?
#
# **Rappel.** Chaque critère vaut $+1$ (bibliothèque) ou $-1$ (service), multiplié par son poids. Le verdict bascule quand la
# somme passe par zéro.
#
# **Solution.** Il suffit d'isoler le poids cherché : il doit compenser exactement la somme des autres.

# %%
for case in ("fees", "qr"):
    print("---", t("c27_c_" + case))
    for factor, weight in zip(c27.FACTORS, c27.CONTEXTS[case]):
        flip = c27.flip_weight(factor, c27.CONTEXTS[case])
        shown = t("c27_x_none") if flip is None else fmt(flip, 0)
        print(t("c27_x_flip", factor=t("c27_f_" + factor), w=weight, f=shown))

# %% [markdown]
# **Lecture.** Pour les frais, il faudrait que l'urgence tombe de 5 à 1, ou que la rapidité monte de 1 à 5. Aucun de ces
# déplacements n'est un simple désaccord d'une unité : **la décision est solide**. Pour le code QR, il faudrait un poids de 13 sur
# une échelle qui s'arrête à 5 : aucun critère ne peut, seul, renverser le verdict.
#
# **Vérification.** Avec l'urgence à 1, la somme des frais vaut $-4 - 1 + 1 + 1 + 2 + 1 = 0$. C'est bien le point d'équilibre.
#
# *Ce que le calcul ne voit pas* : deux poids qui bougent ensemble, et surtout un critère que personne n'a écrit.
#
# > **À retenir.** Ne défendez pas vos poids, défendez l'**écart** qui les sépare du point de bascule. La discussion devient
# > plus courte.

# %% [markdown]
# ### B4. Poser le curseur
#
# **Énoncé.** Backbeat veut ajouter une **recommandation de concerts**. Pour chaque décision, dessinez une échelle entre les deux
# extrêmes, placez un curseur et donnez une raison. (a) Calcul en temps réel ou une fois par nuit. (b) Équipe dédiée ou travail
# réparti. (c) Données copiées ou lues chez les autres.
#
# **Rappel.** Troisième loi. Une position sans raison n'est qu'un avis.
#
# **Solution (une possibilité).**
#
# | Décision | Extrême gauche | Extrême droit | Position proposée | Pourquoi |
# |---|---|---|---|---|
# | (a) Fraîcheur | une fois par nuit | à chaque clic | **plutôt à gauche** : calcul nocturne, puis on retire les concerts complets à l'affichage | les goûts changent lentement, les places disponibles très vite |
# | (b) Équipe | travail réparti | équipe dédiée | **au milieu** : deux personnes prêtées pour trois mois | on ignore encore si l'idée plaît ; une équipe permanente serait prématurée |
# | (c) Données | lues à la source | toutes copiées | **plutôt à droite** : copie des achats, sans noms ni adresses | ne pas charger la base des ventes ; ne pas répandre de données personnelles |
#
# **Vérification.** Pour chaque ligne, dites ce qui ferait glisser le curseur. Pour (a) : des spectateurs qui viennent pour
# la première fois, sans historique. Leur goût ne se découvre que pendant la visite, ce qui pousse vers le temps réel.
#
# > **À retenir.** Remarquez (a) : couper la décision en deux (goûts, disponibilité) a évité de choisir un compromis moyen
# > pour les deux.

# %% [markdown]
# ### B5. Kata final : la tournée sans réseau
#
# **Énoncé.** Backbeat signe une tournée : 40 soirs, dans des lieux provisoires (champs, hangars, plages) où **le réseau
# mobile tombe** quand la foule arrive. Il faut contrôler 15 000 entrées en 90 minutes, avec 25 lecteurs. Un billet ne doit
# servir qu'une fois. Un billet annulé une heure avant ne doit pas passer. Le budget : trois développeurs, quatre mois.
#
# Produisez : (1) les trois caractéristiques motrices et leur mesure, (2) les composants, (3) un style et une topologie,
# (4) un ADR, (5) deux risques et une fonction d'aptitude.
#
# **Rappel.** La méthode du cours 2 : écouter, découper, choisir, écrire, contrôler.
#
# **Solution (une réponse possible).**
#
# **(1) Écouter.** Un petit calcul d'abord : 15 000 entrées en 90 minutes, soit environ 2,8 par seconde, donc **9 secondes par
# personne et par lecteur**. La charge est faible ! Ce n'est donc pas un problème d'élasticité.
#
# | Caractéristique | Mesure |
# |---|---|
# | Disponibilité sans réseau | un lecteur isolé continue de contrôler pendant 4 heures |
# | Intégrité | un billet utilisé deux fois est refusé, ou au pire signalé en moins d'une minute quand le réseau revient |
# | Réactivité | réponse en moins de 0,5 seconde |
#
# **(2) Découper.** *Contrôler une entrée*, *Tenir la liste locale*, *Synchroniser*, *Signaler les doublons*. Les deux premiers
# vivent sur place, les autres font le lien.

# %%
d = Diagram(13, 6, title=t("c27_x_kata_title"), subtitle=t("c27_x_kata_sub"), scale=0.9)
d.zone(2.9, 2.75, 5.2, 4.3, t("c27_x_tour"), kind="accent")
d.zone(10.4, 2.75, 4.6, 4.3, t("c27_x_central"), kind="primary")
scanner = d.box(1.6, 3.5, t("c27_x_scan"), w=1.8, h=0.9, kind="accent")
local = d.db(4.2, 3.5, t("c27_x_local"), w=1.9, h=1.1)
sync = d.box(4.2, 1.45, t("c27_x_sync"), w=1.9, h=0.9, kind="accent")
access = d.box(10.4, 1.45, t("c27_x_tickets"), w=2.6, h=0.9, kind="primary", bold=True)
sales = d.box(10.4, 3.7, t("c27_m_sales"), w=2.6, h=0.9, kind="primary")
d.arrow(scanner, local)
d.arrow(sync, local, src="top", dst="bottom")
d.arrow((5.15, 1.62), (9.1, 1.62), ls="--")
d.arrow((9.1, 1.28), (5.15, 1.28), ls="--")
d.arrow(sales, access, ls="--")
d.text(11.6, 2.6, t("c27_x_events"), fontsize=9, fontstyle="italic")
d.show()

# %% [markdown]
# **(3) Choisir.** Sur place, un petit programme **autonome** ; au centre, rien de neuf ou presque : un abonné de plus aux
# événements de Ventes. On reste donc dans le style existant. C'est ici que l'architecture du chapitre 19 rapporte ce qu'elle a
# coûté : Ventes publie déjà ses événements, et n'a pas
# une ligne à changer.
#
# **(4) Écrire.**
#
# | ADR 40 | Contrôler les entrées avec une liste locale |
# |---|---|
# | **Contexte** | le réseau mobile tombe au moment de l'affluence ; un spectateur ne peut pas attendre dehors |
# | **Décision** | chaque lecteur porte la liste signée du soir ; les entrées et les annulations se synchronisent par messages |
# | **Pourquoi** | entre bloquer tout le monde et laisser passer un rare doublon, l'organisateur choisit le doublon |
# | **On accepte** | pendant une coupure, un même billet peut passer à **deux** lecteurs ; une annulation tardive peut être ignorée |
# | **Écartées** | contrôle en ligne (s'arrête avec le réseau) ; réseau local entre lecteurs (meilleur, mais du matériel à installer 40 fois) |
# | **À rouvrir si** | plus de 0,5 % de doublons sur un soir, ou si les lieux fournissent un réseau fiable |
#
# **(5) Contrôler.** *Risques* : une liste périmée chargée le matin (alerte si elle a plus de deux heures) ; un lecteur volé
# (liste sans noms, effacée après minuit). *Fonction d'aptitude* : dans la chaîne de livraison, couper le réseau d'un lecteur simulé
# et vérifier que 600 billets sont encore contrôlés, chacun en moins de 0,5 seconde.
#
# **Vérification.** Trois lois, trois questions. Le compromis principal est-il **nommé** (disponibilité contre intégrité) ? Le
# **pourquoi** se lit-il sans vous ? Les positions **intermédiaires** ont-elles été cherchées ? (Le réseau local entre lecteurs en
# est une : elle gagnerait sans doute dans un lieu permanent.)
#
# > **À retenir.** Votre réponse est différente ? Tant mieux. Comparez les compromis, pas les dessins. Puis échangez avec
# > quelqu'un : un kata seul est un exercice, un kata à plusieurs est un entraînement.

# %% [markdown]
# ## Pour finir
#
# Vous avez parcouru 27 chapitres, trois architectures de Backbeat et beaucoup de tableaux de compromis. Il reste un
# exercice, le plus important, et il n'est pas dans ce dépôt : choisissez **une décision de votre propre système**, et écrivez en
# sept lignes pourquoi elle a été prise. Si personne ne le sait plus, vous venez de trouver où commencer.
#
# **Retour :** [cours 1](27_lecture_1_three_laws_revisited.ipynb), [cours 2](27_lecture_2_backbeat_journey.ipynb), ou
# [le tout premier chapitre](../01_introduction/README.md), qui se relit d'un autre œil.
