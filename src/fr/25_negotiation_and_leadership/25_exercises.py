# %% [markdown]
# # Chapitre 25 - Exercices
#
# [English version](../../en/25_negotiation_and_leadership/25_exercises.ipynb)
#
# La partie A répond aux questions de discussion du livre (reformulées). La partie B propose des exercices
# originaux sur Backbeat : **énoncé, rappels, solution, vérification, à retenir**.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A8 | Questions du livre | négociation, 4 C, vision, réunions |
# | B1 | Dix minutes, mais lesquelles ? | chiffrer un besoin |
# | B2 | Réécrire six phrases | la raison d'abord, la question plutôt que l'ordre |
# | B3 | « Ça doit être ultra rapide » | diviser la demande |
# | B4 | Faut-il un moteur de recherche ? | démontrer plutôt que discuter |
# | B5 | Sauver un lundi | temps de l'équipe |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import matplotlib.pyplot as plt
from archkit import ch25_negotiation as c25
from archkit.plotting import set_style, title, BLUE, GREEN, AMBER, RED, NEUTRAL
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Pourquoi la négociation est-elle si importante pour un architecte ?**
#
# Parce que ses décisions touchent le travail, le budget et les habitudes des autres, qui les contesteront presque toutes.
# Une décision juste mais imposée sera contournée ; une décision négociée sera défendue par ceux qui l'appliquent.
#
# **A2. Un responsable exige cinq neuf alors que trois suffisent. Quelles techniques employer ?**
#
# Dans cet ordre : s'informer avant la réunion ; écouter le vocabulaire et chercher l'intérêt ; traduire en minutes (cinq neuf :
# 5 minutes par an ; trois neuf : 86 secondes par jour) ; diviser, c'est-à-dire réserver le niveau élevé à la partie qui en a
# besoin ; et seulement en dernier recours, parler de coût et de délai.
#
# **A3. Que peut-on déduire de « je le voulais hier » ?**
#
# Que le **délai de mise sur le marché** est la priorité. On proposera donc une première version utile et rapide, et l'on
# évitera les styles longs à mettre en place. La phrase n'est pas une date, c'est une caractéristique d'architecture.
#
# **A4. Pourquoi la démonstration est-elle si efficace ?**
#
# Elle déplace le débat des personnes vers les faits, elle tient compte de *notre* environnement (ce qu'aucun article ne peut
# faire), et elle permet à l'autre de changer d'avis sans perdre la face. Il arrive aussi qu'elle vous donne tort, ce qui est
# tout aussi utile.
#
# **A5. En quoi consiste la règle « diviser pour régner » ? Donnez un exemple.**
#
# Une exigence globale est découpée jusqu'à trouver la partie qui la justifie. Exemple : « tout Backbeat doit tenir 6 000
# requêtes par seconde » devient « le blocage des sièges doit tenir 6 000 requêtes par seconde pendant dix minutes, le reste
# 150 ». On peut alors choisir une grille en mémoire pour les sièges et rien d'autre.
#
# **A6. Quels sont les 4 C de l'architecture ?**
#
# **Communication**, **collaboration**, **clarté**, **concision**. Les deux premiers disent quoi faire, les deux derniers
# comment le faire.
#
# **A7. Pourquoi être à la fois pragmatique et visionnaire ?**
#
# Sans vision, on empile des solutions locales jusqu'à l'impasse. Sans pragmatisme, on dessine des systèmes que personne ne peut
# construire dans le budget. Le bon équilibre : une direction claire, et des étapes utiles chacune par elle-même.
#
# **A8. Comment maîtriser le nombre de réunions auxquelles on est invité ?**
#
# Demander l'ordre du jour et la raison de l'invitation ; lire le compte rendu quand cela suffit ; ne venir que pour son point ;
# y aller à la place de l'équipe plutôt qu'avec elle. Et montrer l'exemple : convoquer peu, avec un ordre du jour, à des heures
# qui ne coupent pas la journée.

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - Dix minutes, mais lesquelles ?
#
# **Énoncé.** Nadia ne se souvient que d'une panne : dix minutes, à l'ouverture. Combien de requêtes perd-on en dix minutes, selon
# le moment, à l'étape « réseau » (40 requêtes/s d'ordinaire, 600 au pic, qui décroît en quelques minutes) ? À combien
# d'heures d'une panne ordinaire cela équivaut-il ? Et à l'étape « festival » ?
#
# **Rappels.** Le trafic d'ouverture suit $40 + 560\,e^{-x/300}$, avec $x$ en secondes. On perd l'aire sous la courbe.

# %%
fig, ax = plt.subplots(figsize=(7.6, 3.9))
cases = [("day", None, NEUTRAL[400]), ("after", 600, AMBER), ("open", 0, RED)]
for i, (name, start, color) in enumerate(cases):
    lost = c25.lost_requests(start, 10)
    ax.bar(i, lost / 1000, color=color, width=0.55)
    ax.text(i, lost / 1000 + 4, fmt(lost, 0), ha="center", fontweight="bold")
ax.set_xticks(range(3), [t("c25_x_min_" + c[0]) for c in cases])
ax.set(yticks=[], ylim=(0, 200))
ax.grid(False)
title(ax, t("c25_x_min_title"), t("c25_x_min_sub"))
fig.tight_layout()
plt.show()
for stage in ("network", "festival"):
    print(t("c25_x_min_row", n=fmt(c25.lost_requests(0, 10, stage) / c25.lost_requests(None, 60, stage), 1)))

# %% [markdown]
# **Solution.** Une panne à l'ouverture coûte environ sept fois plus qu'un jour ordinaire, soit l'équivalent d'1,2 heure d'arrêt. À
# l'étape « festival », l'équivalent monte à 3 heures. Et ce n'est qu'un minimum : un jour ordinaire, le client revient ; à
# l'ouverture, il achète ailleurs.
#
# **Ce que cela change dans la négociation.** Au lieu de « cinq neuf toute l'année », on peut s'engager sur « aucun arrêt pendant les
# deux heures qui suivent une ouverture ». Cela se construit : pas de livraison ce jour-là, capacité ajoutée la veille, équipe
# présente.
#
# **Vérification.** Aire exacte sur 600 s : $40 \times 600 + 560 \times 300 \times (1 - e^{-2}) \approx 169\,000$.
#
# > **À retenir.** Une moyenne annuelle cache le moment qui compte. Demandez toujours : *quand ?*
#
# ### Exercice B2 - Réécrire six phrases
#
# **Énoncé.** Réécrivez chaque phrase pour qu'elle ouvre la discussion.
#
# 1. « Vous devez utiliser les événements. »
# 2. « C'est une mauvaise idée. »
# 3. « On n'a pas le temps. »
# 4. « Il me faut ce découpage pour vendredi. »
# 5. « Tout le monde sait que NoSQL est plus rapide. »
# 6. « Ce n'est pas mon problème, c'est un détail d'implémentation. »
#
# **Rappels.** Raison avant demande ; question plutôt qu'ordre ; mesure plutôt qu'opinion.

# %% [markdown]
# **Solution** (des formulations parmi d'autres).
#
# | # | Réécriture | Technique |
# |---|---|---|
# | 1 | « Une panne des e-mails a bloqué les ventes en mars. En passant par un événement, la vente ne dépend plus d'eux. Qu'en penses-tu ? » | raison d'abord |
# | 2 | « Que se passe-t-il dans ce schéma si la banque ne répond pas ? » | laisser trouver |
# | 3 | « On a six semaines. Laquelle de ces deux parties aiderait déjà les salles ? » | diviser |
# | 4 | « Inès, j'ai laissé traîner ce découpage et cela bloque Reversements. Est-ce jouable cette semaine, ou qu'est-ce qu'on repousse ? » | demander un service, honnêtement |
# | 5 | « Pour notre recherche de billets, mesurons les deux. On se met d'accord sur le test ? » | démontrer |
# | 6 | « Je ne connais pas cette partie. Montre-moi, et voyons si cela touche une contrainte. » | rester proche de l'équipe |
#
# **Vérification.** Relisez chaque réponse à voix haute, comme si vous la *receviez*. Donne-t-elle envie de répondre par une
# information, ou par une défense ?
#
# > **À retenir.** Une bonne phrase de négociation se reconnaît à ce qu'elle rend possible : l'autre peut dire quelque chose que l'on
# > ignorait.
#
# ### Exercice B3 - « Ça doit être ultra rapide »
#
# **Énoncé.** Le groupe qui a racheté Backbeat exige que « la plateforme soit ultra rapide ». a) Quelles questions posez-vous ?
# b) Trois niveaux de vitesse existent (1 : correct, 2 : rapide, 3 : ultra rapide) et chaque niveau triple le coût. Après
# discussion, la consultation du programme doit être au niveau 3, l'achat au niveau 2, le reste au niveau 1. Calculez le coût
# relatif des deux versions, avec les tailles de parcours du cours.
#
# **Rappels.** Tailles : achat 10, programme 8, espace des salles 6, reversements 6, rapports 5. Coût = taille $\times 3^{n-1}$.

# %%
speed = {"purchase": 2, "catalogue": 3, "venue_pages": 1, "settlement": 1, "reporting": 1}
everywhere = sum(size * 3**2 for size, _ in c25.FLOWS.values())
targeted = sum(c25.FLOWS[name][0] * 3 ** (level - 1) for name, level in speed.items())
print(t("c25_x_cost", a=everywhere, b=targeted, r=fmt(everywhere / targeted, 1)))

# %% [markdown]
# **Solution.** a) « Quelle page vous a semblé lente ? Sur quel téléphone ? Par rapport à quel site ? À partir de combien de secondes
# un client abandonne-t-il ? » On découvre en général que « la plateforme » est *une* page. b) 315 contre 119 : 2,6 fois moins.
#
# Le gain est plus faible que dans le cours (près de 7), car la partie exigeante est ici plus grosse. **Diviser rapporte d'autant
# plus que l'exigence est concentrée.**
#
# **Vérification.** $8 \times 9 + 10 \times 3 + 6 + 6 + 5 = 119$ et $35 \times 9 = 315$.
#
# > **À retenir.** Si, après discussion, l'exigence reste partout, c'est peut-être qu'elle est vraie. Diviser est une question, pas un
# > moyen de dire non.
#
# ### Exercice B4 - Faut-il un moteur de recherche ?
#
# **Énoncé.** « Retrouver les billets d'un spectateur devient lent, il faut un moteur de recherche », affirme un collègue. Vous
# soupçonnez qu'il manque un index à la table. Faites la démonstration, avec un budget de 1 ms par recherche.
#
# **Rappels.** Sans index, la base lit toute la table : le temps croît avec le nombre de lignes. Un index se parcourt comme un
# dictionnaire.

# %%
rows = [1_000, 10_000, 100_000, 500_000]
fig, ax = plt.subplots(figsize=(8.4, 4.1))
for indexed, color, key in ((False, BLUE, "no"), (True, GREEN, "yes")):
    ms = [c25.lookup_ms(n, indexed) for n in rows]
    ax.plot(rows, ms, color=color, marker="o")
    ax.text(rows[1], ms[1] * 2.2, t("c25_x_idx_" + key), color=color, ha="right")
ax.axhline(1, color=RED, ls="--", lw=1.4)
ax.text(1_000, 1.2, t("c25_x_idx_budget"), color=RED, ha="left", va="bottom", fontsize=9)
ax.set(xscale="log", yscale="log", xlabel=t("c25_x_idx_x"), ylabel=t("c25_demo_ms"), ylim=(5e-4, 60))
title(ax, t("c25_x_idx_title"), t("c25_x_idx_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Sans index, le temps est à peu près proportionnel au nombre de billets, et le budget est dépassé avant quelques
# centaines de milliers de lignes. Avec l'index, il reste minuscule et presque constant. Une ligne de SQL suffit, là où un moteur de
# recherche aurait ajouté un système à exploiter et des données à synchroniser.
#
# **Honnêtement :** l'expérience ne dit pas que les moteurs de recherche sont inutiles. Pour chercher « jazz manouche dimanche » avec
# des fautes de frappe, l'index ne servirait à rien. Elle répond à *cette* question.
#
# **Vérification.** Refaites la mesure avec vos propres volumes. Les valeurs dépendent de la machine ; la différence de pente, non.
#
# > **À retenir.** Une démonstration de dix lignes, écrite avant la réunion, épargne souvent un trimestre de travail.
#
# ### Exercice B5 - Sauver un lundi
#
# **Énoncé.** Le lundi de l'équipe Reversements contient quatre réunions : 10 h-10 h 30, 11 h 30-12 h, 14 h 30-15 h 30 et
# 16 h 30-17 h. a) Combien d'heures de travail profond reste-t-il ? b) Et en les groupant ? c) Si vous ne pouviez en supprimer
# qu'une, sans rien déplacer, laquelle ?
#
# **Rappels.** Un bloc compte s'il dure au moins 2 heures, moins 15 minutes de remise en route. Déjeuner de 12 h 30 à 13 h 30.

# %%
monday = [(10.0, 10.5), (11.5, 12.0), (14.5, 15.5), (16.5, 17.0)]
print(t("c25_x_cal", b=fmt(c25.focus_hours(monday), 2), a=fmt(c25.focus_hours(c25.group(monday)), 2)))
for start, end in monday:
    kept = [m for m in monday if m != (start, end)]
    print(t("c25_x_cal_drop", h=t("c25_clock", h=int(start), m=f"{int(60 * (start % 1)):02d}"), x=fmt(c25.focus_hours(kept), 2)))

# %% [markdown]
# **Solution.** a) **Aucune** : 2 h 30 de réunions ont effacé une journée de 8 heures. b) 5 heures. c) Chacune des
# quatre suppressions rend un bloc, mais la plus rentable est celle de 14 h 30 : elle libère trois heures d'affilée.
#
# **Vérification.** Dessinez la journée : les trous durent 1 h, 1 h, 30 min, 1 h, 1 h et 1 h. Aucun n'atteint 2 heures.
#
# > **À retenir.** Ne demandez pas « combien d'heures de réunion ? » mais « **quel est le plus long bloc libre ?** »
#
# **Retour aux cours :** [cours 1](25_lecture_1_negotiation.ipynb), [cours 2](25_lecture_2_leadership.ipynb).
