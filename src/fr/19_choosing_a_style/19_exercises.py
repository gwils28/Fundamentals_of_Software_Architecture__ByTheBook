# %% [markdown]
# # Chapitre 19 - Exercices
#
# [English version](../../en/19_choosing_a_style/19_exercises.ipynb)
#
# La partie A répond aux questions de discussion que le livre pose pour ce chapitre (reformulées ici). La partie B
# propose des exercices originaux, qui suivent le plan **énoncé, rappels, solution, vérification, à retenir**.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A4 | Questions du livre | données, démarche, distribution, analyses |
# | B1 | Faire varier la tolérance du regroupement | quantum |
# | B2 | Kata : Radio Backbeat | le moins cher qui suffit, forme du problème |
# | B3 | Kata : des bracelets de paiement sans réseau | architecture distribuée |
# | B4 | L'addition d'un hybride | coût, point d'égalité |
# | B5 | Truquer un tableau de notes | critères corrélés |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import styles
from archkit import ch19_choosing as c19
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, label_line, GREEN, BLUE, AMBER, INK, NEUTRAL
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. En quoi l'architecture des données influence-t-elle le choix du style ?**
#
# De trois façons.
#
# - **Elle limite les séparations possibles.** Des services qui écrivent dans les mêmes tables ne se déploient pas
#   vraiment séparément : un changement de schéma les touche tous. Si l'on ne peut pas séparer les données, mieux vaut un
#   style qui assume le partage (monolithe modulaire, services sur une base commune).
# - **Elle fixe le volume des échanges.** Plus les données sont séparées, plus il faut les copier ou les demander par le
#   réseau, et plus la cohérence immédiate devient difficile.
# - **Elle vient souvent du passé.** Une base déjà utilisée par d'autres applications est une contrainte à respecter ou
#   un chantier à financer. La découvrir après avoir choisi le style coûte cher.
#
# L'influence va aussi dans l'autre sens : choisir des microservices impose de séparer les données.
#
# **A2. Quelles étapes suit-on pour déterminer le style, la répartition des données et la communication ?**
#
# 1. Analyser le domaine : parcours et composants logiques.
# 2. Analyser les caractéristiques, et retenir les quelques-unes qui comptent.
# 3. Vérifier si un seul jeu de caractéristiques convient à tous les composants (les **quanta**). Oui : le monolithe
#    est possible. Non : on distribue.
# 4. Choisir le style (ou les styles) qui atteint les niveaux exigés, au regard du coût, de l'équipe et de la forme du
#    problème.
# 5. Décider quel service possède quelle donnée, et comment les données circulent.
# 6. Choisir la communication : synchrone par défaut, asynchrone si nécessaire.
# 7. Revenir en arrière si une réponse contredit une précédente, puis produire la topologie, les décisions écrites et les
#    fonctions d'aptitude.
#
# **A3. Qu'est-ce qui pousse vers une architecture distribuée ?**
#
# Que **différentes parties du système demandent des caractéristiques différentes**. Un monolithe n'offre qu'un seul jeu
# de qualités. Une grande taille, à elle seule, n'est pas une raison suffisante : un gros système aux besoins
# homogènes peut rester un monolithe bien découpé.
#
# **A4. Quelles sont les deux analyses à mener avant de choisir ?**
#
# Celle du **domaine** (ce que le système doit faire : composants logiques et parcours) et celle des
# **caractéristiques d'architecture** (comment il doit se comporter). La première donne les morceaux, la seconde dit
# lesquels peuvent rester ensemble.

# %% [markdown]
# ## Partie B - Exercices
#
# ### Exercice B1 - Faire varier la tolérance du regroupement
#
# **Énoncé.** Dans le cours 1, deux parties de Backbeat sont dans le même groupe si leurs besoins ne diffèrent jamais de
# plus d'**une** étoile. Que se passe-t-il avec une tolérance de 0, 2 et 3 ? Quelle tolérance choisir ?
#
# **Rappels.** `c19.group_parts(tol=...)` renvoie la liste des groupes.

# %%
for tol in range(4):
    groups = c19.group_parts(tol=tol)
    print(tol, "|", len(groups), "|", " / ".join(" + ".join(t(f"c19_part_{p}") for p in g) for g in groups))

# %% [markdown]
# **Solution.** Avec 0, chaque partie est seule : six groupes, soit la pente naturelle vers « un service par
# composant ». Avec 2, seul le Placement reste à part. Avec 3, tout tient dans un bloc.
#
# Il n'y a pas de « bonne » tolérance universelle : elle exprime **combien d'écart on accepte de payer** pour garder
# un système simple. À 2, on accepte par exemple que le Catalogue (tolérance aux pannes : 3) vive avec les Billets (5) ;
# il faudra alors élever tout le groupe à 5. Backbeat choisit 1 parce que ses soixante développeurs forment déjà des
# équipes distinctes : la séparation organisationnelle est payée.
#
# **Vérification.** Le nombre de groupes ne peut que diminuer ou rester égal ici : 6, 3, 2, 1. Le Placement est le
# dernier à rejoindre les autres, ce qui confirme que c'est **le** morceau à sortir en priorité si l'on ne peut en
# sortir qu'un.
#
# > **À retenir.** Quand un résultat dépend d'un réglage, montrez plusieurs réglages. Ce qui reste vrai partout est ce
# > que l'on peut affirmer.
#
# ### Exercice B2 - Kata : Radio Backbeat
#
# **Énoncé.** Backbeat lance une radio en ligne. Chaque nuit, une trentaine d'enregistrements de concerts doivent être
# nettoyés, mis au même volume, découpés en morceaux, transcrits, puis publiés. Une équipe de trois personnes s'en
# occupe. Elle veut pouvoir ajouter une étape facilement et tester chaque étape seule. Personne n'attend devant un
# écran. Quel style ?
#
# **Rappels.** Choisissez deux à quatre besoins moteurs, gardez les styles qui suffisent, prenez le moins cher, puis
# regardez la forme du problème.

# %%
need = {"simplicity": 4, "testability": 3, "evolvability": 3}
gap = {s: c19.missing(need, styles.ratings(s)) for s in styles.STYLES}
order = sorted(styles.STYLES, key=lambda s: (gap[s], styles.cost(s)))
fig, ax = plt.subplots(figsize=(9, 4.4))
ax.barh(range(9), [gap[s] for s in order], color=[GREEN if gap[s] == 0 else NEUTRAL[400] for s in order], height=0.62)
for i, s in enumerate(order):
    ax.text(gap[s] + 0.1, i, t("c19_x_ok") if gap[s] == 0 else gap[s], va="center", color=GREEN if gap[s] == 0 else INK)
    ax.text(8.2, i, "€" * styles.cost(s), va="center", color=AMBER)
ax.set_yticks(range(9), [t(f"style_{s}") for s in order])
ax.invert_yaxis()
ax.set_xlim(0, 9)
ax.set_xlabel(t("c19_x_missing"))
ax.grid(axis="y", visible=False)
title(ax, t("c19_x_ord_title"), t("c19_x_ord_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Le pipeline et le micronoyau suffisent, au même prix. La **forme** tranche : une suite d'étapes que chaque
# enregistrement traverse dans le même ordre, c'est la silhouette du pipeline (chapitre 12). Le micronoyau conviendrait si
# chaque concert demandait un traitement particulier. Un seul jeu de besoins : c'est un monolithe. Les données : les
# fichiers audio passent d'un filtre à l'autre, et une petite base suffit au suivi. Communication : synchrone, dans le
# même processus.
#
# **Vérification.** Trente enregistrements à dix minutes de calcul font 300 minutes, donc cinq heures : une seule machine
# y arrive en une nuit. Avec 300 enregistrements, il faudrait paralléliser l'étape de transcription, et la question
# de la distribution se poserait vraiment.
#
# > **À retenir.** Les mots « traitement de l'audio » et « transcription » évoquent vite le cloud et les événements. Les
# > besoins, eux, décrivent un programme de nuit pour trois personnes.
#
# ### Exercice B3 - Kata : des bracelets de paiement sans réseau
#
# **Énoncé.** Sur un festival de trois jours, 25 000 spectateurs paient au bar avec un bracelet rechargeable. Le réseau
# mobile du site **tombe régulièrement**. Un bar ne peut pas refuser de servir pour cette raison. À la fin, chacun peut
# se faire rembourser son solde. Les organisateurs voudraient aussi des statistiques de vente. Proposez les quanta, les
# données et les communications.
#
# **Rappels.** Un seul jeu de besoins ou plusieurs ? Qui possède le solde ? Que se passe-t-il quand un appel échoue ?

# %%
d = Diagram(12.6, 5.6, title=t("c19_x_wrist_title"), subtitle=t("c19_x_wrist_sub"))
d.zone(3.0, 2.8, 5.4, 4.6, t("c19_x_q0"), kind="accent", ls="-")
d.zone(7.75, 2.8, 3.2, 4.6, t("c19_x_q1"), kind="primary", ls="-")
d.zone(11.05, 2.8, 2.7, 4.6, t("c19_x_q2"), kind="blue", ls="-")
bar = d.person(1.1, 2.8, t("c19_x_bar"))
term = d.box(4.1, 2.7, t("c19_x_term"), w=2.5, h=1.1, kind="accent")
top = d.box(7.75, 4.2, t("c19_x_topup"), w=2.2, h=0.7, kind="primary")
ledger = d.db(7.75, 2.7, t("c19_x_ledger"), w=1.9, kind="primary")
refund = d.box(7.75, 1.05, t("c19_x_refund"), w=2.2, h=0.8, kind="primary")
stats = d.box(11.05, 2.7, t("c19_x_statb"), w=2.0, h=1.0, kind="blue")
d.arrow(bar, term)
d.arrow(term, ledger, t("c19_x_debits"), ls="--")
d.arrow(top, ledger)
d.arrow(refund, ledger)
d.arrow(ledger, stats, ls="--")
d.show()

# %% [markdown]
# **Solution.**
#
# - **Quanta.** Trois jeux de besoins s'opposent. Au bar : répondre en une seconde, même sans réseau. Pour l'argent : ne
#   rien perdre, ne rien inventer. Pour les statistiques : pouvoir changer souvent. Le système est distribué par la
#   **physique** : les bornes sont sur le terrain.
# - **Données.** Le bracelet porte le solde, la borne débite et note chaque opération dans un journal local. Le grand
#   livre central rassemble tout : il fait foi pour les remboursements.
# - **Communication.** Asynchrone entre la borne et le centre : les débits partent quand le réseau revient. Chaque
#   débit porte un numéro unique, pour ne pas être compté deux fois s'il est renvoyé.
# - **Style.** Événements entre bornes, grand livre et statistiques ; un petit service classique pour l'argent. Des
#   microservices n'apporteraient rien à une équipe d'événementiel.
#
# **Le compromis à annoncer.** Tant que les journaux ne sont pas remontés, le solde central est en retard. Un bracelet
# copié pourrait dépenser deux fois : on borne le risque par un plafond hors connexion, par exemple 30 euros. Et le
# remboursement ne s'ouvre que lorsque toutes les bornes ont été relevées.
#
# **Vérification.** Coupez mentalement chaque flèche. Borne vers grand livre : le bar continue. Grand livre vers
# statistiques : personne n'est bloqué. Rechargement vers grand livre : le rechargement s'arrête, ce qui est voulu, car
# on ne crédite pas d'argent sans preuve.
#
# > **À retenir.** « Asynchrone quand c'est nécessaire » : ici, la nécessité n'est pas la charge, c'est le réseau.
#
# ### Exercice B4 - L'addition d'un hybride
#
# **Énoncé.** Un collègue objecte : « Votre hybride a trois styles. Des microservices partout, avec une grille pour
# l'ouverture, seraient moins chers à la longue. » Supposez que le socle représente 60 % du système, l'après-achat 30 % et
# l'ouverture 10 %, que le coût d'un style (1 à 5) s'applique au prorata, et que **chaque style au-delà du premier** ajoute
# une surcharge $s$ (formation, outils, recrutement). À partir de quelle surcharge le collègue a-t-il raison ?
#
# **Rappels.** Coûts : services 2, événements 3, espace 4, microservices 5.

# %%
share = {"core": 0.6, "after": 0.3, "opening": 0.1}
hybrid = sum(share[q] * styles.cost(c19.choose_quantum(q).style) for q in share)
micro = 0.9 * styles.cost("microservices") + 0.1 * styles.cost("space_based")
print(t("c19_x_cost_line", h=fmt(hybrid, 1), m=fmt(micro, 1), o=fmt(micro - hybrid, 1)))

# %% [markdown]
# **Solution.** Hybride : $0{,}6 \times 2 + 0{,}3 \times 3 + 0{,}1 \times 4 = 2{,}5$, plus deux surcharges. Microservices et
# grille : $0{,}9 \times 5 + 0{,}1 \times 4 = 4{,}9$, plus une surcharge. L'égalité est atteinte pour
# $2{,}5 + 2s = 4{,}9 + s$, donc $s = 2{,}4$.
#
# La surcharge d'un style de plus devrait donc dépasser le coût d'un système entier en services (2) pour donner raison
# au collègue. C'est peu probable à soixante développeurs. Pour une équipe de six, où chacun doit tout savoir, l'argument
# mérite d'être pris au sérieux.
#
# **Vérification.** Avec $s = 0$, l'hybride gagne nettement (2,5 contre 4,9) ; avec $s = 3$, il perd (8,5 contre 7,9).
# L'échelle de 1 à 5 est grossière : retenez l'ordre de grandeur, pas la décimale.
#
# > **À retenir.** L'objection était bonne. Y répondre par un calcul simple, avec ses hypothèses affichées, vaut mieux
# > qu'un « on a déjà décidé ».
#
# ### Exercice B5 - Truquer un tableau de notes
#
# **Énoncé.** Quelqu'un veut absolument des microservices. Son tableau contient quatre critères honnêtes : simplicité,
# prix, réactivité, maintenabilité. Il ajoute ensuite « fréquence de livraison », « délai de mise sur le marché »,
# « agilité »... qui ont tous la note de déployabilité. Combien lui faut-il de synonymes pour gagner ?
#
# **Rappels.** `c19.criteria_matrix()` donne les notes, colonnes dans l'ordre de `c19.ALL_CRITERIA`.

# %%
m = c19.criteria_matrix()
column = {c: m[:, i] for i, c in enumerate(c19.ALL_CRITERIA)}
honest = sum(column[c] for c in ("simplicity", "affordability", "responsiveness", "maintainability"))
extra = np.arange(0, 10)
score = np.array([(honest + n * column["deployability"]) / (4 + n) for n in extra])
fig, ax = plt.subplots(figsize=(9.4, 4.4))
for s, color in (("microkernel", AMBER), ("service_based", GREEN), ("microservices", BLUE)):
    line = score[:, styles.STYLES.index(s)]
    ax.plot(extra, line, color=color, marker="o")
    label_line(ax, extra[-1], line[-1], t(f"style_{s}"), color=color, dx=8)
ax.set_xlim(-0.2, 11.6)
ax.set_xticks(extra)
ax.set_xlabel(t("c19_x_cheat_x"))
ax.set_ylabel(t("c19_x_cheat_y"))
title(ax, t("c19_x_cheat_title"), t("c19_x_cheat_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Avec les quatre critères honnêtes, les microservices sont loin derrière (2,25 contre 3,75 pour le
# micronoyau). Ils rejoignent les services au cinquième synonyme, et gagnent seuls à partir du **sixième**. Aucune note
# n'a été falsifiée.
#
# **Vérification.** Services : $14 + 4n$ ; microservices : $9 + 5n$. L'égalité tombe bien à $n = 5$.
#
# **Comment s'en protéger ?** Regrouper les critères qui montent et descendent ensemble ; limiter leur nombre ; fixer la
# liste **avant** de regarder les styles ; demander à chacun quel critère il retirerait.
#
# > **À retenir.** Un tableau de notes peut mentir avec des chiffres tous exacts. Ce n'est pas toujours volontaire : on
# > ajoute naturellement des critères là où l'on a de l'enthousiasme.
#
# **Retour au** [cours 1](19_lecture_1_from_needs_to_shape.ipynb) ou au [cours 2](19_lecture_2_deciding_and_testing.ipynb).
