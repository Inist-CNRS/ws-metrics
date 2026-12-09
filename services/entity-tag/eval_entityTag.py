#### + Mesure normalisée : Les majuscules, les tirets et les espaces sont ignorés.
#### + Gestion des réponses non JSON du service (nouvelle tentative, puis envoi phrase par phrase)

from requests_ratelimiter import LimiterSession
from datetime import date
import json
import os
import random
import re
import time
from requests.exceptions import ChunkedEncodingError, ConnectionError, Timeout, HTTPError

session = LimiterSession(per_second=5)

entities_to_keep = ["PER", "LOC", "ORG"]

# Nombre d'exemples d'erreurs affichés à l'écran (toutes les erreurs sont
# écrites dans le fichier FICHIER_ERREURS)
NB_EXEMPLES_ERREURS = 10
FICHIER_ERREURS = "entityTag-erreurs.txt"


to_keep_in_corpus = []
for elt in entities_to_keep:
    to_keep_in_corpus.append(f"B-{elt}")
    to_keep_in_corpus.append(f"I-{elt}")

def keep_entity(entity,to_keep_in_corpus=to_keep_in_corpus):
    if entity in to_keep_in_corpus:
        return True
    return False


def read_corpus(file_path):
    with open(file_path, 'r') as f:
        current_entity = []
        annotations = []
        current_label = None
        words = []
        sentences = []
        all_entities = []
        for line in f:
            line = line.strip()
            if not line:
                if current_entity:
                    annotations.append((' '.join(current_entity), current_label))
                    current_entity = []
                    current_label = None
                # MODIF : on n'ajoute une liste d'annotations que si une phrase
                # vient d'être terminée. Avant, chaque ligne vide ajoutait une
                # liste, donc deux lignes vides d'affilée décalaient toutes les
                # annotations par rapport aux phrases.
                if len(words)>0:
                    sentences.append(" ".join(words).replace(" .","."))
                    words = []
                    all_entities.append(annotations)
                    annotations = []

            else:
                #word, label = line.split() remplacé par *ligne en-dessous*
                word, label = line.split()[0], line.split()[-1]
                words.append(word)
                if label != 'O':
                    if not keep_entity(label):
                        continue
                    if not current_entity:
                        current_entity = [word]
                        current_label = label.split('-')[1]
                    else:
                        if label.split("-")[1] == current_label:
                            current_entity.append(word)
                        else:
                            annotations.append((' '.join(current_entity), current_label))
                            current_entity = [word]
                            current_label = label.split('-')[1]
                else:
                    if current_entity:
                        annotations.append((' '.join(current_entity), current_label))
                    current_entity = []
                    current_label = None
        if current_entity:
            annotations.append((' '.join(current_entity), current_label))
        if len(words)>0:
            sentences.append(" ".join(words).replace(" .","."))
            words = []
            all_entities.append(annotations)   # MODIF : seulement si une phrase est en cours
    return all_entities, sentences


def verifier_alignement(sentences, annotations):
    """AJOUT : vérifie qu'il y a autant de phrases que de listes d'annotations."""
    print(f"Phrases lues : {len(sentences)} | Listes d'annotations : {len(annotations)}")
    if len(sentences) != len(annotations):
        print("ATTENTION : le nombre de phrases et d'annotations diffère, "
              "les annotations sont décalées par rapport aux phrases.")

URL_SERVICE = "https://person-ner.services.istex.fr/v1/tagger"
TAILLE_LOT = 50   # si ça coupe encore : 20 ; si ça passe bien : 100

# Problèmes pour lesquels on réessaie : connexion coupée, erreur du serveur,
# ou réponse qui n'est pas du JSON valide (ValueError)
ERREURS_A_REESSAYER = (ChunkedEncodingError, ConnectionError, Timeout, HTTPError, ValueError)

# MODIF : identifiants des phrases que le service n'a jamais réussi à traiter
phrases_en_echec = []


def post_avec_retry(data, essais=3):
    """Envoie les données et renvoie directement le JSON décodé.
    MODIF : le décodage JSON est fait ici, pour pouvoir réessayer quand le
    service répond avec un contenu vide ou invalide."""
    for n in range(essais):
        try:
            r = session.post(URL_SERVICE, data=data, timeout=600)
            r.raise_for_status()
            try:
                return r.json()
            except ValueError:
                # On affiche ce que le service a vraiment renvoyé, pour comprendre
                print(f"Réponse non JSON (code {r.status_code}, "
                      f"type {r.headers.get('Content-Type')}) : {r.text[:200]!r}")
                raise
        except ERREURS_A_REESSAYER as e:
            if n == essais - 1:
                raise
            print(f"Problème ({type(e).__name__}), nouvelle tentative ({n + 2}/{essais})...")
            time.sleep(5 * (n + 1))


def envoyer_lot(lot):
    """AJOUT : envoie un lot. Si le lot échoue même après les nouvelles tentatives,
    on renvoie les phrases une par une pour isoler celle qui pose problème.
    Une phrase qui échoue seule reçoit un résultat vide (pour garder l'alignement)
    et son identifiant est noté dans phrases_en_echec."""
    try:
        return post_avec_retry(json.dumps(lot))
    except ERREURS_A_REESSAYER as e:
        print(f"Lot {lot[0]['id']}-{lot[-1]['id']} en échec ({type(e).__name__}), "
              "envoi phrase par phrase...")
        resultats = []
        for item in lot:
            try:
                resultats.extend(post_avec_retry(json.dumps([item]), essais=2))
            except ERREURS_A_REESSAYER:
                print(f"  Phrase {item['id']} ignorée (réponse invalide du service) : "
                      f"{item['value'][:150]!r}")
                phrases_en_echec.append(item["id"])
                resultats.append({"id": item["id"], "value": None})
        return resultats


### Comment changer brique là pour utiliser mon modèle au lieu de WS
def extract_model_entities(sentences, number_test, test = False):
    id=0
    to_send = []
    for sentence in sentences:
        to_send.append({"id":id,"value":sentence})
        id+=1
        if test and id == number_test:
            break
    with open("entityTag-entry.json", "w") as f_out:
        f_out.write(json.dumps(to_send))
        
        
# Envoi par lots, dans l'ordre, pour garder l'alignement avec les annotations
    content = []
    for debut in range(0, len(to_send), TAILLE_LOT):
        lot = to_send[debut:debut + TAILLE_LOT]
        content.extend(envoyer_lot(lot))   # MODIF : au lieu de response.json()
        print(f"{min(debut + TAILLE_LOT, len(to_send))}/{len(to_send)} phrases traitées")

    # AJOUT : le service doit renvoyer autant de résultats que de phrases envoyées
    if len(content) != len(to_send):
        print(f"ATTENTION : {len(to_send)} phrases envoyées mais {len(content)} "
              "résultats reçus, les prédictions sont décalées.")

    # AJOUT : vérifie que l'étiquette cherchée existe bien dans la réponse du service
    premier = next((c["value"] for c in content if c["value"] is not None), None)
    if premier is not None:
        print("Clés renvoyées par le service :", list(premier.keys()))
        for entity in entities_to_keep:
            if entity not in premier:
                print(f"ATTENTION : la clé '{entity}' n'existe pas dans la réponse du service.")

    # AJOUT : signale les phrases que le service n'a pas pu traiter
    if phrases_en_echec:
        print(f"\nATTENTION : {len(phrases_en_echec)} phrase(s) non traitée(s) par le service "
              "(comptées comme sans prédiction). Identifiants enregistrés dans "
              "entityTag-phrases-en-echec.json")
        with open("entityTag-phrases-en-echec.json", "w") as f_out:
            f_out.write(json.dumps(phrases_en_echec))


    to_check = entities_to_keep
    output = []
    for sentence in content:
        sentence = sentence["value"]
        entities = []
        if sentence is None:   # AJOUT : phrase non traitée par le service
            output.append(entities)
            continue
        for entity in to_check:
            if len(sentence[entity]) == 0:
                continue
            else :
                for res in sentence[entity]:
                    entities.append((res,entity))
        output.append(entities)
    with open("entityTag-output.json", "w") as f_out:
        f_out.write(json.dumps(output))

    return output

def evaluate_ner_model(annotations, predictions):
    truely_predicted = 0
    total_predicted = 0
    total_true = 0
    
    for true, pred in zip(annotations, predictions):
        true_set = set(true)
        pred_set = set(pred)
        
        total_predicted += len(pred_set)
        total_true += len(true_set)

        for entities in true_set:
        
            if entities in pred_set:
                truely_predicted += 1

    precision = truely_predicted / total_predicted if total_predicted > 0 else 1
    recall = truely_predicted / total_true if total_true > 0 else 1
    f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
    
    return precision, recall, f1_score


def _normaliser(texte):
    """Ignore majuscules, tirets et espaces : '5 - FU' et '5-fu' deviennent '5fu'."""
    return re.sub(r"[^a-z0-9]", "", str(texte).lower())

def evaluate_ner_model_normalise(annotations, predictions):
    truely_predicted = 0
    total_predicted = 0
    total_true = 0
    
    for true, pred in zip(annotations, predictions):
        true_set = set((_normaliser(t[0]), t[1]) for t in true)
        pred_set = set((_normaliser(p[0]), p[1]) for p in pred)
        
        total_predicted += len(pred_set)
        total_true += len(true_set)

        for entities in true_set:
        
            if entities in pred_set:
                truely_predicted += 1

    precision = truely_predicted / total_predicted if total_predicted > 0 else 1
    recall = truely_predicted / total_true if total_true > 0 else 1
    f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
    
    return precision, recall, f1_score


# ---------------------------------------------------------------------------
# Aide pour le rapport d'erreurs (ce n'est PAS une mesure de score)
# Deux entités sont "compatibles" si les mots de l'une sont tous contenus dans
# l'autre (majuscules, tirets et espaces ignorés). Cela sert à repérer, dans la
# liste des erreurs, les simples différences de frontière. Exemples compatibles :
#   "diarrhea"          / "acute diarrhea"
#   "infectious disease" / "vector - borne infectious disease"
#   "alpha-synuclein"   / "alpha - synuclein"
# Exemple NON compatible : "MI" / "immune - inflammatory diseases"
# ---------------------------------------------------------------------------
def _mots(texte):
    return set(re.findall(r"[a-z0-9]+", str(texte).lower()))


def entites_compatibles(a, b):
    mots_a, mots_b = _mots(a[0]), _mots(b[0])
    if not mots_a or not mots_b:
        return False
    return mots_a <= mots_b or mots_b <= mots_a


def rapport_erreurs(sentences, annotations, predictions,
                    n_exemples=NB_EXEMPLES_ERREURS, taille_bloc=1000,
                    fichier=FICHIER_ERREURS):
    """AJOUT : résultats par bloc + échantillon de faux positifs / faux négatifs."""
    n = min(len(sentences), len(annotations), len(predictions))

    # 1. Résultats par bloc : montre à partir d'où les scores chutent
    print("\n=== Résultats par bloc de phrases (strict | normalisé) ===")
    print(f"{'Phrases':>14} | {'Annotées':>8} | {'Prédites':>8} | {'Préc.':>6} | {'Rappel':>6} | {'F1':>6} | {'F1 norm.':>8}")
    for debut in range(0, n, taille_bloc):
        fin = min(debut + taille_bloc, n)
        p, r, f = evaluate_ner_model(annotations[debut:fin], predictions[debut:fin])
        _, _, f_norm = evaluate_ner_model_normalise(annotations[debut:fin], predictions[debut:fin])
        nb_gold = sum(len(set(a)) for a in annotations[debut:fin])
        nb_pred = sum(len(set(x)) for x in predictions[debut:fin])
        print(f"{debut:>6}-{fin:<7} | {nb_gold:>8} | {nb_pred:>8} | {p:>6.3f} | {r:>6.3f} | {f:>6.3f} | {f_norm:>8.3f}")

    # 2. Liste des erreurs
    faux_positifs, faux_negatifs = [], []
    for i in range(n):
        gold, pred = set(annotations[i]), set(predictions[i])
        for e in pred - gold:
            faux_positifs.append((i, e))
        for e in gold - pred:
            faux_negatifs.append((i, e))

    # 3. Test de décalage : un faux positif qui est annoté dans une phrase
    # voisine indique que les annotations sont décalées
    voisins = 0
    for i, e in faux_positifs:
        for k in (-2, -1, 1, 2):
            if 0 <= i + k < n and e in set(annotations[i + k]):
                voisins += 1
                break

    # 4. Une erreur stricte est une "frontière différente" si la même phrase
    # contient une entité compatible de l'autre côté (ex. "diarrhea" / "acute diarrhea")
    def frontiere(i, e, autre):
        return any(entites_compatibles(e, x) for x in autre[i])

    print(f"\nFaux positifs (le service trouve, le corpus n'annote pas) : {len(faux_positifs)}")
    print(f"Faux négatifs (le corpus annote, le service ne trouve pas) : {len(faux_negatifs)}")
    if faux_positifs:
        print(f"Faux positifs annotés dans une phrase voisine (±2) : {voisins} "
              f"({100 * voisins / len(faux_positifs):.1f} %) -> si ce chiffre est élevé, "
              "les annotations sont décalées par rapport aux phrases")

    def formater(i, e, autre):
        texte = sentences[i]
        if len(texte) > 300:
            texte = texte[:300] + "..."
        marque = "[frontière différente]" if frontiere(i, e, autre) else "[sans équivalent]"
        return f"phrase {i} | entité : {e[0]!r} {marque}\n    {texte}"

    random.seed(0)
    groupes = (("FAUX POSITIFS", faux_positifs, annotations),
               ("FAUX NÉGATIFS", faux_negatifs, predictions))
    for titre, liste, autre in groupes:
        nb_front = sum(1 for i, e in liste if frontiere(i, e, autre))
        print(f"\n--- {titre} : {nb_front} sur {len(liste)} sont de simples différences de frontière ---")
        print(f"    échantillon de {min(n_exemples, len(liste))} :")
        for i, e in random.sample(liste, min(n_exemples, len(liste))):
            print(formater(i, e, autre))

    with open(fichier, "w", encoding="utf-8") as f:
        for titre, liste, autre in groupes:
            f.write(f"=== {titre} ({len(liste)}) ===\n")
            for i, e in liste:
                f.write(formater(i, e, autre) + "\n")
            f.write("\n")
    print(f"\nToutes les erreurs sont dans {fichier}")


def ajouter_resultat_comparaison(corpus, nb_phrases, strict, normalise,
                                 fichier="resultats_comparaison.md"):
    """AJOUT : une ligne par évaluation avec les deux mesures (stricte et normalisée), pour comparer les corpus."""
    if not os.path.exists(fichier):
        with open(fichier, "w", encoding="utf-8") as f:
            f.write("# Comparaison des corpus : mesure stricte et normalisée\n\n")
            f.write("| Date | Script | Corpus | Phrases | P strict | R strict | F1 strict | P normalisé | R normalisé | F1 normalisé |\n")
            f.write("|------|--------|--------|--------:|---------:|---------:|----------:|-----------:|-----------:|------------:|\n")
    with open(fichier, "a", encoding="utf-8") as f:
        f.write(f"| {date.today().strftime('%d/%m/%Y')} | {os.path.basename(__file__)} | {corpus} | {nb_phrases} | "
                f"{strict[0]:.4f} | {strict[1]:.4f} | {strict[2]:.4f} | "
                f"{normalise[0]:.4f} | {normalise[1]:.4f} | {normalise[2]:.4f} |\n")


# Debut evalutation

# Pour tester un autre corpus : changer ces deux lignes (et vérifier dans
# entities_to_keep, en haut, que le nom de l'étiquette correspond à celui du corpus)
annotations_file = '/home/corpus_aij_wikiner_wp3.txt'
nom_corpus = "aij_wikiner_wp3"   # nom affiché dans resultats_comparaison.md
# Si = True, teste uniquement sur le nombre de PHRASES indiqué dans "number_test".
# Si test = False, lance le code sur tout le corpus
test = True
number_test = 10000



if test:
    annotations, sentences = read_corpus(annotations_file)
    verifier_alignement(sentences, annotations)
    predictions = extract_model_entities(sentences,number_test=number_test,test=True)
    annotations = annotations[:number_test]
    precision, recall, f1 = evaluate_ner_model(annotations, predictions)
    p_norm, r_norm, f1_norm = evaluate_ner_model_normalise(annotations, predictions)
    print(annotations[:20])
    print(predictions[:20])
    print(f"Précision: {precision:.4f}")
    print(f"Rappel: {recall:.4f}")
    print(f"F1-score: {f1:.4f}")
    print(f"Mesure normalisée -> Précision: {p_norm:.4f} | Rappel: {r_norm:.4f} | F1-score: {f1_norm:.4f}")
    print(len(sentences), len(annotations)) # affiche le nombre de phrases du corpus

    rapport_erreurs(sentences, annotations, predictions)
    ajouter_resultat_comparaison(nom_corpus, number_test,
                                 (precision, recall, f1), (p_norm, r_norm, f1_norm))
    exit()

annotations, sentences = read_corpus(annotations_file)
verifier_alignement(sentences, annotations)
predictions = extract_model_entities(sentences, number_test=0, test=True)
precision, recall, f1 = evaluate_ner_model(annotations, predictions)
p_norm, r_norm, f1_norm = evaluate_ner_model_normalise(annotations, predictions)

print(f"Précision: {precision:.4f}")
print(f"Rappel: {recall:.4f}")
print(f"F1-score: {f1:.4f}")
print(f"Mesure normalisée -> Précision: {p_norm:.4f} | Rappel: {r_norm:.4f} | F1-score: {f1_norm:.4f}")
rapport_erreurs(sentences, annotations, predictions)
ajouter_resultat_comparaison(nom_corpus, "tout le corpus",
                             (precision, recall, f1), (p_norm, r_norm, f1_norm))

