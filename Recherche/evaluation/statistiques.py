"""Comparaison des méthodes : notes moyennes, graphique, test de Wilcoxon (cité comme limite)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import wilcoxon

from .examinateur import CRITERES

NOMS = {"baseline": "Baseline", "classique": "Méthode classique", "llm": "LLM"}
COULEURS = {"baseline": "#257de0", "classique": "#f47230", "llm": "#00b894"}
ETIQUETTES = {"exactitude": "Exactitude", "completude": "Complétude", "nature": "Nature",
              "qualite": "Qualité", "complexite": "Complexité"}


def tableau(notes):
    lignes = [{"contributeur": n["contributeur"], "methode": n["methode"], **{k: n[k] for k in CRITERES}}
              for n in notes]
    return pd.DataFrame(lignes)


def moyennes(df):
    m = df.groupby("methode")[CRITERES].mean().round(2)
    m["moyenne"] = m[CRITERES].mean(axis=1).round(2)
    return m.reindex([k for k in NOMS if k in m.index])


def graphique(m, fichier):
    fig, ax = plt.subplots(figsize=(9, 4.5), dpi=150)
    largeur = 0.26
    for i, methode in enumerate(m.index):
        xs = [j + (i - 1) * largeur for j in range(len(CRITERES))]
        barres = ax.bar(xs, m.loc[methode, CRITERES], width=largeur - 0.03,
                        color=COULEURS[methode], label=NOMS[methode])
        ax.bar_label(barres, fmt="%.1f", fontsize=8, color="#333333", padding=2)
    ax.set_xticks(range(len(CRITERES)))
    ax.set_xticklabels([ETIQUETTES[c] for c in CRITERES])
    ax.set_ylim(0, 5.4)
    ax.set_ylabel("Note moyenne de l'examinateur (1 à 5)")
    ax.yaxis.grid(True, color="#e5e5e5")
    ax.set_axisbelow(True)
    for cote in ("top", "right"):
        ax.spines[cote].set_visible(False)
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.12))
    fig.tight_layout()
    fig.savefig(fichier)
    plt.close(fig)


def wilcoxon_llm_contre(df, autre):
    """Test de Wilcoxon apparié sur la note moyenne par contributeur (LLM contre une autre méthode).

    Avec 5 contributeurs, la plus petite valeur p possible est 0,0625 (test bilatéral) :
    le test ne peut jamais être significatif au seuil de 5 %. C'est une limite à signaler.
    """
    p = df.assign(moy=df[CRITERES].mean(axis=1)).pivot(index="contributeur", columns="methode", values="moy")
    if "llm" not in p or autre not in p:
        return None
    p = p[["llm", autre]].dropna()
    diff = p["llm"] - p[autre]
    if (diff == 0).all():
        return {"n": len(diff), "p": 1.0}
    res = wilcoxon(p["llm"], p[autre])
    return {"n": len(diff), "statistique": float(res.statistic), "p": float(res.pvalue)}
