# %% [markdown]
# # Chapitre 21 - Cours 2 : le registre des décisions
#
# [English version](../../en/21_architectural_decisions/21_lecture_2_decision_records.ipynb)
#
# Une décision doit être prise à temps, justifiée et facile à trouver ([cours 1](21_lecture_1_deciding.ipynb)). L'outil qui
# réunit ces trois qualités est modeste : un fichier texte d'une ou deux pages par décision, l'**ADR** (*Architectural Decision
# Record*, fiche de décision d'architecture). Michael Nygard l'a popularisé en 2011.
#
# Nous allons lire de vraies fiches de Backbeat, puis écrire un petit programme qui les vérifie et dessine leur histoire.
#
# Plan :
# 1. L'anatomie d'une fiche
# 2. Une fiche complète
# 3. La vie d'une décision
# 4. L'histoire de Backbeat en dix décisions
# 5. Un vérificateur de fiches
# 6. Vérifier que la décision est suivie
# 7. Où ranger les fiches, et à quoi d'autre elles servent
# 8. Et l'intelligence artificielle générative ?
#
# *Référence : Richards et Ford, « Fundamentals of Software Architecture », 2e édition, chapitre 21. Les textes, fiches,
# figures et données de ce notebook sont originaux.*

# %%
from IPython.display import Markdown, display
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import matplotlib.pyplot as plt
from archkit import ch21_decisions as c21
from archkit.diagrams import Diagram, Sequence
from archkit.plotting import set_style, title, GREEN, INK, NEUTRAL, RED
set_style()
book = c21.load()

# %% [markdown]
# ## 1. L'anatomie d'une fiche

# %%
d = Diagram(11.6, 7, title=t("c21_sheet_title"), subtitle=t("c21_sheet_sub"))
c21.draw_sheet(d)
d.show()

# %% [markdown]
# Quelques conseils, section par section :
#
# | Section | Bien | Moins bien |
# |---|---|---|
# | Titre | « Retenir les sièges en mémoire pendant les ouvertures » | « Placement », « Amélioration des performances » |
# | Statut | « Acceptée, remplace 7 » | « En cours », « Validée oralement » |
# | Contexte | la situation et les options, en quelques phrases | l'histoire du projet depuis le début |
# | Décision | « Nous publierons... » suivi des raisons | « Je pense qu'il faudrait... » |
# | Conséquences | au moins un inconvénient assumé | une liste d'avantages |
# | Conformité | un contrôle daté, automatique si possible | « L'équipe fera attention » |
# | Notes | auteur, dates, approbation | rien : « c'est dans Git » |
#
# Pourquoi insister sur la **voix affirmative** ? Parce que « je pense que des services seraient mieux » ne dit même pas si
# la décision est prise. Et pourquoi un inconvénient obligatoire ? C'est la première loi : si la fiche n'en cite aucun, il n'a
# pas été cherché.
#
# Si l'analyse des options est longue, on ajoute une section « Options ». Le modèle peut s'étendre, à deux conditions :
# rester le même partout, et rester court.
#
# ## 2. Une fiche complète
#
# Voici la décision 9, celle de la grille en mémoire du [chapitre 19](../19_choosing_a_style/README.md). Les dates sont
# comptées depuis la création de Backbeat.

# %%
display(Markdown(c21.as_markdown(t("c21_adr_9"))))

# %% [markdown]
# Cherchez dans ce texte les réponses aux questions que l'on posera dans deux ans :
#
# - *« Pourquoi ne pas avoir pris une plus grosse base ? »* La limite reculait, sans disparaître.
# - *« On m'a dit qu'une salle d'attente existait. »* Elle est prévue en secours, ce n'est pas un oubli.
# - *« Des sièges se sont perdus ! »* Le risque était connu et accepté, par qui et quand : c'est écrit.
# - *« Peut-on éteindre l'essai de charge ? »* Non, c'est lui qui prouve que la décision tient.
#
# Et voici la décision 6, qui a donné sa forme au système. Remarquez la dernière conséquence : elle dit **ce qui ferait
# changer d'avis**.

# %%
display(Markdown(c21.as_markdown(t("c21_adr_6"))))

# %% [markdown]
# ## 3. La vie d'une décision

# %%
d = Diagram(13.4, 4.6, title=t("c21_life_title"), subtitle=t("c21_life_sub"))
rfc = d.box(1.3, 2.6, t("c21_state_rfc").replace(" ", "\n", 1), w=2.2, h=1.0, kind="accent")
prop = d.box(5.2, 2.6, t("c21_state_proposed"), w=1.7, h=0.8, kind="blue")
acc = d.box(8.6, 2.6, t("c21_state_accepted"), w=1.7, h=0.8, kind="primary", bold=True)
sup = d.box(12.4, 2.6, t("c21_state_superseded"), w=1.7, h=0.8)
d.arrow(rfc, prop, t("c21_life_deadline"))
d.arrow(prop, acc, t("c21_life_yes"))
d.arrow(acc, sup, t("c21_life_change"))
d.arrow((4.7, 3.0), (5.7, 3.0), t("c21_life_edit"), curve=-1.3, text_offset=(0, 0.02))
d.arrow(rfc, acc, src="bottom", dst="bottom", curve=0.35, ls=":")
d.note(4.95, 0.45, t("c21_life_note"))
d.show()

# %% [markdown]
# - **Appel à commentaires** (facultatif) : on fait circuler un brouillon, avec une **date limite**. Sans date, la discussion ne
#   finit jamais.
# - **Proposée** : le texte est prêt, l'approbation manque. Il peut encore changer.
# - **Acceptée** : on peut construire. À partir d'ici, on ne réécrit plus la décision. On peut seulement y ajouter une
#   précision datée, comme l'exception de la décision 6.
# - **Remplacée** : une autre décision a pris le relais. Seule une décision acceptée peut être remplacée. L'ancienne est
#   **conservée**, avec le numéro de la nouvelle, et inversement.
#
# **Qui peut accepter ?** C'est une excellente conversation à avoir une fois, à froid. Trois critères servent de point de
# départ : le coût, l'effet sur d'autres équipes, la sécurité.

# %%
def needs_approval(hours, other_teams, security, hourly_rate=70, limit=5_000):
    """True when the architect may not approve the decision alone."""
    return hours * hourly_rate > limit or other_teams > 0 or security

for n, case in {3: (40, 0, False), 8: (300, 3, False), 10: (120, 1, True)}.items():
    print(f"{n:>2} | {t('c21_euros', v=fmt(case[0] * 70, 0)):>8} | {t('c21_state_proposed') if needs_approval(*case) else t('c21_state_accepted')}")

# %% [markdown]
# À 70 euros de l'heure (taux inventé), la décision 3 coûte 2 800 euros et ne touche qu'une équipe : son auteur peut
# l'accepter lui-même. Les décisions 8 et 10 doivent passer par le statut « Proposée ». L'important n'est pas le seuil, mais que
# **tout le monde connaisse la règle avant** d'en avoir besoin.
#
# ## 4. L'histoire de Backbeat en dix décisions
#
# Chaque fiche dit ce qu'elle remplace. Un programme peut donc reconstruire l'histoire, comme un arbre généalogique.

# %%
c21.draw_history(book)
for n in (1, 3, 7):
    print(t("c21_path", n=n, path=" -> ".join(str(k) for k in c21.in_force(book, n))))

# %% [markdown]
# **Lecture.** On suit l'entreprise des yeux : les couches du club, les modules du réseau, les services du festival. Un nouvel
# arrivant comprend en une minute que le verrou en base n'était pas une erreur : il convenait à 600 requêtes par seconde, pas à
# 6 000. Une décision remplacée était souvent **bonne pour son époque**.
#
# C'est pourquoi on n'efface rien. Sans la fiche 7, quelqu'un proposera un jour « et si l'on mettait un verrou en base ? », et
# la réunion du jour sans fin recommencera.
#
# ## 5. Un vérificateur de fiches
#
# Une fiche est un texte structuré : une machine peut en vérifier la **forme**. Notre petit vérificateur applique six règles.
# Ajoutons aux dix fiches le brouillon numéro 11, écrit trop vite.

# %%
display(Markdown(c21.as_markdown(t("c21_adr_draft"))))
c21.draw_lint({**book, 11: c21.parse(t("c21_adr_draft"))})

# %% [markdown]
# Le brouillon échoue sur quatre points : il manque la conformité ; « En cours » n'est pas un statut ; « je pense qu'il faudrait
# sans doute » n'est pas une décision ; et il ne cite aucun inconvénient, alors qu'un protocole binaire en a (illisible à l'œil,
# contrat plus rigide). L'exercice B2 le réécrit.
#
# Chaque règle tient en une ou deux lignes. Voici celle qui vérifie les liens dans les deux sens :

# %%
import inspect
print(inspect.getsource(c21._two_way_link))

# %% [markdown]
# > **Ce que le vérificateur ne voit pas.** Il sait qu'un inconvénient est cité, pas s'il est le bon. Il sait que la raison est
# > écrite, pas si elle est vraie. C'est un correcteur d'orthographe, pas un relecteur. Branché sur la livraison, il libère les
# > relecteurs humains pour le fond.
#
# ## 6. Vérifier que la décision est suivie
#
# La section **Conformité** transforme une intention en contrôle. La décision 6 dit : une table n'est lue que par le service qui
# la possède, sauf exception écrite. Écrivons ce contrôle sur le journal des requêtes d'une journée (données inventées).

# %%
allowed = {("settlement", "payments")}
c21.draw_access(allowed)
for service, table, n in c21.foreign_access(allowed=allowed):
    print(t("c21_acc_line", service=t(f"c21_s_{service}"), table=table, n=n))

# %% [markdown]
# **Lecture.** Deux cases sont en dehors de la règle. Celle de Finance est ambre : l'exception est écrite dans la fiche,
# avec sa date. Celle des Billets est rouge : personne ne l'a demandée, et le jour où Ventes modifiera la table `orders`, les
# billets cesseront de partir. Que faire ? Trois issues : passer par l'événement « achat confirmé » (décision 8), écrire une
# exception motivée, ou revoir la décision. **Un contrôle rouge ouvre une conversation, il ne désigne pas un coupable.**
#
# | Contrôle | Avantage | Limite |
# |---|---|---|
# | Automatique, à chaque livraison | immédiat, jamais oublié | ne vérifie que ce qui se code |
# | Automatique, en continu sur la production | voit le vrai comportement | arrive après coup |
# | Manuel, à date fixe | juge le fond et l'intention | coûteux, dépend des personnes |
#
# ## 7. Où ranger les fiches, et à quoi d'autre elles servent

# %%
d = Diagram(11.4, 6.2, title=t("c21_tree_title"), subtitle=t("c21_tree_sub"))
c21.draw_tree(d)
d.show()

# %% [markdown]
# La question qui range une fiche : **qui doit la connaître ?** Une seule application, toutes les applications, les deux côtés
# d'un échange, ou toute l'entreprise.
#
# | Où | Avantage | Inconvénient | Convient à |
# |---|---|---|---|
# | Dans le dépôt du code | la fiche change avec le code, relecture habituelle | les non-développeurs n'y ont pas accès ; où mettre une décision commune à deux applications ? | une seule application, une équipe |
# | Dans un dépôt réservé aux fiches | un seul endroit, historique conservé | un peu loin du code | plusieurs équipes |
# | Dans un wiki | accessible à tous, recherche facile | on peut y modifier une décision sans que cela se voie | des lecteurs variés |
#
# Des outils existent pour gérer la numérotation et les remplacements ; le livre cite *ADR Tools*, de Nat Pryce. Un modèle de
# texte et la discipline du lien unique suffisent pour commencer.
#
# **Trois autres usages :**
#
# - **Documenter l'architecture.** Un schéma dit *comment*. L'ensemble des fiches dit *pourquoi*. Les contextes, lus à la suite,
#   décrivent le système morceau par morceau.
# - **Justifier un standard.** « Tout service expose son état de santé » : si personne n'arrive à remplir la section Décision
#   avec une vraie raison, le standard ne mérite sans doute pas d'exister. Et un standard compris est bien mieux suivi.
# - **Comprendre un système existant.** On n'écrit pas les cent décisions du passé. On commence par celles qui gênent :
#   « pourquoi ces services partagent-ils une base ? ». Souvent, personne ne sait plus. On analyse alors les options comme si la
#   décision était à prendre, et l'on découvre qu'elle est bonne, ou qu'il est temps de la remplacer.
#
# **Quand s'en passer ?** Pour un prototype jeté dans un mois, ou pour les décisions sans portée (le test des cinq facteurs du
# cours 1). Une fiche pour chaque détail produit un registre que personne ne lit.
#
# ## 8. Et l'intelligence artificielle générative ?
#
# Faut-il demander à un modèle de langage « microservices ou monolithe ? » ? Il produira une réponse plausible, nourrie de ce
# que l'on écrit *le plus souvent* sur le sujet. Or une décision d'architecture dépend du contexte.
#
# Mesurons l'écart entre « fréquent » et « adapté ». Tirons 20 000 projets au hasard, chacun avec trois besoins moteurs, et
# appliquons la méthode du chapitre 19.

# %%
shares = c21.popular_answer()
top = list(shares)[0]
fig, ax = plt.subplots(figsize=(9.4, 4.2))
for i, (style, share) in enumerate(shares.items()):
    ax.barh(i, 100 * share, color=GREEN if style == top else (RED if style is None else NEUTRAL[400]), height=0.64)
    ax.text(100 * share + 0.5, i, fmt(share, 0, pct=True), va="center", color=INK)
ax.set_yticks(range(len(shares)), [t(f"style_{s}") if s else t("c21_pop_none") for s in shares])
ax.invert_yaxis()
ax.set_xlim(0, 40)
ax.set_xlabel(t("c21_pop_x"))
ax.grid(axis="y", visible=False)
title(ax, t("c21_pop_title"), t("c21_pop_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Lecture.** Dans ce monde simplifié, les microservices sont la réponse la plus fréquente. Un conseiller qui répondrait
# toujours cela aurait raison dans 32 % des cas, donc tort deux fois sur trois. Ce n'est pas une mesure des modèles de langage :
# un modèle à qui l'on décrit bien le contexte fait mieux qu'une réponse unique. C'est l'illustration d'un principe : **la
# réponse la plus probable n'est pas la réponse adaptée**.
#
# Les auteurs du livre tirent de leurs essais une position mesurée : ces outils ont beaucoup de **connaissances**, mais il leur
# manque le jugement qui relie une priorité de l'entreprise à un compromis technique. Leur meilleur usage : **trouver les
# compromis que l'on a oubliés**.

# %%
s = Sequence([t("c21_ai_team"), t("c21_ai_archi"), t("c21_ai_model")], title=t("c21_ai_title"), subtitle=t("c21_ai_sub"),
             kinds=["primary", "primary", "neutral"], width=11.5)
s.call(0, 1, t("c21_ai_1")).work(1, t("c21_ai_2")).call(1, 2, t("c21_ai_3")).reply(2, 1, t("c21_ai_4"))
s.work(1, t("c21_ai_5")).call(1, 0, t("c21_ai_6")).reply(0, 1, t("c21_ai_7"))
s.show()

# %% [markdown]
# | Demander à un modèle | Raisonnable ? | Pourquoi |
# |---|---|---|
# | « Quels inconvénients manque-t-il à cette liste ? » | oui | on vérifie chaque proposition ; une erreur coûte peu |
# | « Relis cette fiche : qu'est-ce qui n'est pas clair ? » | oui | un lecteur neuf, toujours disponible |
# | « Quelle option choisir ? » | non | il ne connaît ni vos priorités, ni ce que vous avez oublié de lui dire |
# | « Écris la justification de ce choix » | dangereux | un texte convaincant pour une raison que personne n'a eue |
#
# **Trois précautions.** Faire sa propre analyse *avant*, pour ne pas être influencé (le chapitre 22 mesure cet effet
# d'ancrage). Vérifier chaque affirmation, surtout les chiffres et les limites de produits. Ne pas envoyer d'informations
# confidentielles à un service extérieur sans accord. Et la fiche porte toujours le nom d'une **personne** qui répond de la
# décision.
#
# **Perspectives.** Des fiches bien écrites sont aussi une excellente matière pour ces outils : un assistant qui peut lire le
# registre répond « cette question a été tranchée par la décision 9 » au lieu d'inventer. La qualité du contexte fait la qualité
# de la réponse.
#
# > **À retenir.** Une fiche par décision : titre, statut, contexte, décision, conséquences, plus conformité et notes. La
# > décision dit **pourquoi**, les conséquences disent **ce que l'on perd**. On n'efface pas, on remplace, avec un lien dans les
# > deux sens. Une machine vérifie la forme et l'application ; le jugement reste humain.
#
# **Suite :** [exercices](21_exercises.ipynb), puis [chapitre 22, analyser les risques](../22_analyzing_risk/README.md).
