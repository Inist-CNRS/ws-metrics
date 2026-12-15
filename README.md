# ws-metrics

Ce dépôt rassemble tout ce qu'il faut pour **comprendre et reproduire l'évaluation des web services** de fouille de textes que nous développons.

Il a deux objectifs :

1. **Documenter les métriques** utilisées pour évaluer nos web services (précision, rappel, F-mesure…), avec leurs définitions et la manière dont nous les calculons.
2. **Partager, pour chaque web service**, le script d'évaluation, les données de référence et les résultats obtenus, afin que chacun — y compris sans être spécialiste — puisse relancer l'évaluation et retrouver les mêmes chiffres.

---

## Sommaire

- [Organisation du dépôt](#organisation-du-dépôt)
- [Les métriques](#les-métriques)
- [Les web services évalués](#les-web-services-évalués)
- [Reproduire une évaluation](#reproduire-une-évaluation)
- [Ajouter un nouveau web service](#ajouter-un-nouveau-web-service)
- [Contact](#contact)

---

## Organisation du dépôt

```text
ws-metrics/
├── doc-metrics/                  # Documentation des métriques
│   └── f-mesure.md
└── services/                     # Un dossier par web service évalué
    ├── address-kit/affiliationcountry/
    ├── biblio-ref/
    │   ├── evaluation-datas/     # Données de référence (corpus annoté)
    │   ├── evaluation-scripts/   # Script(s) d'évaluation
    │   ├── results/              # Résultats obtenus
    │   ├── README.md             # Documentation propre au service
    │   └── evaluate_tools.py     # Fonctions utilitaires d'évaluation
    ├── chem-tag/
    ├── disease-tag/
    ├── idror-detect/
    └── text-lucene/
```

Le dépôt contient deux parties :

- **`doc-metrics/`** explique *comment on mesure*.
- **`services/`** montre *ce qu'on a mesuré* pour chaque web service, avec de quoi le refaire.

---

## Les métriques

Les définitions des métriques se trouvent dans le dossier [`doc-metrics/`](doc-metrics/) :

| Métrique | Fichier | En bref |
|---|---|---|
| Précision, rappel, F-mesure | [`f-mesure.md`](doc-metrics/f-mesure.md) | Proportion de bonnes réponses parmi celles renvoyées par le service (précision), proportion des réponses attendues effectivement trouvées (rappel), et leur moyenne harmonique (F-mesure). |

---

## Les web services évalués

Chaque web service a son propre dossier dans [`services/`](services/), avec un README qui détaille le corpus utilisé, la méthode d'évaluation et les résultats.

| Web service | Dossier | Ce qu'il fait |
|---|---|---|
| affiliationcountry | [`services/address-kit/affiliationcountry`](services/address-kit/affiliationcountry/) | Détecte le pays à partir d'une affiliation. |
| biblio-ref | [`services/biblio-ref`](services/biblio-ref/) | Traite les références bibliographiques. *(à préciser)* |
| chem-tag | [`services/chem-tag`](services/chem-tag/) | Repère les entités chimiques dans un texte. |
| disease-tag | [`services/disease-tag`](services/disease-tag/) | Repère les noms de maladies dans un texte. |
| idror-detect | [`services/idror-detect`](services/idror-detect/) | *(à compléter)* |
| text-lucene | [`services/text-lucene`](services/text-lucene/) | *(à compléter)* |

### Contenu type d'un dossier de service

| Élément | Rôle |
|---|---|
| `evaluation-datas/` | Les données de référence sur lesquelles le service est évalué. |
| `evaluation-scripts/` | Le ou les scripts qui interrogent le service, comparent ses réponses aux données de référence et calculent les métriques. |
| `results/` | Les résultats obtenus (scores, fichiers de sortie). |
| `README.md` | La documentation propre au service : origine du corpus, choix d'évaluation, lecture des résultats. |
