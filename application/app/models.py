"""Tables de la base de données (SQLModel : une classe Python = une table)."""
from datetime import datetime


def maintenant():
    """Date et heure actuelles, avec le fuseau horaire de l'ordinateur."""
    return datetime.now().astimezone()

from typing import Optional

from sqlmodel import Field, SQLModel


class Utilisateur(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    login: str = Field(index=True, unique=True)
    nom: str = ""
    avatar: str = ""
    token: str = ""            # jeton GitHub obtenu par OAuth (reste sur l'ordinateur)


class Analyse(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    utilisateur_id: Optional[int] = Field(default=None, foreign_key="utilisateur.id")
    depot: str                 # « propriétaire/nom »
    langue: str = "français"
    statut: str = "en attente"  # en attente, extraction, analyse, terminée, erreur
    progression: int = 0       # en pourcentage
    etape: str = ""
    duree_estimee_s: int = 0   # durée restante estimée
    nb_commits: int = 0
    erreur: str = ""
    configuration: str = ""    # modèles utilisés et budget
    debut: datetime = Field(default_factory=maintenant)
    fin: Optional[datetime] = None


class Resume(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    analyse_id: int = Field(foreign_key="analyse.id", index=True)
    contributeur: str
    indicateurs: str = "{}"    # JSON
    branche: str = ""          # appel unique, lots puis synthèse, synthèse hiérarchique
    score_confiance: float = 0
    taux_verification: float = 0
    taux_lecture: float = 0
    statut_validation: str = "à valider"   # à valider, validé, corrigé, rejeté


class Affirmation(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    resume_id: int = Field(foreign_key="resume.id", index=True)
    dimension: str             # nature, qualite, complexite
    texte: str
    commits: str = "[]"        # JSON : identifiants courts des commits qui la prouvent
    confirmee: bool = False
    raison: str = ""


class Correction(SQLModel, table=True):
    """Registre d'erreurs (F9) : chaque décision de validation humaine."""
    id: Optional[int] = Field(default=None, primary_key=True)
    resume_id: int = Field(foreign_key="resume.id")
    analyse_id: int = Field(foreign_key="analyse.id")
    depot: str
    contributeur: str
    decision: str              # validé, corrigé, rejeté
    type_erreur: str = ""
    resume_origine: str = ""
    resume_corrige: str = ""
    commentaire: str = ""
    score_confiance: float = 0
    configuration: str = ""
    date: datetime = Field(default_factory=maintenant)
