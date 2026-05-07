# Fundamentals of Software Architecture - *By The Book*

[English version](README.md)

Notebooks Jupyter pédagogiques qui accompagnent la lecture de **Fundamentals of Software Architecture: A Modern
Engineering Approach** (Mark Richards et Neal Ford, 2e édition, O'Reilly, 2025) : cours illustrés, simulations,
implémentations à la main et exercices corrigés, chapitre par chapitre. Chaque notebook existe en **français et en
anglais**, avec le même code.

| | |
|---|---|
| ![Graphe de dépendances avec et sans règles](docs/figures/fr/dependencies.png) | ![La lenteur de la banque se propage aux autres services](docs/figures/fr/slowness.png) |
| ![Architecture basée sur l'espace, topologie](docs/figures/fr/in_memory_grid.png) | ![Une saga défaite étape par étape](docs/figures/fr/saga.png) |

## Objectif et public

Pour les lecteurs qui savent programmer et veulent comprendre finement l'architecture : ce que chaque concept résout, ce
qu'il coûte, quand préférer autre chose. Aucune connaissance préalable en architecture n'est supposée. Chaque notion
suit le même fil : **le problème, l'intuition, la formalisation, l'expérience, les compromis, ce qu'il faut retenir**.

Chaque chapitre se termine par un notebook d'exercices. La partie A répond à toutes les questions de discussion posées
par le livre (reformulées) ; la partie B propose des exercices originaux entièrement corrigés, ainsi que les katas du
livre quand ils s'y prêtent.

Le fil rouge est *Backbeat*, une entreprise fictive qui vend des billets pour des clubs de jazz et des festivals. Elle
passe de 4 à 60 développeurs, et son architecture change avec elle. Ses chiffres sont inventés pour l'enseignement : les
simulations illustrent des mécanismes, ce ne sont pas des mesures de performance.

## Sommaire

### Partie I - Fondations

| Chapitre | Sujet |
|---|---|
| 1 | [Introduction : qu'est-ce que l'architecture logicielle ?](fr/01_introduction/README.md) |
| 2 | [Penser en architecte](fr/02_architectural_thinking/README.md) |
| 3 | [La modularité](fr/03_modularity/README.md) |
| 4 | [Définir les caractéristiques d'architecture](fr/04_characteristics_defined/README.md) |
| 5 | [Identifier les caractéristiques](fr/05_identifying_characteristics/README.md) |
| 6 | [Mesurer et gouverner les caractéristiques](fr/06_measuring_and_governing/README.md) |
| 7 | [La portée des caractéristiques : les quanta](fr/07_scope_of_characteristics/README.md) |
| 8 | [Penser en composants](fr/08_component_based_thinking/README.md) |

### Partie II - Styles d'architecture

| Chapitre | Sujet |
|---|---|
| 9 | [Les bases des styles d'architecture](fr/09_style_foundations/README.md) |
| 10 | [L'architecture en couches](fr/10_layered/README.md) |
| 11 | [Le monolithe modulaire](fr/11_modular_monolith/README.md) |
| 12 | [L'architecture en pipeline](fr/12_pipeline/README.md) |
| 13 | [L'architecture micronoyau](fr/13_microkernel/README.md) |
| 14 | [L'architecture basée sur des services](fr/14_service_based/README.md) |
| 15 | [L'architecture pilotée par les événements](fr/15_event_driven/README.md) |
| 16 | [L'architecture basée sur l'espace](fr/16_space_based/README.md) |
| 17 | [La SOA orchestrée](fr/17_orchestrated_soa/README.md) |
| 18 | [Les microservices](fr/18_microservices/README.md) |
| 19 | [Choisir le bon style](fr/19_choosing_a_style/README.md) |
| 20 | [Les patrons d'architecture](fr/20_architectural_patterns/README.md) |

### Partie III - Techniques et savoir-être

| Chapitre | Sujet |
|---|---|
| 21 | [Les décisions d'architecture](fr/21_architectural_decisions/README.md) |
| 22 | [Analyser les risques](fr/22_analyzing_risk/README.md) |
| 23 | [Dessiner l'architecture](fr/23_diagramming/README.md) |
| 24 | [Rendre les équipes efficaces](fr/24_effective_teams/README.md) |
| 25 | [Négociation et leadership](fr/25_negotiation_and_leadership/README.md) |
| 26 | [Les intersections de l'architecture](fr/26_architectural_intersections/README.md) |
| 27 | [Les lois de l'architecture, revisitées](fr/27_laws_revisited/README.md) |

## Organisation du dépôt

```
src/fr/<chapitre>/, src/en/<chapitre>/   sources des notebooks (jupytext, format percent)
fr/<chapitre>/, en/<chapitre>/           notebooks exécutés (générés)
archkit/                                 paquet Python : charte graphique, diagrammes d'architecture, libellés
                                         bilingues, moteur de simulation, métriques de code, un module par chapitre
tools/                                   construction et contrôle de parité français-anglais
tests/                                   tests unitaires, dont les chiffres cités dans les notebooks
GLOSSARY.md                              terminologie français-anglais
```

La construction refuse un diagramme dont un texte déborde de sa boîte ou dont les boîtes se chevauchent. Les figures
suivent la charte graphique de [mon blog](https://gwils28.github.io/charte/).

## Installation

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
python -m ipykernel install --sys-prefix --name archkit
jupyter lab
```

Pour construire les deux langues et lancer les contrôles : `make all` ; pour un seul chapitre :
`make chapter C=01_introduction`.

## Référence

M. Richards et N. Ford, *Fundamentals of Software Architecture*, 2e édition, O'Reilly Media, 2025. Les textes et les
figures du livre ne sont pas reproduits : les notebooks reformulent, expliquent et prolongent ses idées. Les notes en
étoiles des styles sont celles des auteurs, citées pour être discutées.
