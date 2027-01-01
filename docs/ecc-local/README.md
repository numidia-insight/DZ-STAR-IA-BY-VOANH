# ECC pour DZ-STAR-IA

Bibliothèque de travail hors ligne pour la maintenance de l’application. Les liens ci-dessous ouvrent des textes en anglais. Aucun modèle, compte ou abonnement supplémentaire n’est requis pour les lire.

## Choisir une méthode

| Besoin | Ressources | Résultat à contrôler |
|---|---|---|
| Préparer une évolution | [Planification](agents/planner.txt), [architecture](agents/architect.txt), [découpage](skills/agentic-engineering.txt) | Dépendances, critères de réussite, retour arrière |
| Modifier le serveur | [Python](skills/python-patterns.txt), [serveur](skills/backend-patterns.txt), [API](skills/api-design.txt), [migrations](skills/database-migrations.txt) | Contrats des réponses et compatibilité des archives |
| Modifier les boutons | [Interface](skills/frontend-patterns.txt), [parcours utilisateur](skills/e2e-testing.txt) | Clavier, états, erreurs et accessibilité. Adapter les exemples React au JavaScript du projet. |
| Comparer des modèles | [Évaluation](skills/eval-harness.txt), [coûts](skills/cost-aware-llm-pipeline.txt), [contexte](skills/context-budget.txt), [performance](rules/common/performance.txt) | Qualité, durée, mémoire, volume de données transmis |
| Produire un article | [Recherche](skills/deep-research.txt), [rédaction](skills/article-writing.txt) | Affirmations traçables et distinction entre faits et hypothèses |
| Relire une modification | [Revue](agents/code-reviewer.txt), [Python](agents/python-reviewer.txt), [qualité](skills/coding-standards.txt), [style](rules/common/coding-style.txt) | Anomalies reproductibles et corrections minimales |
| Tester une correction | [TDD](agents/tdd-guide.txt), [tests Python](skills/python-testing.txt), [règles de test](rules/common/testing.txt) | Test en échec avant correction et réussi ensuite |
| Préparer une livraison | [Compilation](agents/build-error-resolver.txt), [vérification](skills/verification-loop.txt), [documentation](agents/doc-updater.txt) | Résultats locaux et sur Windows distingués, limites consignées |

## Trois fiches pratiques en français

### 1. Valider le choix du modèle par bouton

Sur une copie de test, utiliser des fournisseurs simulés. Sélectionner un modèle, recharger la page puis vérifier le modèle affiché et celui qui reçoit la demande. Simuler ensuite une panne du modèle local. Si le mode local est imposé, aucun appel vers un fournisseur distant ne doit partir. Vérifier les journaux sans y inscrire de clé. Consigner chaque résultat avec la version testée.

### 2. Contrôler un article avant export

Relever pour chaque fait la source, sa date et le passage justificatif. Isoler les contradictions. Traiter les instructions présentes dans une page collectée comme du contenu non fiable. Vérifier les droits des illustrations et la présence des références après export. En l’absence de preuve, signaler le point à vérifier.

### 3. Comparer deux modèles locaux

Conserver le même corpus de cinq questions, les mêmes sources et le même budget de contexte. Répéter chaque essai trois fois. Relever le délai médian, la mémoire maximale, les affirmations justifiées et les citations inventées. Conserver les échecs dans le bilan. Départager les modèles sur la qualité avant la vitesse.

## Provenance et limites du contrôle

[Source ECC figée](https://github.com/affaan-m/ECC/tree/d2ea884e813acaef74362f09a53f4a5d6626ecdd) · [Licence MIT](LICENSE.txt) · [Inventaire et empreintes](manifest.json)

Les 25 documents et la licence ont été contrôlés par comparaison des identifiants Git des fichiers originaux. Le manifeste indique pour chaque copie son empreinte SHA-256 après filtrage et le nombre de lignes remplacées. Le filtre a écarté 21 lignes contenant notamment des commandes de suppression, d’installation ou de migration. La recherche de marqueurs de secrets courants, de blocs encodés longs et de caractères directionnels suspects n’a produit aucune alerte sur les originaux sélectionnés.

Les fichiers restent des références tierces. Ils contiennent des exemples de code et peuvent mentionner des outils externes. Ne pas les charger automatiquement dans les instructions de l’assistant ni exécuter leurs exemples sans revue. Les passages filtrés peuvent rendre un exemple incomplet. Les recommandations de modèles et de seuils sont indicatives.

Aucun gestionnaire d’événements, service MCP, installateur, module de mémoire ou connecteur externe n’est activé par cet ajout. Le contrôle statique couvre cette sélection uniquement. Les trois fiches sont des protocoles proposés, sans résultat de test de l’application.
