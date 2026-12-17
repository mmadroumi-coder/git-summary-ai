# Limites et perspectives

## Limites

| Limite | Conséquence |
|---|---|
| Un seul dépôt, cinq contributeurs | Tendance nette mais non prouvée statistiquement ; pas de généralisation à d'autres équipes ou langages |
| Un seul examinateur LLM | Ses préférences possibles ne sont pas compensées par un second juge |
| Pas de vérification humaine des notes | L'accord entre l'examinateur et un enseignant n'est pas mesuré |
| Offres gratuites | Débit limité ; analyses lentes ; modèles parfois saturés |
| Confidentialité | Le code envoyé à un modèle gratuit peut être conservé par le fournisseur |
| Score de confiance | Repère les affirmations douteuses, mais classe mal les résumés entre eux |
| Identités | Un étudiant qui change à la fois de nom et d'e-mail, sans compte GitHub lié, n'est pas regroupé |
| Application | Complexité lizard non calculée (API GitHub) ; SQLite convient à un seul poste |

## Perspectives

| Élément | Intérêt |
|---|---|
| Étendre l'étude à trois dépôts (15 à 20 contributeurs, langages variés) | Rendre le test de Wilcoxon concluant ; vérifier la généralisation |
| Expériences d'ablation (sans vérificateur, sans découpage, autre budget) | Mesurer l'apport de chaque brique |
| Vérification humaine d'un échantillon de notes | Valider l'examinateur LLM |
| Boucle de rétroaction (F10) | Réutiliser les corrections du registre comme exemples pour les analyses suivantes |
| Historique, comparaison de méthodes, export PDF (F11 à F16) | Suivre un dépôt dans le temps ; remettre le rapport aux étudiants |
| PostgreSQL | Plusieurs utilisateurs en même temps, déploiement sur un serveur |
