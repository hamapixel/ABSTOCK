# Plan de développement QuincaPro

P01 Fondation : Docker, monolithe Django modulaire, API versionnée, PostgreSQL, React TypeScript, design responsive clair/sombre.
P02 Authentification : connexion simple, propriétaire unique, sécurité et boutique (sans vendeur ni double authentification).
P03 Produits : catalogue paginé, recherche instantanée, unités, conditionnements, création individuelle ET multiligne, import/export Excel.
P04 Stock : approvisionnement multiligne (achats et entrées), sorties exceptionnelles, fournisseurs et inventaire. Les ventes et retours clients génèrent automatiquement leurs mouvements.
P05 POS : catalogue sans longue liste déroulante, panier, ventes, paiements et raccourcis.
P06 Documents : factures, devis, proformas, identité et impression.
P07 Recouvrement : débiteurs, encaissements, annulations, remboursements.
P08 Finances : dépenses, bénéfices, dettes fournisseurs.
P09 Pilotage : dashboard, notifications et rapports.
P10 Qualité : tests, sécurité, performances, sauvegardes/restauration.
P11 Commercialisation : PWA, documentation, déploiement.

## P03 — Création multiligne (ajout demandé)
- Ajouter, dupliquer et supprimer des lignes ; nom, référence facultative, unité, prix d'achat, prix de vente, stock initial, seuil, conditionnements facultatifs.
- Catégorie facultative ; montants FCFA saisis manuellement.
- Vérification des doublons dans la saisie et la base, erreurs par ligne et validation frontend/backend.
- Enregistrement atomique du lot : aucune création partielle si une ligne est invalide.
- Stock initial traçable par un mouvement, sans créer de stocks de conditionnement indépendants ; intégrer le service de mouvements complet en P04.
- Présentation tableau compact sur PC et cartes sans débordement sur mobile.
- Accès réservé au propriétaire authentifié, prévention des doubles soumissions et tests.

## Validation
Une branche et une PR par phase. Tests backend et frontend, contrôle ordinateur et téléphone, contrôle permissions, présentation au responsable, validation explicite avant fusion. Pas de fonctionnalité commerciale simulée en P01.

P10 : sauvegardes PostgreSQL, historique de sécurité, restauration en maintenance et chargement différé des écrans. Voir p10.md.
