# %% [markdown]
# # Chapitre 20 - Exercices
#
# [English version](../../en/20_architectural_patterns/20_exercises.ipynb)
#
# La partie A répond aux questions de discussion que le livre pose pour ce chapitre (reformulées ici). La partie B propose des
# exercices originaux sur Backbeat, qui suivent le plan **énoncé, rappels, solution, vérification, à retenir**. Cherchez d'abord
# seul, puis poursuivez la lecture.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A4 | Questions du livre | séparation, orchestration, brokers, CQRS |
# | B1 | Style, patron, solution ou slogan ? | vocabulaire |
# | B2 | Vérifier que le métier reste au centre | hexagone, contrôle automatique |
# | B3 | « Où est mon billet ? » | CQRS, relire ses propres écritures |
# | B4 | Découper les brokers réduit-il les pannes ? | moyenne et pire cas |
# | B5 | Le flux de remboursement | orchestration, décision écrite |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch20_patterns as c20
from archkit import metrics
from archkit.diagrams import Sequence
from archkit.plotting import set_style, title, GREEN, BLUE, AMBER, RED
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Citez deux patrons qui séparent les préoccupations métier et les préoccupations d'exploitation.**
#
# L'**architecture hexagonale** (ports et adaptateurs), qui place le métier au centre du code et relie les techniques par des interfaces ; et le
# **maillage de services**, bâti sur des side-cars, qui sort l'exploitation du service pour la placer dans un programme voisin. Le premier est d'usage
# général, le second vise les architectures distribuées.
#
# **A2. Quel composant un flux orchestré possède-t-il, qu'un flux chorégraphié n'a pas ?**
#
# Un **orchestrateur** (ou médiateur) : un service qui connaît les étapes, envoie les ordres, garde l'état et traite les erreurs. En chorégraphie, cette
# connaissance est répartie entre les services.
#
# **A3. Avantages et inconvénients d'un broker unique dans une architecture à événements ?**
#
# *Avantages* : un seul endroit où trouver les canaux, le moins d'infrastructure possible, une surveillance et une gouvernance centralisées. *Inconvénients* : sa
# panne arrête tous les flux, son débit plafonne tout le système, et il ignore les frontières entre domaines.
#
# **A4. Quelles sont les deux opérations que CQRS sépare ?**
#
# Les **écritures** (commandes, qui modifient l'état) et les **lectures** (requêtes, qui le consultent). Chacune peut avoir sa base, son modèle, ses droits et
# son dimensionnement. Une synchronisation, souvent asynchrone, relie les deux.

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - Style, patron, solution ou slogan ?
#
# **Énoncé.** Classez ces phrases entendues en réunion.
#
# 1. « On passe en microservices. »
# 2. « On met Kafka. »
# 3. « Les écrans publics lisent une copie, les ventes écrivent dans l'original. »
# 4. « Toujours une base par service, c'est une bonne pratique. »
# 5. « Après cinq échecs, on arrête d'appeler la banque pendant dix secondes. »
# 6. « On déploie Envoy à côté de chaque service. »
# 7. « Un service dédié pilote le remboursement, étape par étape. »
# 8. « Le système est un ensemble de processeurs qui réagissent à des événements. »
#
# **Rappels.** Style : la forme générale. Patron : une réponse à un problème dans un contexte. Solution : un produit ou du code.

# %% [markdown]
# **Solution.**
#
# | # | Nature | Commentaire |
# |---|---|---|
# | 1 | Style | annoncé sans le problème à résoudre : demander « pourquoi ? » |
# | 2 | Solution | quel patron met-elle en œuvre : publication et abonnement, journal, CQRS ? |
# | 3 | Patron | CQRS, dans une forme simple |
# | 4 | Slogan | « toujours » efface le contexte ; la phrase devient un patron si l'on ajoute quand et à quel prix |
# | 5 | Patron | le disjoncteur, avec ses réglages |
# | 6 | Solution | Envoy est un mandataire ; déployé ainsi, il sert de side-car |
# | 7 | Patron | orchestration |
# | 8 | Style | architecture pilotée par les événements |
#
# **Vérification.** Pour chaque solution (2 et 6), vous devez pouvoir nommer le patron, puis le problème. Si l'un des deux manque, la décision n'est pas mûre.
#
# > **À retenir.** Une phrase qui contient « toujours » ou « jamais » n'est pas un patron. Un patron contient un « quand ».
#
# ### Exercice B2 - Vérifier que le métier reste au centre
#
# **Énoncé.** L'équipe a adopté l'hexagone. La règle est : *le module `domain` n'importe aucun autre module*. Un mois plus tard, un développeur pressé ajoute dans
# `domain` un appel direct à la table SQL. Écrivez un contrôle qui le détecte. Suffit-il de vérifier les modules du projet ?
#
# **Rappels.** `metrics.imports_graph` donne le graphe des dépendances entre des fichiers source ; `c20.PROJECT` contient un petit projet.

# %%
def violations(sources):
    graph = metrics.imports_graph(sources)
    return [("domain", target) for target in graph.successors("domain")]


hurried = {**c20.PROJECT, "domain": "import sql_orders\nimport sqlite3\nclass RefundDesk:\n    pass\n"}
for sources in (c20.PROJECT, hurried):
    found = violations(sources)
    print(t("c20_x_ok", n=len(sources)) if not found else "; ".join(t("c20_x_viol", a=a, b=b) for a, b in found))

# %% [markdown]
# **Solution.** Le contrôle détecte `sql_orders`. Mais il **ne voit pas** `sqlite3`, qui n'est pas un module du projet. Or c'est exactement une technique que
# le métier ne devrait pas connaître. Il faut donc une seconde règle : une **liste blanche** des bibliothèques permises dans `domain` (`datetime`, `decimal`,
# `dataclasses`...), et tout le reste est refusé.
#
# **Vérification.** Ajoutez `import urllib.request` dans `domain` : le contrôle actuel reste muet, la liste blanche l'arrêterait.
#
# > **À retenir.** Une architecture hexagonale sans contrôle dure jusqu'à la première urgence. Et un contrôle qui passe au vert ne prouve que ce qu'il regarde.
#
# ### Exercice B3 - « Où est mon billet ? »
#
# **Énoncé.** Avec CQRS, Nina achète un billet, ouvre « mes billets »... et la page est vide. Elle rachète. Le modèle de lecture a 0,8 seconde de retard en
# moyenne. Comparez trois réponses : ne rien faire ; faire attendre la page jusqu'à ce que le modèle de lecture ait atteint la *position* de l'achat dans le
# journal ; lire la base d'écriture pour cette page seulement.
#
# **Rappels.** Le retard suit ici une loi exponentielle (hypothèse) : la part des clients surpris après $d$ secondes vaut $e^{-d/0{,}8}$.

# %%
delays = np.linspace(0, 4, 41)
strategies = (("naive", "c20_x_naive", RED), ("wait", "c20_x_wait", GREEN), ("primary", "c20_x_primary", BLUE))
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.2))
for strategy, key, color in strategies:
    outcome = np.array([c20.sees_own_write(d, strategy, np.random.default_rng(6)) for d in delays])
    axes[0].plot(delays, outcome[:, 0], color=color, label=t(key), ls="--" if strategy == "primary" else "-")
    axes[1].plot(delays, 1000 * outcome[:, 1], color=color)
axes[0].legend(loc="upper right")
axes[0].set_ylabel(t("c20_share_customers"))
axes[1].set_ylabel(t("c20_ms"))
for ax in axes:
    ax.set_xlabel(t("c20_x_delay"))
title(axes[0], t("c20_x_own_a"), t("c20_x_own_a_sub"))
title(axes[1], t("c20_x_own_b"), t("c20_x_own_b_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Un client rapide ouvre la page une seconde après l'achat : près de 29 % d'entre eux ne voient pas leur billet.
#
# - **Attendre la position** : personne n'est surpris, et l'attente moyenne dépasse à peine 200 ms à une seconde. Il faut transporter la position de l'achat jusqu'à la page.
#   Et prévoir un délai maximal : si la synchronisation est en panne, l'attente serait sans fin.
# - **Lire la base d'écriture** : toujours juste, 9 ms de plus seulement. Mais on remet des lectures sur la base que l'on voulait protéger. C'est raisonnable pour *une* page, vue *une* fois
#   par achat, pas pour le catalogue.
# - **Ne rien faire** peut convenir si l'on **le dit** : « Votre billet arrive dans quelques instants ». C'est souvent la réponse la moins chère.
#
# **Vérification.** $e^{-1/0{,}8} \approx 0{,}287$ : la courbe rouge passe bien par 29 % à une seconde.
#
# > **À retenir.** La cohérence à terme gêne surtout l'auteur de la modification. Garantir que chacun relise **ses propres écritures** suffit souvent, sans exiger que
# > tout le monde voie tout immédiatement.
#
# ### Exercice B4 - Découper les brokers réduit-il les pannes ?
#
# **Énoncé.** Un broker connaît 3 pannes par an, de 2 heures en moyenne. L'architecte propose d'en mettre un par domaine « pour avoir moins de pannes ». On suppose le trafic réparti à
# parts égales. Combien de pannes par an avec 3 brokers ? Quel impact total ? Que gagne-t-on vraiment ?
#
# **Rappels.** L'impact d'une panne est sa durée multipliée par la part du trafic touchée. Cherchez d'abord à la main : $n$ brokers, $3n$ pannes, chacune touche $1/n$ du trafic.

# %%
sizes = (1, 2, 3, 6)
runs = {n: c20.yearly_outages(n, np.random.default_rng(4)) for n in sizes}
fig, ax = plt.subplots(figsize=(9, 4.3))
for j, (key, color) in enumerate((("c20_x_total", BLUE), ("c20_x_worst", AMBER))):
    for i, n in enumerate(sizes):
        values = runs[n][1 + j]
        low, high = np.percentile(values, [5, 95])
        ax.plot([i + 0.24 * j - 0.12] * 2, [low, high], color=color, lw=7, alpha=0.45, solid_capstyle="butt")
        ax.plot(i + 0.24 * j - 0.12, values.mean(), "o", color=color, ms=8, label=t(key) if i == 0 else None)
ax.set_xticks(range(4), sizes)
ax.set_xlabel(t("c20_x_n"))
ax.set_ylabel(t("c20_x_hours"))
ax.legend(loc="upper right")
title(ax, t("c20_x_out_title"), t("c20_x_out_sub"))
fig.tight_layout()
plt.show()
for n in sizes:
    count, impact, worst = runs[n]
    print(t("c20_x_out_print", n=n, count=fmt(count.mean(), 1), mean=fmt(impact.mean(), 1), worst=fmt(worst.mean(), 1)))

# %% [markdown]
# **Solution.** Avec 3 brokers, on aura **plus** de pannes : 9 par an au lieu de 3. L'impact moyen, lui, ne bouge pas : $3n \times 2 \times 1/n = 6$ heures équivalentes par an, quel que
# soit $n$. L'argument de l'architecte est donc faux.
#
# Ce que l'on gagne est ailleurs : la **pire panne** passe de 3,4 à 1,8 heure équivalente, et les années se ressemblent davantage. On échange quelques gros accidents contre beaucoup de petits.
#
# Est-ce un bon échange ? Oui si une panne totale coûte bien plus que trois pannes partielles : ouverture d'un festival, contrats, réputation. Non si l'équipe d'astreinte est
# déjà débordée, car elle interviendra trois fois plus souvent.
#
# **Vérification.** Les points bleus sont alignés à 6 ; les points ambre descendent. Limite du modèle : les pannes sont supposées indépendantes. Une même mise à jour ratée sur les trois brokers les
# arrêterait ensemble.
#
# > **À retenir.** Isoler ne supprime pas les pannes, cela en change la **forme**. Demandez toujours si l'on parle de la moyenne ou du pire cas.
#
# ### Exercice B5 - Le flux de remboursement
#
# **Énoncé.** Pour rembourser, il faut annuler le billet, rendre l'argent, libérer le siège, corriger la part de la salle et prévenir le client. La banque refuse parfois (carte expirée), et il
# faut alors attendre une réponse du client pendant plusieurs jours. Orchestration ou chorégraphie ? Rédigez la décision en quelques lignes.
#
# **Rappels.** Le critère du cours : la complexité des cas d'erreur, plus que le nombre d'étapes.

# %%
s = Sequence([t("c20_x_refund"), t("bb_tickets"), t("bb_payments"), t("bb_notifications")], title=t("c20_x_seq_title"),
             subtitle=t("c20_x_seq_sub"), width=12.5, kinds=["plum", "primary", "primary", "primary"])
s.call(0, 1, t("c20_x_void"))
s.reply(1, 0, t("c20_x_voided"))
s.call(0, 2, t("c20_x_pay"))
s.fail(2, t("c20_x_denied"))
s.reply(2, 0, t("c20_x_denied"))
s.call(0, 1, t("c20_x_restore"), color=RED)
s.send(0, 3, t("c20_x_human"))
s.work(0, t("c20_x_state"), kind="plum")
s.show()

# %%
for links, key in ((c20.choreography_links, "c20_l_chor"), (c20.orchestration_links, "c20_l_orch")):
    print(t("c20_x_link_print", name=t(key), n=len(links(5, True))))

# %% [markdown]
# **Solution.** **Orchestration.** Une décision possible, au format court du chapitre 21 :
#
# > **Contexte.** Cinq étapes, dont une qui échoue régulièrement et demande l'avis du client pendant des jours. Le support doit pouvoir répondre à « où en est mon remboursement ? ».
# >
# > **Décision.** Un service Remboursements pilote le flux et en conserve l'état. Il annonce le résultat final par un événement, `refund_completed`, auquel Reversements et Rapports s'abonnent.
# >
# > **Conséquences.** L'état est consultable, l'annulation est écrite à un seul endroit. En contrepartie, un service de plus à maintenir, qui connaît tous les autres ; il doit être redondant.
#
# **Vérification.** Le calcul des liens donne *égalité* (14 et 14) : il ne suffit pas à trancher. Ce qui décide, c'est l'attente de plusieurs jours et la question du support, deux besoins
# d'**état**. Notez que la solution est **mixte** : orchestration pour le cœur, événement pour les conséquences.
#
# > **À retenir.** Un chiffre éclaire une décision, il ne la prend pas. Et les deux patrons cohabitent très bien dans le même flux.
#
# **Retour aux cours** [1](20_lecture_1_reuse_and_communication.ipynb) et [2](20_lecture_2_cqrs_and_broker_domain.ipynb).
