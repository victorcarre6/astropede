# Astropède

Astropède vise un cycle de culture autonome et traçable d’*Arabidopsis thaliana*. Le développement, les tests et les opérations ESP32 se font sur **Helios**, le Mac mini M2, dès la phase 1. Utiliser le montage et l’outillage réellement relevés sur Helios pour définir les commandes.

## Début de tâche

1. Lire [QUICK_CATCH.md](lab/docs/QUICK_CATCH.md), [AGENT-TODO.md](lab/docs/AGENT-TODO.md) et [HUMAN-TODO.md](lab/docs/HUMAN-TODO.md). Identifier la phase active, la révision de référence disponible et le dernier résultat vérifié. Suivre le [runbook](lab/docs/RUNBOOK.md) pour démarrer ou reprendre une session sur Helios.
2. Consulter le [wiki local](lab/docs/wiki/index.md) et les pages pertinentes du wiki NAS si le montage est disponible. Appliquer les instructions imbriquées et les exclusions de `.agentignore` lorsqu’elles existent.
3. Examiner l’existant avant édition. Énoncer les hypothèses qui changent la solution. Pour une tâche en plusieurs étapes, associer chaque étape à un contrôle et définir le résultat observable avant d’écrire.

## Règles de travail

- Préserver les travaux en cours et limiter le changement au périmètre demandé. Retirer uniquement les éléments que le changement rend orphelins. Signaler le code mort hors périmètre.
- Respecter le style et la version d’exécution cibles. Favoriser une intention par ligne, des variables intermédiaires parlantes et des structures à plusieurs clés disposées verticalement. Extraire un helper pour un tronc commun à au moins deux appelants. Préférer deux fonctions claires à un paramètre booléen qui change le comportement.
- En Python, laisser une ligne vide après la docstring et avant le `return` final d’une fonction non triviale. Introduire les blocs logiques par un commentaire court en minuscules et construire les messages avant l’appel de log. Laisser les corps triviaux sans commentaire. Décrire le contrat dans la docstring et ajouter des type hints quand ils servent le lecteur ou l’appelant.
- Faire trancher le résultat par des tests, la mesure du banc ou l’observation documentée. Nommer la cible avant tout flash et sérialiser l’accès à une même carte. Le LLM de culture produit une proposition structurée, le validateur déterministe autorise l’action et le firmware applique ses limites et son mode sûr.
- En phase 1, travailler avec l’humain pour les branchements et les observations physiques. En phase 2, utiliser simulation et banc sans plante, avec vision, RAG et LLM sur des données de test. En phase 3, déployer automatiquement dans les limites du protocole approuvé. En phase 4, rattacher les mesures à la version effectivement testée.

## Fin de tâche

- Enregistrer la révision ou l’état de départ, les commandes réellement exécutées, leur résultat, les preuves et le point de reprise. Mettre à jour [QUICK_CATCH.md](lab/docs/QUICK_CATCH.md), les deux TODO et le suivi concerné. Dater les entrées jour:mois. Inscrire tout blocage qui requiert l’humain dans HUMAN-TODO.md.
- Utiliser **project-wiki** pour une connaissance durable et sourcée. Utiliser **wiki-master** pour consulter le NAS et y capitaliser les apports autorisés sous verrou. Si le NAS est indisponible, poursuivre localement et consigner le motif. Garder les secrets hors des documents et signaler les skills manquants.
- Rapporter en français les contrôles effectués, les limites et l’état réel des wikis. Les preuves issues du code et des essais établissent ce qui fonctionne. Le périmètre change dans [PROJECT.md](lab/docs/PROJECT.md) quand l’objectif ou les contraintes évoluent.

## Pilotage

| Document | Rôle |
|---|---|
| [PROJECT.md](lab/docs/PROJECT.md) | Objectif, périmètre et critères de succès. |
| [ROADMAP.md](lab/docs/ROADMAP.md) | Phases et état des jalons. |
| [QUICK_CATCH.md](lab/docs/QUICK_CATCH.md) | Point d’entrée de la prochaine session. |
| [RUNBOOK.md](lab/docs/RUNBOOK.md) | Première session sur Helios et contrat des itérations autonomes. |
| [EXPLANATIONS.md](lab/docs/EXPLANATIONS.md) | Choix de conception et références. |
| [ELN.md](lab/docs/ELN.md) | Historique des décisions et des vérifications. |
| [Fiche PlantAI](PROJECT.md) | Conception historique et contrats détaillés. |
