"""Méthode 1, baseline (sans LLM) : volume de lignes modifiées + mots-clés TF-IDF des messages de commit.

TF-IDF (« term frequency - inverse document frequency ») donne un poids élevé aux mots fréquents
chez un contributeur mais rares chez les autres : ce sont ses mots les plus caractéristiques.
La baseline ne sait rien dire de la qualité ni de la complexité.
"""
from sklearn.feature_extraction.text import TfidfVectorizer


def resumer(groupes):
    auteurs = list(groupes)
    documents = [" ".join(c["message"] for c in groupes[a]) for a in auteurs]
    tfidf = TfidfVectorizer(stop_words="english", token_pattern=r"(?u)\b[a-zA-Z]{3,}\b")
    matrice = tfidf.fit_transform(documents)
    mots = tfidf.get_feature_names_out()

    resumes = {}
    for i, a in enumerate(auteurs):
        cs = groupes[a]
        ajouts = sum(sum(1 for l in f["lignes_utiles"] if l.startswith("+")) for c in cs for f in c["fichiers"])
        suppr = sum(sum(1 for l in f["lignes_utiles"] if l.startswith("-")) for c in cs for f in c["fichiers"])
        nb_fichiers = len({f["chemin"] for c in cs for f in c["fichiers"]})
        poids = matrice[i].toarray()[0]
        top = [mots[j] for j in poids.argsort()[::-1][:6] if poids[j] > 0]
        resumes[a] = (
            f"Nature : {len(cs)} commits, {ajouts} lignes ajoutées et {suppr} lignes supprimées "
            f"dans {nb_fichiers} fichiers. Mots-clés caractéristiques des messages de commit : {', '.join(top)}.\n"
            f"Qualité : non évaluée.\n"
            f"Complexité : non évaluée."
        )
    return resumes
