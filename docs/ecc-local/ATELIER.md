# Atelier ECC

Dans le tableau de bord local, ouvrir [Atelier ECC](http://127.0.0.1:7891/control#ecc) après démarrage de cette branche. Utiliser un modèle Ollama local GGUF avec capacité de génération et métadonnées disponibles via /api/show. Choisir le modèle de chaque spécialité dans le panneau des modèles, puis actualiser les profils.

| Bouton | Spécialité |
|---|---|
| Planifier, Concevoir | Raisonnement |
| Relire le code | Vérification |
| Vérifier Python, Préparer les tests, Diagnostiquer une erreur | Programmation |
| Documenter | Rédaction |

Les sept consignes françaises sont adaptées des profils ECC. Une consultation individuelle utilise un seul modèle, sans lecture des fichiers de référence ni accès automatique au dépôt. Seule la demande en cours accompagne les consignes. Effacer vide la zone de travail à l’écran. Ne jamais coller de secret.

## Parcours en trois étapes

| Bouton | Ordre de consultation |
|---|---|
| Concevoir un projet | Planifier → Concevoir → Préparer les tests |
| Contrôler du Python | Vérifier Python → Relire le code → Préparer les tests |
| Résoudre une panne | Diagnostiquer une erreur → Préparer les tests → Documenter |

Sélectionner un parcours, rédiger la demande puis cliquer sur **Lancer les 3 étapes**. Laisser cet onglet ouvert. Chaque profil reçoit la demande initiale et jusqu’à 2 000 caractères de chacune des réponses antérieures. Le serveur marque les extraits tronqués et demande au modèle de vérifier les hypothèses reçues. Deux profils peuvent utiliser le même modèle.

**Arrêter après cette étape** laisse finir le calcul en cours. Un refus ou un changement du nom du modèle interrompt le parcours. Les réponses déjà obtenues restent affichées. **Enregistrer les réponses (.txt)** télécharge le texte affiché, y compris les résultats partiels. Le fichier peut contenir des passages de la demande. L’enregistrer avant de changer de profil ou de fermer la page. Effacer ne supprime pas les fichiers téléchargés.

## Essai sur Windows

1. Choisir Préparer les tests et demander « Quels tests prévoir pour un champ de titre limité à 80 caractères ? ».
2. Vérifier la présence de cas à 79, 80 et 81 caractères ainsi que le nom du modèle affiché.
3. Changer le modèle dans un second onglet. Vérifier le refus depuis l’ancien onglet puis actualiser les profils.
4. Arrêter Ollama hors traitement. Vérifier le message d’indisponibilité, puis relancer le service.

Le contrôle des métadonnées dépend du service Ollama installé. Il ne garantit pas l’isolation réseau du système. La réponse peut être tronquée par la limite de génération. Relire avant application.

Tests automatisés depuis la racine du dépôt avec les dépendances du projet installées

- `python -m unittest discover -s tests -p test_ecc_local.py -v`
- `node tests/ecc_ui.cjs`

Le moteur et le DOM sont simulés dans ces tests.
