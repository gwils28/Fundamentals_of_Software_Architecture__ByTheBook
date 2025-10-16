# %% [markdown]
# # Chapitre 12 - Exercices
#
# [English version](../../en/12_pipeline/12_exercises.ipynb)
#
# La partie A répond aux questions de discussion du livre pour ce chapitre (reformulées). La partie B propose des
# exercices originaux : **énoncé, rappels, solution, vérification, à retenir**. Cherchez d'abord seul.
#
# | Exercice | Sujet | Notion |
# |---|---|---|
# | A1 à A6 | Questions du livre | tuyaux, filtres, cloud, partitionnement |
# | B1 | Nommer le type de chaque filtre | rôles |
# | B2 | Dimensionner la nuit du festival | goulet |
# | B3 | Écarter les doublons, puis dupliquer le filtre | filtre avec mémoire |
# | B4 | Un embranchement plutôt que deux lectures | sorties multiples |
# | B5 | Pipeline ou pas ? | choix de style |

# %%
from archkit.i18n import set_lang, t, fmt
set_lang("fr")
import numpy as np
import matplotlib.pyplot as plt
from archkit import ch12_pipeline as c12
from archkit.diagrams import Diagram
from archkit.plotting import set_style, title, GREEN, AMBER, COLORS
set_style()

# %% [markdown]
# ## Partie A - Questions du livre
#
# **A1. Un tuyau peut-il aller dans les deux sens ?**
#
# Non, dans ce style, un tuyau va dans un seul sens, en général d'un filtre à un autre. Si un filtre a besoin de répondre au
# précédent, deux explications sont probables : les tâches sont mal découpées (il faut fusionner ou redessiner les deux
# filtres), ou le problème n'est pas un pipeline.
#
# **A2. Quels sont les quatre types de filtres, et à quoi servent-ils ?**
#
# Le **producteur** fait entrer les données. Le **transformateur** les modifie ou les enrichit. Le **testeur** vérifie une
# condition et laisse passer, ou non. Le **consommateur** termine le flux : il enregistre ou affiche.
#
# **A3. Un filtre peut-il envoyer ses données dans plusieurs tuyaux ?**
#
# Oui. Un filtre peut alimenter plusieurs suites : la même vente vers le reversement et vers le rapport. Un testeur peut aussi
# aiguiller, le « oui » d'un côté, le « non » de l'autre. Chaque tuyau reste à sens unique. Prudence si les aiguillages se
# multiplient : le pipeline devient un labyrinthe, et les événements conviennent mieux.
#
# **A4. Pourquoi ce style convient-il au cloud ?**
#
# Ses filtres sont petits, indépendants et le plus souvent sans mémoire. Chacun peut devenir une fonction à la demande ou un
# conteneur, lancé quand il y a du travail et dupliqué au besoin, avec un service qui les enchaîne. Un pipeline modeste
# peut aussi s'y installer en un seul bloc. Le prix du découpage : chaque tuyau traverse le réseau.
#
# **A5. Partitionnement technique ou par domaine ?**
#
# **Technique** : le code est rangé selon le type de traitement (lire, transformer, tester, écrire), et non selon les sujets de
# l'entreprise.
#
# **A6. Comment ce style favorise-t-il la modularité ?**
#
# Chaque filtre a une tâche, un contrat d'entrée, un contrat de sortie, et ignore ses voisins. On peut le remplacer, le tester
# seul, en insérer un autre, ou le réutiliser dans une autre chaîne. La limite : tant que tout est livré ensemble, cette
# modularité profite au code, pas à l'exécution.

# %% [markdown]
# ## Partie B - Exercices sur Backbeat
#
# ### Exercice B1 - Nommer le type de chaque filtre
#
# **Énoncé.** Donnez le type de chaque étape. Deux d'entre elles sont mal conçues : lesquelles ?
#
# 1. Recevoir les mesures des portiques d'entrée.
# 2. Convertir l'heure locale de la salle en heure universelle.
# 3. Ne garder que les entrées des concerts du soir.
# 4. Ajouter le nom du concert à partir de son numéro.
# 5. Corriger les heures manquantes et supprimer les mesures en double.
# 6. Demander au filtre 2 le fuseau horaire quand il manque.
# 7. Afficher l'affluence par quart d'heure.
#
# **Rappels.** Comptez ce qui entre et ce qui sort. Une étape décrite avec « et » en contient souvent deux.
#
# **Solution.**
#
# | Étape | Type | Remarque |
# |---|---|---|
# | 1 | producteur | rien n'entre par un tuyau |
# | 2 | transformateur | un pour un |
# | 3 | testeur | oui ou non |
# | 4 | transformateur | enrichit |
# | 5 | **mal conçue** | transformateur *et* testeur : à séparer |
# | 6 | **mal conçue** | remonte le courant : le filtre 2 doit fournir le fuseau dans l'enregistrement |
# | 7 | consommateur | affiche, le flux s'arrête |
#
# **Vérification.** Après correction, chaque étape se dit en une phrase sans « et », et toutes les flèches vont dans le même
# sens.
#
# > **À retenir.** Quand un filtre a besoin d'une information, elle doit **voyager avec l'enregistrement**. C'est au contrat de
# > s'agrandir, pas aux flèches de se retourner.
#
# ### Exercice B2 - Dimensionner la nuit du festival
#
# **Énoncé.** Le travail doit finir en 30 minutes. Avec les durées du cours (2, 1, 1, 8, 2 et 3 ms), combien d'ouvriers
# faut-il par filtre pour 400 000 ventes ? Pour 1,2 million ?
#
# **Rappels.** Pour traiter $n$ ventes de $s$ secondes en $T$ secondes, il faut au moins $n \times s / T$ ouvriers, arrondi
# au-dessus.

# %%
volumes = np.arange(50_000, 1_250_001, 25_000)
need = {name: [c12.workers_needed(int(n), 30)[name] for n in volumes] for name in c12.STAGE_MS}
fig, ax = plt.subplots(figsize=(8.8, 4.4))
for name, color in (("add_terms", COLORS[0]), ("total_by_venue", COLORS[1]), ("read_sales", COLORS[2])):
    ax.step(volumes / 1000, need[name], where="post", color=color, label=t(f"c12_f_{name}").replace("\n", " "))
ax.set(xlabel=t("c12_x_need_x"), ylabel=t("c12_x_need_y"), ylim=(0, 6.5))
ax.legend(loc="upper left")
title(ax, t("c12_x_need_title"), t("c12_x_need_sub"))
fig.tight_layout()
plt.show()
for n in (400_000, 1_200_000):
    print(t("c12_x_need_row", n=fmt(n, 0), x=", ".join(f"{k} {v}" for k, v in c12.workers_needed(n, 30).items())))

# %% [markdown]
# **Solution.** Pour 400 000 ventes : deux ouvriers sur « Ajouter le contrat », un partout ailleurs. Pour 1,2 million : six sur
# ce filtre, deux sur « Lire les ventes », « Calculer les parts » et « Total par salle », un pour les autres.
#
# **Vérification.** $400\,000 \times 0{,}008 / 1800 \approx 1{,}8$, donc 2. $1\,200\,000 \times 0{,}008 / 1800 \approx 5{,}3$, donc 6.
#
# Deux pièges. « Total par salle » a une mémoire : pour en avoir deux, il faut réunir les totaux partiels à la fin. Et ce calcul
# ne laisse aucune marge : il suppose des durées parfaitement régulières et aucune panne. Une réserve d'un tiers est prudente.
# Avant d'ajouter des ouvriers, on peut aussi se demander pourquoi ce filtre prend 8 ms : garder en mémoire les contrats des
# 150 salles le rendrait presque gratuit.
#
# > **À retenir.** Dimensionner, c'est diviser le travail par le temps, filtre par filtre. Mais la meilleure façon d'élargir un
# > goulet est souvent de **supprimer le travail inutile**.
#
# ### Exercice B3 - Écarter les doublons
#
# **Énoncé.** Après une coupure réseau, 400 ventes sur 10 000 sont arrivées deux fois. Écrivez un filtre qui les écarte. Il est
# lent, on le copie : que se passe-t-il avec 2, 4 puis 8 copies ? Comment réparer ?
#
# **Rappels.** Reconnaître un doublon oblige à se souvenir des numéros déjà vus : le filtre a une mémoire.

# %%
def new_seen_before():
    seen = set()

    def first_time(record):
        known = record["sale"] in seen
        seen.add(record["sale"])
        return not known
    return c12.Filter(first_time, "tester", needs=["sale"])


lines = list(c12.sales_lines(10_000))
chain = c12.read_sales | c12.parse | new_seen_before() | c12.is_valid | c12.count_by_channel
chain.run(lines + lines[:400])
print(t("c12_rejects", name="first_time", n=len(chain.rejected["first_time"])))
keys = np.random.default_rng(2).permutation(np.r_[np.arange(10_000), np.arange(400)])
copies = [1, 2, 4, 8]
fig, ax = plt.subplots(figsize=(8, 4))
for shift, routing, color in ((-0.2, "random", AMBER), (0.2, "key", GREEN)):
    missed = [c12.missed_duplicates(keys, w, routing, np.random.default_rng(1)) / 400 for w in copies]
    ax.bar(np.arange(4) + shift, missed, 0.36, color=color, label=t(f"c12_x_{routing}"))
    for i, v in enumerate(missed):
        ax.text(i + shift, v + 0.02, fmt(v, 0, pct=True), ha="center", fontsize=9.5)
ax.set_xticks(range(4), copies)
ax.set(ylim=(0, 1), xlabel=t("c12_x_dup_x"), ylabel=t("c12_x_dup_y"))
ax.legend(loc="upper left")
title(ax, t("c12_x_dup_title"), t("c12_x_dup_sub"))
fig.tight_layout()
plt.show()

# %% [markdown]
# **Solution.** Avec une seule copie, les 400 doublons sont trouvés. Avec plusieurs copies et des ventes réparties au hasard, les
# deux exemplaires d'une vente tombent souvent chez deux ouvriers différents, qui ne se parlent pas : environ la moitié des
# doublons passent avec deux copies, près de neuf sur dix avec huit. Rien ne signale l'erreur : le programme va plus vite, et le
# résultat est faux.
#
# La réparation : envoyer chaque vente à un ouvrier choisi **d'après son numéro** (par exemple le reste de la division par le
# nombre de copies). Deux exemplaires arrivent forcément au même endroit, et plus rien ne passe.
#
# **Vérification.** Au hasard, deux exemplaires se retrouvent chez le même ouvrier avec la probabilité $1/w$ ; on s'attend donc à
# manquer $1 - 1/w$ des doublons : 50 %, 75 %, 87,5 %. La simulation retrouve ces ordres de grandeur.
#
# > **À retenir.** Avant de copier un filtre, demandez : « se souvient-il de quelque chose ? » Si oui, les données doivent être
# > réparties selon la clé dont il se souvient.
#
# ### Exercice B4 - Un embranchement plutôt que deux lectures
#
# **Énoncé.** Le reversement et le rapport du matin lisent et vérifient chacun les mêmes ventes. Dessinez une version qui ne les
# lit qu'une fois. Que gagne-t-on, que perd-on ?
#
# **Rappels.** Un filtre peut alimenter plusieurs tuyaux.

# %%
d = Diagram(13.5, 4.4, title=t("c12_x_fork_title"), subtitle=t("c12_x_fork_sub"), scale=0.8)
first = c12.draw_chain(d, ["read_sales", "parse", "is_valid", "is_paid"], 2.4, x0=1.0, w=1.5, dx=1.95)
up = c12.draw_chain(d, ["add_terms", "compute_share", "total_by_venue"], 3.6, x0=8.95, w=1.45, dx=1.85)
down = d.box(8.95, 1.3, t("c12_f_count_by_channel"), w=1.45, h=0.95, kind="plum", fontsize=9)
d.arrow(first[-1], up[0], lw=2.4, color=AMBER, src="right", dst="left")
d.arrow(first[-1], down, lw=2.4, color=AMBER, src="right", dst="left")
c12.role_legend(d)
d.show()
venues, channels, read = c12.forked_run(lines)
same = venues == c12.settlement.run(lines) and channels == c12.report.run(lines)
print(t("c12_x_same", x=t("c12_yes" if same else "c12_no")))
print(t("c12_x_fork_print", a=fmt(2 * read, 0), b=fmt(read, 0)))

# %% [markdown]
# **Solution.**
#
# | | Deux pipelines séparés | Un embranchement |
# |---|---|---|
# | Lectures et contrôles | faits deux fois | **faits une fois** |
# | Mêmes ventes des deux côtés | pas garanti si une vente arrive entre les deux | **garanti** |
# | Panne du rapport | sans effet sur le reversement | peut arrêter les deux |
# | Horaires | chacun le sien | forcément communs |
# | Branche lente | sans effet sur l'autre | la freine, si les tuyaux sont limités |
#
# **Vérification.** Les résultats sont identiques, pour deux fois moins de lignes lues.
#
# Pour Backbeat, le reversement est vital et le rapport ne l'est pas. Lire 10 000 lignes deux fois ne coûte rien : garder deux
# pipelines est raisonnable. À des dizaines de millions de lignes, l'embranchement s'impose, avec une branche « rapport » qui a
# le droit d'échouer seule.
#
# > **À retenir.** Mettre en commun une étape économise du travail et **lie les destins**. Demandez toujours : si l'une des
# > branches tombe, que doit faire l'autre ?
#
# ### Exercice B5 - Pipeline ou pas ?
#
# **Énoncé.** Pour chaque besoin, dites si un pipeline convient, et proposez une alternative sinon.
#
# 1. Transformer les affiches envoyées par les salles : redimensionner, compresser, ajouter le logo, publier.
# 2. Le parcours d'achat, où le client revient en arrière, change de siège, hésite.
# 3. Importer chaque semaine le programme de 150 salles, dans des formats différents.
# 4. Traiter un litige : selon la réponse du client, de la banque et de la salle, la suite change.
# 5. Mesurer en continu les temps de réponse du site et alerter quand ils se dégradent.
#
# **Rappels.** Le style demande des étapes distinctes, ordonnées, à sens unique, dont le déroulement est prévisible.
#
# **Solution.**
#
# | Besoin | Pipeline ? | Pourquoi, ou quelle alternative |
# |---|---|---|
# | 1 | oui | étapes nettes, toujours dans le même ordre |
# | 2 | non | dialogue, retours en arrière : un module classique, piloté par l'interface |
# | 3 | oui, avec une nuance | un pipeline par format d'entrée puis une partie commune ; si chaque salle a ses règles, des greffons (chapitre 13) |
# | 4 | non | chemin imprévisible : événements ou orchestration (chapitre 15) |
# | 5 | oui | mesures, calcul, comparaison au seuil, alerte : une surveillance est souvent un pipeline |
#
# **Vérification.** Le test : peut-on dessiner le trajet **avant** de connaître les données ? Oui pour 1, 3 et 5. Non pour 2 et 4.
#
# > **À retenir.** Ce n'est pas la taille du problème qui décide, mais sa **forme** : un pipeline va bien à ce qui coule.
#
# **Retour au** [cours 1](12_lecture_1_pipes_and_filters.ipynb) ou au
# [cours 2](12_lecture_2_bottleneck_and_governance.ipynb).
