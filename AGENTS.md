# Instructions de travail — Frekansla-dec2026

Lire le README et les règles du dépôt avant intervention.

## CVLN — Souveraineté fonctionnelle et preuve des doctrines (25 décembre 2026)

Référence transverse : [Foundation, Technology Gap Register — PR #16](https://github.com/kimoune2025-a11y/Foundation-Cvln/pull/16), mission CVLN-GOV-RECON-001. Respecter les décisions et instructions existantes du dépôt ; ne pas introduire de second registre ou moteur. Avant tout recours à un tiers, réconcilier les capacités déjà détenues et comparer réemploi, code interne, composants standards/libres et adaptateurs interchangeables, avec coûts complets, licences, droits, sécurité, fiabilité et plan de sortie. Distinguer fonction métier propriétaire et accès extérieur indispensable (calcul, transport, réseau ou service réglementé) ; une référence produit n'impose pas son fournisseur. Pas de substitution automatique ni de dépense.

Pour chaque exigence historique ou nouvelle, relier source/décision → code exact → tests positifs et refus attendus → activation/version → preuve opérationnelle datée. Les ambitions et décisions humaines demandent un arbitrage ou une mesure, pas une fausse implémentation. Documentation seule, statut de PR, test simulé ou reçu de passage ne constituent jamais une preuve opérationnelle. Inventorier les écarts et dépendances avant correction; inconnus explicites, aucun contournement de la CI ni nouvelle architecture. Préserver NO LOSS, permissions, consentements et retour arrière.

**Application à ce dépôt :** Préserver l'architecture DSP et les contrats de traitement et de formats audio existants. Distinguer calcul, intégrité des exports et capacités réellement implémentées des ressources de rendu ou bibliothèques. Évaluer les dépendances et licences avec des tests déterministes et mesures sur SHA exact ; ne pas annoncer un moteur certifié ni changer d'architecture ou de licence.

Ce commit transmet le référentiel ; il ne certifie pas l'implémentation, n'autorise aucune mise en production ni correction fournisseur et ne change aucun code métier.
