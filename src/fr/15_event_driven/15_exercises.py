# %% [markdown]
# # Chapitre 15 - Exercices
#
# [English version](../../en/15_event_driven/15_exercises.ipynb)
#
# La partie A répond aux questions de discussion que le livre pose pour ce chapitre (reformulées ici). La partie B
# propose des exercices originaux sur Backbeat, qui suivent le plan **énoncé, rappels, solution, vérification, à
# retenir**. Cherchez d'abord seul, puis poursuivez la lecture.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A9 | Questions du livre | événements, dérivés, pièges, pertes |
# | B1 | Événement ou message ? Huit phrases | intention, nommage |
# | B2 | Trouver et couper une boucle | événement empoisonné |
# | B3 | Choisir le contenu de `concert_rescheduled` | clé, données, anémie |
# | B4 | Combien de temps pour rattraper une panne ? | file, consommateurs |
# | B5 | Les enchères des dernières places | ordre, parallélisme |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch15_event_driven as c15
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, BLUE, RED
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Citez quatre différences entre un événement et un message.**
#
# 1. *Le sens* : un événement constate un fait passé, un message demande une action ou une information.
# 2. *La réponse* : un événement n'en attend généralement pas, un message souvent.
# 3. *Les destinataires* : un événement est diffusé à tous les abonnés, un message vise un seul récepteur.
# 4. *Le canal* : un topic, un flux ou un service de notification pour l'événement ; une file pour le message.
#
# **A2. Quelle différence entre un événement initiateur et un événement dérivé ?**
#
# L'initiateur vient de l'extérieur du flux et le démarre : le spectateur valide son achat. Les dérivés sont publiés par
# les processeurs, en conséquence de ce qu'ils ont fait : commande payée, billet émis. Un flux a un initiateur et autant
# de dérivés que nécessaire.
#
# **A3. Qu'est-ce qu'un événement empoisonné ?**
#
# Un événement dérivé que des processeurs se renvoient sans fin : A publie, B réagit et publie, ce qui fait de nouveau réagir
# A. Attention au vocabulaire : dans l'univers des files, on appelle aussi « message empoisonné » (*poison message*) un message
# que le consommateur ne parvient jamais à traiter. Ce n'est pas le même problème.
#
# **A4. Un processeur peut-il publier plusieurs événements dérivés ? Pourquoi le vouloir ?**
#
# Oui. C'est utile quand le traitement a plusieurs **issues** qui intéressent des publics différents : `entry_granted` ou
# `entry_refused`. Chaque abonné ne reçoit que ce qui le concerne, sans ouvrir l'événement. C'est aussi utile quand une même
# action produit deux faits distincts.
#
# **A5. Pourquoi publier un événement que personne n'écoute ?**
#
# Pour laisser un point d'accroche. Le jour où un besoin apparaît, on ajoute un abonné sans modifier ni redéployer l'émetteur.
# C'est le mécanisme de l'évolutivité du style. Le coût est faible, mais pas nul : c'est un contrat de plus à entretenir.
#
# **A6. Quels sont les inconvénients du traitement asynchrone ?**
#
# Le client reçoit une promesse, pas un résultat. Les erreurs surviennent quand plus personne n'attend. Les données ne sont
# cohérentes qu'à terme. L'ordre et la fin du traitement sont difficiles à connaître, et les tests plus délicats. Il faut enfin
# exploiter un broker, surveiller des files, gérer des doublons.
#
# **A7. Qu'est-ce que la nuée de moucherons, et pourquoi l'éviter ?**
#
# C'est un antipatron : un processeur publie une foule d'événements minuscules pour une seule action. Le système se charge
# de trafic, les réactions se multiplient (cinq e-mails au lieu d'un dans le cours 2) et le flux devient incompréhensible.
# Remède : un seul événement par issue métier, avec les valeurs avant et après.
#
# **A8. Donnez deux raisons principales de la réactivité et des bonnes performances du style.**
#
# La communication **asynchrone** libère l'appelant tout de suite, et les processeurs indépendants travaillent en **parallèle**.
# On peut en outre multiplier les consommateurs d'une même file quand la charge monte. Rappel du cours 1 : l'asynchrone améliore
# la réactivité, le parallélisme améliore la durée totale.
#
# **A9. Quelles techniques évitent de perdre un message, à l'envoi et à la réception ?**
#
# À l'envoi : une file **persistante** et un **envoi confirmé** par le broker. À la réception : l'**accusé par le client**, qui
# garde le message réservé tant qu'il n'est pas traité. À l'écriture : une transaction validée en base, puis seulement
# l'accusé (*last participant support*). Pour des abonnés parfois absents : des abonnements **durables**. À compléter par des
# consommateurs idempotents, car ces techniques produisent des doublons.

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - Événement ou message ?
#
# **Énoncé.** Classez ces phrases, et corrigez celles dont la forme trahit le fond.
#
# 1. « Le concert du 14 juin est annulé. »
# 2. « Rembourse la commande BB-2048. »
# 3. « Quels sièges restent au rang F ? »
# 4. « La salle Blue Hall a ouvert ses portes. »
# 5. « À toutes les salles : mettez à jour vos lecteurs de billets avant vendredi. »
# 6. `email_must_be_sent`
# 7. `payment_refused`
# 8. `refund_order_requested`
#
# **Rappels.** Le verbe est l'indice principal ; le mode de transport n'en est pas un.

# %% [markdown]
# **Solution.**
#
# | # | Nature | Pourquoi |
# |---|---|---|
# | 1 | Événement | un fait accompli, qui intéresse beaucoup de monde |
# | 2 | Message (commande) | un ordre, un seul destinataire |
# | 3 | Message (requête) | une question, qui attend une réponse |
# | 4 | Événement | un fait |
# | 5 | Message | diffusé à tous, mais cela reste un ordre |
# | 6 | Message déguisé | l'émetteur a décidé de l'action ; préférer `ticket_issued`, et laisser Notifications juger |
# | 7 | Événement | une issue du paiement |
# | 8 | Ambigu | un fait si le *client* a demandé un remboursement ; un ordre déguisé si c'est un service qui l'exige |
#
# **Vérification.** Pour la phrase 8, demandez : « l'émetteur serait-il surpris que personne ne réagisse ? » Si oui, c'est un
# message.
#
# > **À retenir.** Un participe passé ne suffit pas à faire un événement. Ce qui compte est de savoir **qui décide** de la
# > réaction : l'émetteur (message) ou l'abonné (événement).
#
# ### Exercice B2 - Trouver et couper une boucle
#
# **Énoncé.** Backbeat ajoute une liste d'attente. Quand des sièges se libèrent, Commandes crée une commande provisoire
# pour le premier client de la liste ; si elle n'est pas payée à temps, elle est annulée ; l'annulation libère des sièges... Le système est décrit
# ci-dessous. Y a-t-il une boucle ? Est-elle forcément une erreur ? Comment la rendre sûre ?
#
# **Rappels.** Une boucle est un cycle du graphe événement → processeur → événement. `poison_loops` les cherche.

# %%
waiting_list = {
    "seating": {"order_cancelled": ["seats_released"]},
    "orders": {"seats_released": ["order_held"], "payment_timed_out": ["order_cancelled"]},
    "payments": {"order_held": ["order_paid", "payment_timed_out"]},
    "tickets": {"order_paid": ["ticket_issued"]},
}
print(t("c15_x_loop", loops=c15.poison_loops(waiting_list)))
d = Diagram(13, 5.4, title=t("c15_x_loop_title"), subtitle=t("c15_x_loop_sub"))
event_xy = {"order_cancelled": (1.5, 4.4), "seats_released": (6.5, 4.4), "order_held": (11.5, 4.4), "payment_timed_out": (6.5, 2.6),
            "order_paid": (11.5, 0.7), "ticket_issued": (4.0, 0.7)}
boxes = {e: d.box(*xy, e, w=2.3, h=0.6, kind="accent", mono=True, fontsize=9) for e, xy in event_xy.items()}
loop = set(c15.poison_loops(waiting_list)[0])
for name, x, y, inputs, outputs in (("seating", 4.0, 4.4, ["order_cancelled"], ["seats_released"]), ("orders", 9.0, 4.4, ["seats_released"], ["order_held"]),
                                    ("payments", 11.5, 2.6, ["order_held"], ["payment_timed_out", "order_paid"]),
                                    ("orders", 1.5, 2.6, ["payment_timed_out"], ["order_cancelled"]), ("tickets", 7.7, 0.7, ["order_paid"], ["ticket_issued"])):
    box = d.box(x, y, t("bb_" + name), w=1.7, h=0.7, kind="primary")
    for e in inputs:
        d.arrow(boxes[e], box, ls="--", color=RED if e in loop else None, lw=2 if e in loop else 1.4)
    for e in outputs:
        d.arrow(box, boxes[e], ls="--", color=RED if e in loop else None, lw=2 if e in loop else 1.4)
d.show()

# %% [markdown]
# **Solution.** Oui, il y a une boucle de quatre événements : annulation, sièges libérés, commande en attente, paiement expiré.
#
# Elle n'est **pas forcément fautive** : proposer le siège au client suivant est précisément le but. La différence avec le cas du
# cours est qu'elle *peut* s'arrêter, dès que quelqu'un paie ou que la liste est vide. Mais rien ne le garantit.
#
# Pour la rendre sûre, il faut une **condition d'arrêt explicite** : chaque tour consomme un client de la liste, un siège n'est
# proposé que cinq fois, ou l'on arrête la veille du concert. On ajoute un compteur dans l'événement, et une alerte quand il est
# élevé.
#
# **Vérification.** En supprimant `payment_timed_out` de la table, l'outil ne trouve plus rien. Un contrôle automatique doit
# donc accepter une liste de **boucles approuvées**, avec leur condition d'arrêt écrite à côté.
#
# > **À retenir.** Un cycle dans le graphe est une *question*, pas un verdict. La question est : « qu'est-ce qui diminue à chaque
# > tour ? » Si la réponse est « rien », la boucle est empoisonnée.
#
# ### Exercice B3 - Choisir le contenu de `concert_rescheduled`
#
# **Énoncé.** Un concert de 400 places change d'horaire. Trois processeurs réagissent : Notifications écrit aux 400 spectateurs (il a
# besoin des horaires avant et après), Billets régénère les 400 billets, Rapports note le changement. Comparez quatre contenus :
# la clé seule, la clé avec avant/après, la fiche complète du concert, et la fiche avec les 400 spectateurs. On suppose qu'il faut
# une lecture pour la fiche, et une pour la liste des spectateurs.
#
# **Rappels.** Une lecture évitée est un gain ; un champ inutile est un couplage. Et la base ne garde pas l'ancien horaire.

# %%
key = {"concert_id": "K-311"}
change = {"concert_start": {"before": "2031-06-14T20:30", "after": "2031-06-14T21:00"}}
order = c15.full_order()
sheet = {k: v for k, v in order.items() if k.startswith(("concert_", "venue_"))}
people = [{"name": order["buyer_name"], "email": order["buyer_email"], "order": f"BB-{i}"} for i in range(400)]
options = {"key": (key, 5), "change": ({**key, **change}, 2), "sheet": ({**sheet, **change}, 2), "people": ({**sheet, **change, "holders": people}, 0)}
for name, (content, reads) in options.items():
    print(t("c15_x_pay", name=name, bytes=fmt(c15.size(content), 0), reads=reads))

# %% [markdown]
# **Solution.** Comptons les lectures. Avec la clé seule : une fiche pour chacun des trois processeurs (3), et une liste de
# spectateurs pour Notifications et Billets (2), soit 5. Dès que le changement est dans l'événement, il ne reste que les deux
# listes. Avec les spectateurs inclus, plus aucune.
#
# - La **clé seule** est à écarter : l'événement est **anémique**. Même avec 5 lectures, Notifications ne connaîtra jamais
#   l'ancien horaire.
# - La version avec **les 400 spectateurs** fait gagner deux lectures, à un moment sans urgence. Elle transporte des **données
#   personnelles** vers tous les abonnés, présents et futurs, et elle est périmée dès qu'un billet est revendu.
# - Le bon choix est donc **la clé avec avant/après**. La fiche complète n'évite aucune lecture supplémentaire et ajoute du
#   couplage.
#
# **Vérification.** L'événement retenu pèse une centaine d'octets et suffit à décider. Test : chaque abonné peut-il répondre à
# « suis-je concerné, et par quoi ? » sans rien demander ? Oui.
#
# > **À retenir.** On n'arbitre pas seulement entre taille et lectures : il y a aussi ce que l'on **ne pourra plus retrouver**
# > (l'ancien horaire) et ce que l'on **ne devrait pas diffuser** (les adresses).
#
# ### Exercice B4 - Combien de temps pour rattraper une panne ?
#
# **Énoncé.** Dans le cours 1, l'e-mail tombe en panne 5 minutes, à 8 achats par seconde, avec un consommateur à 60 ms par
# e-mail.
#
# a) Retrouvez par le calcul le temps de rattrapage observé (4,6 minutes).
# b) Que se passe-t-il avec 2 consommateurs ? Avec 1 seul à 16 achats par seconde ?
# c) On veut rattraper en moins d'une minute. Combien de consommateurs faut-il ?
#
# **Rappels.** Le retard accumulé vaut $\lambda D$ (débit fois durée de la panne). Il se résorbe à la vitesse $c/s - \lambda$, la
# capacité non utilisée.

# %%
for n in (1, 2, 3, 4):
    print(t("c15_x_catch", n=n, m=fmt(c15.catch_up_time(8, 300, n, 0.06) / 60, 1)))
rates = np.linspace(1, 40, 400)
fig, ax = plt.subplots(figsize=(8.8, 4.2))
for n, color in ((1, RED), (2, BLUE), (3, GREEN)):
    minutes = np.array([c15.catch_up_time(r, 300, n, 0.06) for r in rates]) / 60
    ax.plot(rates, np.where(minutes < 30, minutes, np.nan), color=color)
    ax.plot(8, c15.catch_up_time(8, 300, n, 0.06) / 60, "o", color=color, ms=7)
    ax.text(rates[minutes < 14][-1] - 0.6, 14, f"c = {n}", color=color, ha="right", fontsize=10)
ax.set_ylim(0, 17)
ax.set_xlabel(t("c15_per_s"))
ax.set_ylabel(t("c15_x_minutes"))
title(ax, t("c15_x_catch_title"), t("c15_x_catch_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.**
#
# a) Retard : $8 \times 300 = 2\,400$ e-mails. Capacité libre : $16{,}7 - 8 = 8{,}7$ par seconde. Rattrapage : $2\,400 / 8{,}7
# \approx 277$ s, soit 4,6 minutes.
#
# b) Avec 2 consommateurs, la capacité libre passe à $33{,}3 - 8 = 25{,}3$ : elle triple presque, et le rattrapage tombe à 1,6
# minute. À 16 achats par seconde et un seul consommateur, il ne reste que 0,7 e-mail par seconde de marge : deux heures.
#
# c) Il faut $8 \times 300 / 60 = 40$ par seconde de marge, donc 48 de capacité : $48 \times 0{,}06 = 2{,}9$, soit **3**
# consommateurs. Le tableau le confirme : 1,0 minute, juste à la limite. Quatre donnent une vraie marge.
#
# **Vérification.** La simulation du cours, avec ses durées aléatoires, donnait aussi 4,6 minutes.
#
# > **À retenir.** Ce n'est pas la capacité qui compte après une panne, mais la **capacité qui reste**. Un système dimensionné
# > « juste assez » pour le quotidien ne rattrape jamais son retard.
#
# ### Exercice B5 - Les enchères des dernières places
#
# **Énoncé.** Inspiré du cas des enchères du livre. Backbeat met les 40 dernières places d'un festival aux enchères. À chaque
# offre, `bid_placed` est publié ; un processeur affiche la dernière reçue, puisque les offres ne font que monter. Beaucoup
# de clients ont une enchère automatique, qui répond aussitôt à celle d'un rival. Pour tenir la charge, on multiplie les consommateurs.
# Le lendemain, des clients se plaignent : le site affichait un prix inférieur à leur offre. Expliquez, mesurez, corrigez.
#
# **Rappels.** Les consommateurs concurrents ne vont pas tous à la même vitesse. L'ordre de lecture n'est pas l'ordre d'écriture.

# %%
bids = c15.bidding_duels()
best = max(amount for _, amount in bids)
workers = np.arange(1, 9)
fig, ax = plt.subplots(figsize=(8.8, 4.2))
for by_seat, key, color in ((False, "c15_x_any", RED), (True, "c15_x_seat", GREEN)):
    wrong = [np.mean([sum(v != best for v in c15.auction(bids, n, by_seat, np.random.default_rng(seed)).values())
                      for seed in range(50)]) for n in workers]
    ax.plot(workers, wrong, color=color, marker="o", label=t(key))
ax.set_xticks(workers)
ax.set_xlabel(t("c15_x_ncons"))
ax.set_ylabel(t("c15_x_wrong"))
ax.legend(loc="center right")
title(ax, t("c15_x_auc_title"), t("c15_x_auc_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Deux offres sur le même siège partent chez deux consommateurs. Le second termine avant le premier : l'offre de 95 €
# s'affiche, puis celle de 90 € l'écrase. Dès trois consommateurs, plus d'un siège sur quatre est mal affiché. Avec un seul consommateur, l'ordre est respecté, mais on ne tient pas la charge.
#
# La correction (en vert) : **répartir par siège**. Toutes les offres d'un même siège vont au même consommateur, dans l'ordre. On
# garde le parallélisme entre sièges. C'est l'idée des *partitions* dans les brokers de type journal.
#
# Autres réponses valables : n'accepter une écriture que si elle est **supérieure** à la valeur affichée (l'opération devient
# insensible à l'ordre), ou comparer des numéros de version. La première est même meilleure ici : elle ne dépend pas du broker.
#
# **Et le style, convient-il ?** Oui : une offre est un *fait*, beaucoup de réactions en découlent (affichage, historique, suivi des
# enchérisseurs), et le trafic explose dans les dernières minutes. Une seule étape mérite un traitement synchrone : dire à l'enchérisseur
# si son offre est retenue.
#
# **Vérification.** La courbe verte reste à zéro quel que soit le nombre de consommateurs. Limite : si toutes les offres visent
# **un seul** siège vedette, un seul consommateur travaille, et le parallélisme n'aide plus.
#
# > **À retenir.** Multiplier les consommateurs sacrifie l'ordre global. Il faut décider **sur quelle clé** l'ordre compte (le siège, le
# > compte, la commande), et ne garantir que celui-là.
#
# **Retour aux cours** [1](15_lecture_1_events_and_topology.ipynb), [2](15_lecture_2_payloads_errors_and_data_loss.ipynb) et
# [3](15_lecture_3_control_data_and_governance.ipynb).
