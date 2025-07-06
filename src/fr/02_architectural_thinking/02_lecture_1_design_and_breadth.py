# %% [markdown]
# # Chapitre 2 - Cours 1 : architecture, conception et largeur de connaissances
#
# [English version](../../en/02_architectural_thinking/02_lecture_1_design_and_breadth.ipynb)
#
# Penser en architecte, ce n'est pas dessiner plus de schémas. C'est regarder un problème sous un autre angle :
# *qu'est-ce qui sera difficile à changer ? quelles solutions n'avons-nous pas envisagées ? que perdons-nous en
# choisissant celle-ci ?* Ce premier cours traite les deux premières questions. Le second traite la troisième.
#
# Plan :
# 1. Architecture ou conception ? Une gamme et trois critères
# 2. Mesurer l'effort : qui s'appuie sur ce que je change ?
# 3. La pyramide des connaissances
# 4. Pourquoi la largeur compte plus que la profondeur, et jusqu'où
# 5. L'homme des cavernes congelé
# 6. Vingt minutes par jour
# 7. Le radar personnel
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 2. Les
# textes, figures, données et simulations de ce notebook sont originaux.*

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import backbeat
from archkit import ch02_thinking as c2
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, INK2, NEUTRAL, RED
set_style()

# %% [markdown]
# ## 1. Architecture ou conception ?
#
# **Le problème.** Chez Backbeat, un développeur veut changer le format du code-barres imprimé sur les billets.
# Est-ce une décision d'architecture ? La question n'est pas théorique : elle dit *qui* doit être consulté, et
# *combien de temps* il est raisonnable d'y consacrer.
#
# **L'intuition.** Dans une maison, le nombre d'étages relève de l'architecture, la couleur des murs de la
# décoration. Entre les deux, il y a la cloison que l'on peut abattre un week-end, à condition qu'elle ne porte
# rien. Le logiciel est plein de ces cloisons.
#
# **Les trois critères.** Richards et Ford proposent trois questions. Plus la réponse est « beaucoup », plus la
# décision relève de l'architecture.
#
# | Critère | Question à se poser | Plutôt conception | Plutôt architecture |
# |---|---|---|---|
# | Portée stratégique | Combien de réflexion, de personnes, d'années ? | seul, en dix minutes | plusieurs équipes, pour longtemps |
# | Effort | Combien coûte un changement d'avis ? | une heure | plusieurs mois |
# | Poids des compromis | Que perd-on avec chaque option ? | presque rien | beaucoup, quel que soit le choix |
#
# Notons huit décisions de Backbeat de 0 à 10 sur chaque critère.

# %%
c2.spectrum_figure()

# %% [markdown]
# **Lecture.** Le grand point est la moyenne des trois critères, le trait gris montre leur dispersion.
#
# - En bas et en haut, les trois critères sont d'accord. Personne ne débattra de la couleur du bouton, et
#   personne ne passera aux microservices un vendredi soir.
# - Le **code-barres** est le cas instructif. Ses compromis sont modestes (4), donc on le classerait volontiers
#   en « conception ». Mais les lecteurs de billets de toutes les salles s'appuient sur ce format : changer
#   d'avis coûte cher (9). *Un détail devient une question d'architecture quand d'autres en dépendent.*
# - Le **framework des pages de vente** est au milieu. Le livre ne dit pas qu'il faut trancher : il dit que la
#   position sur la gamme aide à choisir qui décide.
#
# > **À quoi sert la gamme ?** Près de la conception, l'équipe décide seule. Près de l'architecture, on écrit la
# > décision et on consulte. Au milieu, on décide *ensemble*. Un architecte qui remonte tout vers lui devient un
# > goulot ; un architecte qui laisse passer le code-barres le regrette longtemps.
#
# **Limites.** Les notes sont subjectives. Leur rôle n'est pas de donner un résultat exact, mais de rendre les
# désaccords visibles : si vous notez 3 là où votre collègue note 9, vous venez de trouver le vrai sujet de la
# réunion.
#
# ## 2. Mesurer l'effort : qui s'appuie sur ce que je change ?
#
# Martin Fowler a popularisé une formule : l'architecture, ce sont les choses difficiles à changer. D'où vient
# cette difficulté ? En grande partie des **dépendances**. Dans le graphe des modules de Backbeat, comptons,
# pour chaque module, ceux qui l'appellent (il faudra les adapter) et ceux qui en dépendent indirectement (il
# faudra les retester).

# %%
ripple = c2.ripple(backbeat.graph())
names = sorted(ripple, key=lambda n: (sum(ripple[n]), ripple[n][0]))
direct, indirect = (np.array([ripple[n][k] for n in names]) for k in (0, 1))
fig, ax = plt.subplots(figsize=(9, 4.2))
ax.barh(range(len(names)), direct, color=GREEN, label=t("c2_ripple_direct"))
ax.barh(range(len(names)), indirect, left=direct, color=NEUTRAL[300], label=t("c2_ripple_indirect"))
ax.set_yticks(range(len(names)), [t("bb_" + n) for n in names])
ax.set_xlabel(t("c2_ripple_x"))
ax.set_xticks(range(0, 6))
ax.grid(axis="y", visible=False)
ax.legend(loc="lower right")
title(ax, t("c2_ripple_title"), t("c2_ripple_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Modifier l'interface du Catalogue oblige à adapter 3 modules et à en retester 2 : plus de la
# moitié de l'application. Modifier Rapports ne dérange personne. La même modification technique (renommer un
# champ, par exemple) est donc de la conception dans Rapports, et presque de l'architecture dans Catalogue.
#
# **Une conséquence pratique.** L'effort n'est pas une fatalité. En plaçant un contrat stable devant le
# Catalogue, on rend son intérieur facile à changer. C'est une idée que nous allons creuser au chapitre 3 :
# **bien découper, c'est transformer des décisions d'architecture en décisions de conception.**
#
# ## 3. La pyramide des connaissances
#
# Passons à la deuxième question : quelles solutions n'avons-nous pas envisagées ? On ne peut choisir que parmi
# ce que l'on connaît. Le livre range tout le savoir technique dans une pyramide à trois étages :
#
# - **ce que je sais faire** : je l'utilise, je peux dépanner un collègue ;
# - **ce que je connais sans savoir le faire** : je sais que cela existe, à quoi cela sert, dans quel cas y
#   penser. Par exemple, je sais qu'une grille de données en mémoire absorbe des pics, sans en avoir jamais
#   installé une ;
# - **ce dont j'ignore l'existence** : l'étage de loin le plus grand, et le plus gênant, puisqu'on ne peut même
#   pas chercher ce dont on ignore le nom.

# %%
fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
c2.pyramid(axes[0], known=0.34, aware=0.16, main=t("c2_pyr_dev"))
c2.pyramid(axes[1], known=0.20, aware=0.52, main=t("c2_pyr_archi"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** La hauteur du sommet est la **profondeur** technique : à quel point je maîtrise mes sujets. La
# largeur, prise à la base de l'étage du milieu, est la **largeur** technique : combien de sujets je suis capable
# de citer à bon escient.
#
# Deux choses changent quand on devient architecte. Le sommet se tasse : toute compétence demande de l'entretien,
# et l'on ne peut pas tout entretenir. L'étage du milieu s'élargit : c'est là que se trouvent les options à
# proposer. Ce renoncement est difficile, car on a souvent été promu *grâce à* sa profondeur.
#
# Deux dérives guettent :
#
# - **vouloir rester expert de tout** : on s'épuise, et l'on finit moyen partout ;
# - **se croire encore expert** : la connaissance a vieilli, l'assurance est restée intacte.
#
# ## 4. Pourquoi la largeur compte plus, et jusqu'où
#
# « La largeur compte plus » : est-ce vrai, ou est-ce une belle formule ? Construisons un petit modèle pour le
# mettre à l'épreuve.
#
# - Il existe 60 techniques. Pour chaque problème, chacune convient plus ou moins bien (note au hasard entre
#   0 et 1).
# - Une personne dispose d'un **budget d'apprentissage fixe**, qu'elle répartit sur $b$ techniques.
# - Elle ne peut choisir que parmi ces $b$ techniques, et elle les juge avec une erreur d'autant plus grande
#   qu'elle les connaît mal.
# - L'**architecte** choisit, puis une équipe réalise. Le **développeur** choisit et réalise seul : le résultat
#   dépend alors aussi de sa maîtrise.
#
# L'erreur de jugement suit $\sigma / \sqrt{h}$, où $h$ est le nombre d'heures par technique, et la maîtrise
# $1 - e^{-h/10}$. Ces formes et leurs paramètres sont inventés ; seule l'allure des courbes nous intéresse.

# %%
breadths = np.array([1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 30, 40, 60])
values = np.array([c2.breadth_value(b, np.random.default_rng(1)) for b in breadths])
fig, ax = plt.subplots(figsize=(9, 4.4))
for k, (key, color, label_at) in enumerate((("choose", GREEN, (45, 0.80)), ("build", BLUE, (26, 0.38)))):
    ax.plot(breadths, values[:, k], color=color, marker="o")
    best = values[:, k].argmax()
    ax.scatter(breadths[best], values[best, k], s=170, facecolors="none", edgecolors=AMBER, lw=2, zorder=5)
    ax.text(*label_at, t(f"c2_brd_{key}"), color=color, ha="center", va="center", fontsize=9.5)
ax.set_xscale("log")
ax.set_xticks([1, 2, 3, 5, 8, 12, 20, 30, 60], ["1", "2", "3", "5", "8", "12", "20", "30", "60"])
ax.minorticks_off()
ax.set_ylim(0, 0.9)
ax.set_xlabel(t("c2_brd_x"))
ax.set_ylabel(t("c2_brd_y"))
title(ax, t("c2_brd_title"), t("c2_brd_sub"))
fig.tight_layout()
plt.show()
print(t("c2_p_choose", a=fmt(values[0, 0]), b=fmt(values[6, 0]), c=fmt(values[-1, 0]), d=fmt(values[2, 1])))

# %% [markdown]
# **Lecture.** Les cercles ambrés marquent les maximums.
#
# - Pour **choisir** (vert), passer d'une technique à cinq ou huit change tout : la valeur monte de 0,50 à 0,76.
#   L'expert d'une seule technique la propose pour tous les problèmes, qu'elle convienne ou non.
# - Pour **choisir et construire seul** (bleu), l'optimum est bien plus à gauche, vers 3 techniques. Le
#   développeur a donc raison d'approfondir : ce n'est pas le même métier.
# - Au-delà d'une vingtaine de techniques, la courbe verte **redescend**. À force de tout survoler, on ne sait
#   plus distinguer ce qui convient. *La largeur sans aucun fond ne vaut plus grand-chose.*
#
# Le modèle nuance donc la formule du livre : l'architecte doit être large, mais assez profond pour juger. Il
# ignore d'ailleurs un point important : on peut **demander** à un expert. Connaître l'existence d'une solution,
# et une personne qui la maîtrise, suffit souvent.
#
# | | Profondeur | Largeur |
# |---|---|---|
# | Avantage | on construit vite et bien, on dépanne | on voit plusieurs solutions, on évite la solution réflexe |
# | Inconvénient | se périme, pousse à tout résoudre avec le même outil | superficielle : risque de juger sur une réputation |
# | Priorité quand | on réalise | on choisit pour les autres |
# | Le bon garde-fou | regarder dehors de temps en temps | garder un ou deux sujets profonds, faire des prototypes |
#
# ## 5. L'homme des cavernes congelé
#
# Le livre décrit un travers savoureux : l'architecte qui, à chaque projet, revient à *sa* vieille frayeur. Ses
# auteurs l'appellent l'**homme des cavernes congelé** (*frozen caveman*) : il s'est figé le jour où il a été
# échaudé.
#
# Chez Backbeat, un club a perdu sa connexion un soir, il y a des années. La salle s'est énervée, le patron a
# appelé. Depuis, chaque réunion s'arrête sur la même question : « **et si un club perd sa connexion ?** »
# Comparons ce qui fait peur et ce qui coûte. Le coût attendu d'un risque est sa fréquence annuelle multipliée
# par le coût d'un incident.

# %%
by_fear = sorted(c2.RISKS, key=lambda r: -c2.RISKS[r][2])
by_cost = sorted(c2.RISKS, key=lambda r: -c2.exposure(r))
fig, ax = plt.subplots(figsize=(10.5, 4.4))
for name in c2.RISKS:
    a, b = by_fear.index(name), by_cost.index(name)
    color = RED if b - a >= 3 else (GREEN if a - b >= 2 else NEUTRAL[400])
    ax.plot([0, 1], [a, b], color=color, lw=2.6, marker="o", ms=9)
    ax.text(-0.04, a, t(f"c2_risk_{name}"), ha="right", va="center", fontsize=9.5)
    cost = fmt(c2.exposure(name), 1 if c2.exposure(name) < 1 else 0)
    ax.text(1.04, b, t("c2_risk_cost", name=t(f"c2_risk_{name}"), v=cost), va="center", fontsize=9.5)
ax.text(0, -0.75, t("c2_fear_left"), ha="center", color=INK2, fontweight="bold")
ax.text(1, -0.75, t("c2_fear_right"), ha="center", color=INK2, fontweight="bold")
ax.set_xlim(-0.75, 1.95)
ax.set_ylim(5.5, -1.1)
ax.axis("off")
title(ax, t("c2_fear_title"), t("c2_fear_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** La connexion d'un club est première dans les peurs et **dernière** dans les coûts : 0,4 millier
# d'euros par an (une fois tous les vingt ans, 8 000 euros). La livraison ratée, dont on parle peu, coûte
# 48 000 euros par an, parce qu'elle arrive tous les mois.
#
# > **Attention à la conclusion hâtive.** Un coût attendu faible n'autorise pas à ignorer un risque dont une seule
# > occurrence tuerait l'entreprise : une moyenne ne dit rien de la survie. Et l'expérience d'un incident vécu est
# > précieuse. Ce qui est figé, ce n'est pas de poser la question, c'est de ne jamais mettre à jour la réponse.
#
# **Un antidote.** Transformer la phrase « et si... ? » en deux nombres, même grossiers : combien de fois par an,
# et combien cela coûte. Le chapitre 22 en fait une méthode.
#
# ## 6. Vingt minutes par jour
#
# Comment élargir ses connaissances quand on travaille déjà à plein temps ? Les auteurs suivent une règle simple :
# **au moins vingt minutes par jour** consacrées à découvrir quelque chose, de préférence le matin, *avant*
# d'ouvrir sa messagerie. Une fois le premier message lu, la journée appartient aux autres.
#
# Vingt minutes sur 220 jours de travail font 73 heures par an, soit environ deux semaines. Comparons trois
# rythmes, en supposant qu'il faut 2 heures pour découvrir un sujet, et que la moitié est oubliée au bout d'un an.

# %%
rhythms = {
    "daily": (GREEN, lambda day: 1 / 3),
    "block": (BLUE, lambda day: 220 / 3 / 5 if day < 5 else 0),
    "conf": (AMBER, lambda day: 8 if day < 3 else 0),
}
fig, ax = plt.subplots(figsize=(9.5, 4.4))
for name, (color, hours) in rhythms.items():
    years, topics = c2.topics_known(hours)
    ax.plot(years, topics, color=color, label=t(f"c2_min_{name}"))
    last = topics[years > 3]
    print(t("c2_p_topics", name=t(f"c2_min_{name}"), low=fmt(last.min(), 0), high=fmt(last.max(), 0),
            mean=fmt(last.mean(), 0)))
ax.set_xlabel(t("c2_min_x"))
ax.set_ylabel(t("c2_min_y"))
ax.set_ylim(0, 95)
ax.set_xticks(range(5))
ax.legend(loc="upper left", ncols=3, columnspacing=1.2, handlelength=1.4)
title(ax, t("c2_min_title"), t("c2_min_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** La courbe verte plafonne : on apprend autant que l'on oublie. **Sans entretien, il n'y a pas
# d'acquis**, seulement un niveau de croisière.
#
# Le modèle réserve une surprise. À nombre d'heures égal, une semaine intensive (bleu) donne en moyenne *autant*
# que l'habitude quotidienne : elle monte plus haut, puis redescend. La régularité n'est donc pas magique en
# elle-même. Son vrai avantage est ailleurs, et le modèle ne le voit pas : **la semaine intensive n'arrive
# jamais**. Ce qui se passe réellement ressemble plutôt à la courbe ambrée : trois jours de conférence, puis plus
# rien, et un niveau trois fois plus bas.
#
# **Que lire pendant vingt minutes ?** Le livre cite InfoQ, les fiches DZone et le Technology Radar de
# Thoughtworks. Un bon réflexe : noter dans la journée chaque mot inconnu entendu en réunion, et en élucider un
# seul le lendemain matin. Il passe alors de « j'ignore que cela existe » à « je sais que cela existe ».
#
# ## 7. Le radar personnel
#
# Vingt minutes, oui, mais **sur quoi** ? Sans choix explicite, on suit la mode ou son employeur. On vit aussi
# dans une bulle : autour de soi, tout le monde utilise la même technologie, donc elle semble éternelle. Neal Ford
# raconte avoir vu tout un savoir-faire (l'outil Clipper) perdre sa valeur en peu de temps.
#
# Thoughtworks publie un *Technology Radar* en quatre quarts et quatre anneaux. Le livre propose d'en tenir une
# version personnelle, en adaptant le sens des anneaux :
#
# | Anneau | Sens personnel | Ce que j'en fais |
# |---|---|---|
# | Adopter | ce qui m'enthousiasme et que je recommande | je l'utilise, je l'enseigne |
# | Essayer | en cours d'expérimentation active | un prototype, un petit projet sans risque |
# | Évaluer | prometteur, pas encore regardé | une séance de vingt minutes |
# | Éviter | à ne plus commencer, *y compris de mauvaises habitudes* | je m'en éloigne |

# %%
c2.radar_figure()

# %% [markdown]
# **Lecture.** Trois remarques sur ce radar imaginaire :
#
# - chaque quart contient au moins un point à **évaluer** : c'est la réserve pour les prochaines séances ;
# - la **grille en mémoire** (point 4) est là parce que les ouvertures de festival posent problème : un radar utile
#   part des problèmes à venir, pas seulement des nouveautés ;
# - l'anneau **éviter** contient une habitude (les débats de forum), pas seulement des technologies.
#
# Le livre conseille de gérer ce portefeuille comme un portefeuille financier : **diversifier**. Des compétences
# très demandées, sûres mais banales, et quelques paris. L'exercice B3 propose un contrôle automatique de cet
# équilibre.
#
# **Limites et perspectives.** Un radar est une opinion datée. Sans relecture (deux fois par an, par exemple), il
# devient à son tour un homme des cavernes. À l'échelle d'une entreprise, le même outil aide à limiter la
# dispersion ; il peut aussi servir à interdire. Sa valeur tient surtout à la **discussion** qu'il provoque.
#
# > **À retenir.** Architecture et conception forment une gamme ; portée stratégique, effort et poids des compromis
# > disent où l'on se trouve. L'effort vient surtout de ceux qui dépendent de nous. L'architecte échange une part de
# > sa profondeur contre de la largeur, sans la perdre tout à fait. Cette largeur s'entretient : vingt minutes par
# > jour, et un radar pour choisir quoi regarder.
#
# **Suite :** [cours 2, les compromis et la place du code](02_lecture_2_trade_offs_and_coding.ipynb).
