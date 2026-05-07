# Fundamentals of Software Architecture - *By The Book*

[Version française](README.fr.md)

Teaching Jupyter notebooks that accompany the reading of **Fundamentals of Software Architecture: A Modern
Engineering Approach** (Mark Richards and Neal Ford, 2nd edition, O'Reilly, 2025): illustrated lectures,
simulations, hand-written implementations and worked exercises, chapter by chapter. Every notebook exists in
**French and English**, with the same code.

| | |
|---|---|
| ![Dependency graph with and without rules](docs/figures/en/dependencies.png) | ![A slow bank propagates to the other services](docs/figures/en/slowness.png) |
| ![Space-based architecture, topology](docs/figures/en/in_memory_grid.png) | ![A saga undone step by step](docs/figures/en/saga.png) |

## Goal and audience

For readers who can program and want to understand architecture finely: what each concept solves, what it costs,
when to prefer something else. No prior knowledge of architecture is assumed. Every notion follows the same thread:
**the problem, the intuition, the formalisation, the experiment, the trade-offs, the key takeaway**.

Each chapter ends with an exercise notebook. Part A answers all the discussion questions the book asks (rephrased);
part B offers original exercises with full solutions, plus the katas of the book where they fit.

The running example is *Backbeat*, a fictional company that sells tickets for jazz clubs and festivals. It grows from
4 to 60 developers, and its architecture changes with it. Its figures are invented for teaching: the simulations
illustrate mechanisms, they are not benchmarks.

## Contents

### Part I - Foundations

| Chapter | Topic |
|---|---|
| 1 | [Introduction: what is software architecture?](en/01_introduction/README.md) |
| 2 | [Architectural thinking](en/02_architectural_thinking/README.md) |
| 3 | [Modularity](en/03_modularity/README.md) |
| 4 | [Architectural characteristics defined](en/04_characteristics_defined/README.md) |
| 5 | [Identifying architectural characteristics](en/05_identifying_characteristics/README.md) |
| 6 | [Measuring and governing characteristics](en/06_measuring_and_governing/README.md) |
| 7 | [The scope of characteristics: architectural quanta](en/07_scope_of_characteristics/README.md) |
| 8 | [Component-based thinking](en/08_component_based_thinking/README.md) |

### Part II - Architecture styles

| Chapter | Topic |
|---|---|
| 9 | [Foundations of architecture styles](en/09_style_foundations/README.md) |
| 10 | [Layered architecture](en/10_layered/README.md) |
| 11 | [Modular monolith](en/11_modular_monolith/README.md) |
| 12 | [Pipeline architecture](en/12_pipeline/README.md) |
| 13 | [Microkernel architecture](en/13_microkernel/README.md) |
| 14 | [Service-based architecture](en/14_service_based/README.md) |
| 15 | [Event-driven architecture](en/15_event_driven/README.md) |
| 16 | [Space-based architecture](en/16_space_based/README.md) |
| 17 | [Orchestration-driven SOA](en/17_orchestrated_soa/README.md) |
| 18 | [Microservices](en/18_microservices/README.md) |
| 19 | [Choosing the appropriate style](en/19_choosing_a_style/README.md) |
| 20 | [Architectural patterns](en/20_architectural_patterns/README.md) |

### Part III - Techniques and soft skills

| Chapter | Topic |
|---|---|
| 21 | [Architectural decisions](en/21_architectural_decisions/README.md) |
| 22 | [Analyzing architecture risk](en/22_analyzing_risk/README.md) |
| 23 | [Diagramming architecture](en/23_diagramming/README.md) |
| 24 | [Making teams effective](en/24_effective_teams/README.md) |
| 25 | [Negotiation and leadership](en/25_negotiation_and_leadership/README.md) |
| 26 | [Architectural intersections](en/26_architectural_intersections/README.md) |
| 27 | [The laws of software architecture, revisited](en/27_laws_revisited/README.md) |

## Repository layout

```
src/fr/<chapter>/, src/en/<chapter>/   notebook sources (jupytext, percent format)
fr/<chapter>/, en/<chapter>/           executed notebooks (generated)
archkit/                               Python package: charter style, architecture diagrams, bilingual labels,
                                       simulation engine, code metrics, and one module per chapter
tools/                                 build and French-English parity check
tests/                                 unit tests, including the figures quoted in the notebooks
GLOSSARY.md                            French-English terminology
```

The build refuses a diagram whose text overflows its box or whose boxes overlap. Figures follow the colour charter of
[my blog](https://gwils28.github.io/charte/).

## Installation

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
python -m ipykernel install --sys-prefix --name archkit
jupyter lab
```

Build both languages and run the checks with `make all`; a single chapter with `make chapter C=01_introduction`.

## Reference

M. Richards and N. Ford, *Fundamentals of Software Architecture*, 2nd edition, O'Reilly Media, 2025. The text and
figures of the book are not reproduced: the notebooks rephrase, explain and extend its ideas. The star ratings of the
styles are the authors', quoted for discussion.
