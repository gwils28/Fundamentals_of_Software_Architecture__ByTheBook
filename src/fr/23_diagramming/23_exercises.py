# %% [markdown]
# # Chapitre 23 - Exercices
#
# [English version](../../en/23_diagramming/23_exercises.ipynb)
#
# La partie A répond aux questions de discussion du livre (reformulées). La partie B propose des exercices
# originaux sur Backbeat : **énoncé, rappels, solution, vérification, à retenir**. Prenez une feuille : ici, on
# dessine.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A4 | Questions du livre | attachement, C4, tirets, titre et légende |
# | B1 | À chacun sa vue | choisir le bon schéma |
# | B2 | Des tirets mal lus | conséquence d'une convention ignorée |
# | B3 | Réparer un schéma avec un relecteur automatique | règles de dessin |
# | B4 | Détecter un schéma périmé | schéma comme code |
# | B5 | Dessiner un contexte | C4, niveau 1 |

# %%
from archkit.i18n import set_lang, t
set_lang("fr")
import matplotlib.pyplot as plt
from archkit import ch23_diagramming as c23
from archkit.plotting import set_style, title, COLORS, INK2
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Qu'est-ce que l'attachement irrationnel à l'artefact, et pourquoi compte-t-il quand on documente une
# architecture ?**
#
# C'est la tendance à défendre un objet en proportion du temps passé à le fabriquer, et non de sa valeur. Pour un
# schéma, l'effet est vicieux : plus il est beau, moins son auteur accepte de le corriger, *et moins les autres
# osent le critiquer*. Or c'est au début, quand on se trompe le plus, qu'il faut pouvoir tout changer. D'où la
# règle : d'abord des dessins jetables, ensuite, quand les idées ont cessé de bouger, un outil soigné.
#
# **A2. Quels sont les quatre C de C4 ?**
#
# **Contexte** (le système vu de l'extérieur, avec ses utilisateurs et ses voisins), **Conteneurs** (ce qui
# s'exécute ou stocke des données : applications, bases, files), **Composants** (les blocs à l'intérieur d'un
# conteneur), et **Code**, que le livre appelle *Class* (les classes). À ne pas confondre avec les « 4 C » du
# chapitre 25, qui parlent de communication.
#
# **A3. Que signifie un trait en tirets entre deux composants ?**
#
# Une communication **asynchrone** : l'émetteur dépose un message et continue sans attendre. Le trait plein indique
# un appel **synchrone** : l'appelant attend la réponse. La différence n'est pas graphique : elle dit si une panne
# à droite arrête ce qui se trouve à gauche.
#
# **A4. Pourquoi faut-il toujours un titre et une légende ?**
#
# Le **titre** dit quelle question le schéma traite ; sans lui, le lecteur juge le dessin sur ce qu'il ne montre
# pas. La **légende** fixe le sens des formes, couleurs et traits ; sans elle, chacun l'invente. Et un schéma
# voyage : dans six mois, il sera collé dans une présentation, loin de son auteur. Ce qui n'est pas écrit dessus
# est perdu.

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - À chacun sa vue
#
# **Énoncé.** Quel schéma montreriez-vous à chacune de ces personnes ? Un seul par personne.
#
# 1. La directrice commerciale, qui demande : « avec quels partenaires partageons-nous des données ? »
# 2. L'exploitant, qui prépare la surveillance de l'ouverture du festival.
# 3. Une développeuse qui rejoint l'équipe Commandes lundi.
# 4. Un développeur qui cherche pourquoi des clients sont parfois débités sans recevoir de billet.
# 5. Le groupe acheteur, qui veut savoir quels métiers s'arrêtent si l'on ferme un centre de données.
#
# **Rappels.** C4 zoome du système vers le code ; la séquence montre l'ordre et l'attente ; ArchiMate relie métier et
# technique.

# %% [markdown]
# **Solution.**
#
# | # | Vue | Pourquoi |
# |---|---|---|
# | 1 | Contexte (C4, niveau 1) | les partenaires sont ses voisins ; aucun détail technique |
# | 2 | Conteneurs (niveau 2) | chaque boîte est une chose à surveiller, chaque trait une panne possible |
# | 3 | Composants de Commandes (niveau 3), après un rappel du niveau 2 | elle va modifier l'intérieur de cette boîte |
# | 4 | Séquence | le bug est dans **l'ordre** : débit accepté, puis événement non émis |
# | 5 | Vue de type ArchiMate | elle seule relie une machine à un métier |
#
# **Vérification.** Pour chaque ligne, essayez de répondre à la question avec la vue du dessus. Si la réponse vient
# aussi facilement, votre choix est discutable ; s'il manque une information, il est justifié.
#
# > **À retenir.** On ne choisit pas un schéma selon ce que l'on sait, mais selon **la question du lecteur**.
#
# ### Exercice B2 - Des tirets mal lus
#
# **Énoncé.** Sur le schéma des conteneurs, les étapes qui suivent l'achat (billets, e-mails, reversements,
# rapports) sont en tirets. La légende a été coupée à l'impression, et une nouvelle équipe code tout en appels
# synchrones. Quel temps de réponse obtient-elle, au lieu de quel temps ?
#
# **Rappels.** Durées moyennes en millisecondes : commande 20, placement 25, paiement 180, billets 45,
# notifications 60, reversements 35, rapports 90. Des appels synchrones successifs s'additionnent.

# %%
fig, ax = plt.subplots(figsize=(9.6, 3.4))
names = c23.DURING + c23.AFTER
colors = dict(zip(names, COLORS + [INK2]))
for y, reading in enumerate(("right", "wrong")):
    x = 0
    for name, ms in c23.purchase_ms(reading).items():
        ax.barh(y, ms, left=x, color=colors[name], height=0.55)
        if reading == "wrong":
            ax.text(x + ms / 2, y + 0.33, t("bb_" + name), ha="left", fontsize=8, rotation=35, color=INK2)
        x += ms
    ax.text(x + 6, y, f"{x} ms", va="center", fontsize=11, fontweight="bold")
ax.set_yticks([0, 1], [t("c23_x_read_right"), t("c23_x_read_wrong")])
ax.set(xlabel=t("c23_x_wait_x"), xlim=(0, 520), ylim=(-0.4, 2.0))
title(ax, t("c23_x_wait_title"), t("c23_x_wait_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Lecture correcte : $20 + 25 + 180 = 225$ ms. Lecture fautive : $225 + 45 + 60 + 35 + 90 = 455$ ms, soit
# deux fois plus. Et ce n'est pas le pire : la vente dépend maintenant de sept services au lieu de trois. Si
# les rapports tombent en panne, plus personne n'achète.
#
# **Vérification.** Avec des services disponibles 99,9 % du temps, sept en série donnent $0{,}999^7 \approx 99{,}3$ %,
# contre $0{,}999^3 \approx 99{,}7$ % pour trois.
#
# > **À retenir.** Une légende absente n'est pas un défaut de présentation : c'est un défaut d'architecture en
# > attente.
#
# ### Exercice B3 - Réparer un schéma avec un relecteur automatique
#
# **Énoncé.** Voici un schéma, décrit par du texte. Le relecteur du cours trouve ses défauts. Corrigez la
# description jusqu'à zéro problème, puis dites ce que le relecteur ne voit pas.
#
# **Rappels.** `Spec(title, key, items, links)` ; un élément est `(nom, forme, couleur)`, un lien
# `(de, vers, fléché ?, trait, texte)` ; `key` liste ce que la légende explique.

# %%
draft = c23.Spec(
    title="Backbeat",
    items=(("Web", "box", "green"), ("Core", "box", "red"), ("Orders DB", "cylinder", "blue"), ("Stats", "box", "green")),
    links=(("Web", "Core", True, "-", ""), ("Core", "Orders DB", False, "-", "")))
web, orders, db, stats = t("c23_n_web"), t("c23_n_orders"), t("c23_x_orders_db"), t("c23_x_stats")
fixed = c23.Spec(
    title=t("c23_x_b3_title"),
    key=("shape", "line", "color"),
    items=((web, "box", "green"), (orders, "box", "green"), (db, "cylinder", "blue"), (stats, "box", "green")),
    links=((web, orders, True, "-", t("c23_x_pays")), (orders, db, True, "-", t("c23_x_stores")),
           (orders, stats, True, "--", t("c23_s_event"))))
for spec in (draft, fixed):
    issues = c23.review(spec)
    print(t("c23_rv_head", name=spec.title, n=len(issues)))
    for rule, detail in issues:
        print("  -", t("c23_rv_" + rule, x=detail))

# %% [markdown]
# **Solution.** Cinq problèmes : pas de légende, « Core » trop vague, une couleur rouge inexpliquée, un lien sans
# direction, « Stats » relié à rien. La version corrigée nomme les éléments par leur métier, garde une couleur par
# nature, oriente tous les liens et explique ses conventions.
#
# **Ce que le relecteur ne voit pas.** Le titre « Backbeat » passe le contrôle alors qu'il ne dit rien. Le
# programme ne sait pas non plus si le schéma est *vrai*, s'il montre trop de choses, ou s'il répond à la question
# du lecteur. Il faut toujours un humain pour cela.
#
# **Vérification.** Le premier appel affiche cinq problèmes, le second zéro.
#
# > **À retenir.** Automatisez le contrôle de forme pour garder l'attention des relecteurs sur le fond.
#
# ### Exercice B4 - Détecter un schéma périmé
#
# **Énoncé.** Le schéma affiché au mur date de l'an dernier. On extrait du code les appels réels entre services.
# Quels liens manquent, quels liens n'existent plus ? Lequel de ces écarts est le plus dangereux ?
#
# **Rappels.** Deux ensembles de liens se comparent avec deux différences : *code moins schéma* et *schéma moins code*.

# %%
forgotten, stale = c23.drift(c23.WALL, c23.CODE)
for a, b in forgotten:
    print(t("c23_x_missing", a=t("c23_n_" + a), b=t("c23_n_" + b)))
for a, b in stale:
    print(t("c23_x_stale", a=t("c23_n_" + a), b=t("c23_n_" + b)))
c23.draw_drift()

# %% [markdown]
# **Solution.** Deux liens réels manquent sur le schéma, un lien dessiné a disparu (il est devenu un événement).
#
# Le plus dangereux est *Reversements → Billets* : c'est un couplage que personne n'a décidé et que personne ne voit.
# Le jour où *Billets* changera, les virements aux salles s'arrêteront par surprise. Le lien périmé, lui, fait seulement
# perdre du temps : on s'attend à une dépendance qui n'existe plus.
#
# **Vérification.** Ajoutez les deux liens oubliés à la liste du schéma et retirez le lien périmé : `drift` doit rendre
# deux listes vides. Placé dans l'intégration continue, ce contrôle fait échouer la construction dès que le schéma ment.
#
# > **À retenir.** Un schéma sans contrôle est une photo ; un schéma comparé au code est une carte à jour. Après
# > chaque écart, demandez-vous lequel des deux a tort : le dessin, ou le code.
#
# ### Exercice B5 - Dessiner un contexte
#
# **Énoncé.** Backbeat construit un système de **contrôle d'accès** pour les salles. Le spectateur présente son
# billet, un agent d'accueil traite les refus, les tourniquets s'ouvrent, et la liste des billets vendus arrive
# de la billetterie *avant* l'ouverture des portes, car le réseau des salles n'est pas fiable. Dessinez le niveau 1.
#
# **Rappels.** Un seul système au centre, les acteurs, les systèmes voisins, des liens nommés et orientés.
# Aucun produit, aucune base de données.

# %%
c23.draw_gate()

# %% [markdown]
# **Solution.** Trois points méritent l'attention :
#
# - **le centre a changé** : la billetterie Backbeat, héros du cours, devient un voisin externe ;
# - **le lien avec la billetterie est en tirets** : la liste arrive à l'avance, et une coupure du réseau à 20 h
#   n'empêche personne d'entrer. C'est la décision d'architecture la plus importante du schéma ;
# - **les tourniquets sont externes** : chaque salle a son matériel.
#
# **Vérification.** Montrez votre dessin à quelqu'un sans rien dire et demandez-lui de raconter une soirée. S'il
# hésite, notez l'endroit : c'est là qu'il manque un nom, une flèche ou une légende.
#
# > **À retenir.** Le niveau 1 tient en cinq éléments et déjà il fait parler d'une panne. Un bon schéma se juge aux
# > questions qu'il fait poser.
#
# **Retour au** [cours](23_lecture_1_diagramming.ipynb).
