# *idRorDetect -  Association d’un identifiant ROR à une adresse d’affiliation*

Ce web service renvoie pour une affiliation donnée son ROR associé et d'autres informations complémentaires. Plus d'information sont disponible sur la fiche [Istex TDM](https://services.istex.fr/associer-un-identifiant-ror-a-une-adresse-daffiliation/) associée.

## Données
Le corpus a été constitué à partir des données d’OpenAlex, en utilisant la requête "climate change". OpenAlex associe à de nombreuses affiliations un ou plusieurs identifiants ROR pour les organismes concernés.

Il comprend 532 affiliations, après un pré-traitement excluant :
- les affiliations dont la ville ne correspond pas à celle du ROR proposé par OpenAlex ;
- les affiliations pour lesquelles plusieurs ROR sont proposés.

Le corpus est disponible sur [Ortolang](https://www.ortolang.fr/market/corpora/tdm-dataset-ror). 

## Lancer l'évaluation

### Installation

Installer les dépendances listées dans le fichier `requirements.txt` :
```sh
pip install -r requirements.txt
```

### Exécution
Le script `evaluation_idRor.py` permet d'évaluer le web service sur un corpus. Il se lance en ligne de commande, avec le chemin du corpus en argument :
```
python evaluation_idRor.py corpus_idror-detect.tsv
```

## Résultats et sortie
Le web service possède une **précision de 95.42%**, un **rappel de 89.80%** et une **f-mesure de 92.53%**.
(Voir fiche concernant la f-mesure)

Le script affiche d'abord les effectifs de chaque catégorie, puis les trois métriques, puis le tableau complet des résultats :

```
True Positive=XXX  False Positive=XXX  False Negative=XXX
Précision : XXX
Rappel    : XXX
F-mesure  : XXX
```

### Catégories

Pour chaque affiliation, le web service est interrogé et son résultat est comparé au ROR de référence (colonne `label`). Chaque affiliation reçoit alors l'une des évaluations suivantes :

| Évaluation | Compté comme | Signification |
|---|---|---|
| `True` | Vrai positif (TP) | Le web service renvoie le bon ROR |
| `False` | Faux positif (FP) | Le web service renvoie un ROR, mais ce n'est pas le bon |
| `non trouvé` | Faux négatif (FN) | Le web service ne renvoie aucun ROR |

### Fichier

Le script affiche et renvoie un DataFrame pandas qui reprend les colonnes du corpus (`affiliation`, `label`, `openalex_id`) auxquelles s'ajoutent :

- `ws_result` : le résultat renvoyé par le web service ;
- `evaluation` : la catégorie de l'affiliation (`True`, `False` ou `non trouvé`).

Ce tableau permet d'examiner les erreurs au cas par cas. La ligne commentée `df.to_csv(...)` (ligne 68) peut être décommentée pour l'enregistrer dans un fichier `corpus_idror-detect_results.tsv`.