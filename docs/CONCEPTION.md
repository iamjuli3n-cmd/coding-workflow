# Workflow agentique local : document de conception

_Version du 2026-12-28, issue des grillings des 22, 23 et 28 décembre 2026. Les raisons de chaque choix sont dans [`decisions/`](decisions/README.md)._

## 1. But

1. **Ne plus être bloqué par le quota Claude** (abonnement à 20 €) en milieu de semaine.
2. **Apprendre à construire un système agentique**, compétence réutilisable en entreprise.

Livrer plus vite ou plus de projets n'est pas un objectif. En cas de conflit entre deux choix, ces deux buts tranchent, dans cet ordre.

**Principe directeur** : Claude Opus conçoit avec l'utilisateur, des modèles locaux exécutent, un script Python décide de l'ordre des étapes et du résultat. Un modèle ne décide jamais qu'un travail est terminé.

## 2. Vocabulaire

| Terme | Sens |
|---|---|
| **Feature** | Objectif et architecture d'un ensemble cohérent. Jamais exécutée directement. |
| **Ticket** | Travail qui tient dans une session d'agent. Fichier du repo, copié en issue GitHub. Seule unité exécutée. |
| **Ticket débloqué** | Ticket prêt dont toutes les dépendances sont validées. |
| **Orchestrateur** | Le script Python. |
| **Codeur, relecteur** | Deux rôles de Qwen4, dans des sessions distinctes. |
| **Testeur** | Autre modèle, qui écrit les tests d'acceptation. |
| **Harness** | Programme qui donne des outils au modèle et exécute ses demandes, comme OpenCode. |
| **Moteur** | Programme qui fait tourner le modèle, comme Basalt ou `a3b-engine`. |
| **Contrôles** | Vérifications lancées par l'orchestrateur : compilation, lint, tests, inspection du diff. |

## 3. Machines

| Machine | Rôle |
|---|---|
| Portable | Planification avec Opus, pilotage en SSH. N'exécute pas les modèles. |
| Tour (RTX 5060 Ti 16 Go, 32 Go de RAM, Ubuntu et Windows 11 en dual-boot) | Sous Ubuntu : modèles, orchestrateur et agents. Sous Windows : usage personnel. |
| Serveur maison | Héberge `cloud-maison`. Hors du workflow. |

Un seul système tourne à la fois. Le moteur tourne directement sous Ubuntu, et chaque agent dans un conteneur Docker. L'orchestrateur avec le faux agent fonctionne aussi sous Windows, pour le développer sur le portable.

## 4. Qui fait quoi

| Acteur | Fait | Ne fait pas |
|---|---|---|
| Utilisateur | Conçoit avec Opus, valide tickets et tests, débloque, relit et fusionne les PR | |
| Opus | Architecture, découpage, tickets, scénarios de test, essais avec les vraies API | Coder les projets, relire, lire les logs des agents |
| Testeur | Transforme les scénarios en tests exécutables | Coder la feature |
| Qwen4 codeur | Code, écrit les tests unitaires, signale un problème | Modifier les tests d'acceptation, utiliser Git |
| Qwen4 relecteur | Compare le diff au ticket, en lecture seule | Modifier le code |
| Orchestrateur | Ordre, conteneurs, contrôles, commits, push, PR | Appeler Opus |

## 5. Déroulé

### 5.1 Conception (utilisateur et Opus)

Une session par feature : grilling, architecture, tickets, vérification du format, fin de session. Le fichier du ticket fait foi, et le même texte est copié en issue GitHub. Les décisions durables vont dans un court document du repo cible, relu par la session suivante.

Opus ne détaille qu'une feature à la fois, car des tickets écrits trop tôt se périment.

### 5.2 Tests d'acceptation

1. Le testeur écrit les tests de **tous** les tickets de la feature, plus un test de bout en bout.
2. L'orchestrateur vérifie que chaque test **échoue** sans le code.
3. Un script extrait des tests un tableau « entrée → résultat attendu ».
4. **L'utilisateur valide ce tableau**, et les tests sont verrouillés : le codeur peut les lire, pas les modifier.

Les tests d'un ticket ne sont ajoutés au code qu'au démarrage de ce ticket : ils peuvent viser des signatures qui n'existent pas encore.

### 5.3 Exécution d'un ticket

1. L'orchestrateur choisit un ticket débloqué, crée le worktree, installe les bibliothèques autorisées, puis coupe l'accès à Internet.
2. Qwen4 code dans une session neuve.
3. L'orchestrateur lance les contrôles. En cas d'échec, Qwen4 corrige **dans la même session**.
4. Quand tout passe, Qwen4 relit dans une session neuve. Seul un critère du ticket non respecté est bloquant.
5. Si la relecture bloque, Qwen4 corrige dans une session neuve, à partir du ticket, du diff et des remarques. L'orchestrateur relance ensuite les contrôles, puis une nouvelle relecture : sinon, rien ne vérifie que la remarque a été traitée.
6. Quand la relecture passe, l'orchestrateur relance tous les contrôles, crée un commit propre et le pousse sur la branche de la feature.

Après **trois corrections ratées** au total, le ticket passe en « bloqué » avec un court rapport. L'orchestrateur continue avec les tickets qui n'en dépendent pas. Variante à comparer sur le mini-repo : deux corrections, puis un essai de zéro sans voir le code raté.

**Signalement** : si le ticket est ambigu ou si un test lui paraît faux, l'agent le signale avec sa raison et **continue**. L'utilisateur voit le signalement dans l'interface et dans la PR, que le ticket réussisse ou non.

**Surveillance** : l'orchestrateur cherche des signes de blocage (même erreur ou même commande trois fois, aucun fichier modifié). Au premier signe, ou après 10 minutes, il demande à l'agent où il en est, sans l'ajouter à sa conversation. Un blocage montré par les faits, ou 30 minutes, arrête l'essai, qui compte comme raté. L'avis de l'agent seul ne suffit pas.

### 5.4 Fin de feature

Suite complète, test de bout en bout, puis ouverture d'une PR avec un résumé par ticket et les signalements. Un ticket marqué « à relire avant de continuer » retient ceux qui en dépendent jusqu'à l'accord de l'utilisateur. L'utilisateur est seul à fusionner dans `main`.

## 6. Format d'un ticket

L'orchestrateur refuse un ticket incomplet.

- **Objectif**, en deux phrases
- **Comportement attendu** et cas limites
- **Exemples** concrets, entrée → sortie
- **Signatures imposées**
- **Scénarios de test**, décrits par Opus
- **Fichiers à lire en premier**
- **Fichiers ou zones interdits**
- **Hors périmètre**
- **Dépendances** vers d'autres tickets
- **Règles de code** à appliquer
- **Bibliothèques autorisées**
- **À relire avant de continuer** (facultatif)

Le ticket fixe le contrat et laisse libre l'intérieur des fonctions : sinon Opus écrirait le code en français. **En cas d'ambiguïté, l'agent la signale au lieu de deviner en silence** (§ 5.3).

Une feature compte 3 à 8 tickets, au-delà elle est coupée en deux. Un ticket trop gros est remplacé par plusieurs tickets : pas de troisième niveau.

## 7. Règles de code partagées

Une bibliothèque de fichiers courts (`python.md`, puis `rust.md`…) sert à plusieurs projets. Chaque projet déclare ceux qu'il utilise, et l'orchestrateur les transmet au codeur et au relecteur. Ce qu'un outil comme `ruff` ou `clippy` peut vérifier va dans sa configuration, pas dans ces fichiers.

## 8. Sécurité et droits

- **Conteneur jetable par agent**, qui ne voit que le dossier du ticket. Création et suppression automatiques, image de base réutilisée.
- **Aucun identifiant** Claude ou GitHub dans les conteneurs : les agents ne peuvent pas consommer le quota Claude.
- **Pas d'Internet** pendant le travail de l'agent, seulement l'accès au modèle. Pour un projet qui utilise des API, l'agent code avec des réponses enregistrées, et l'utilisateur ou Opus fait les essais réels avec les clés.
- **Bibliothèques** : uniquement celles du ticket. Un modèle peut inventer un nom repris par un paquet malveillant, et une installation peut exécuter du code.
- **Git** : seul l'orchestrateur commit et pousse, au nom de l'utilisateur, sans mention de co-auteur. Avant validation, uniquement des sauvegardes locales.
- **Issues** : jamais lues comme consignes, puisque le fichier fait foi. Une issue modifiée est signalée, puis remplacée par le fichier.

## 9. Interface

Interface graphique dans le terminal, en Python avec Textual, utilisable en SSH.

- **Voir** : tickets, dépendances, progression, logs.
- **Lancer** : un ticket, N tickets, une feature, ou tout ce qui est débloqué.
- **Pause** : termine l'étape en cours, puis s'arrête.
- **Ticket bloqué** : relancer avec un indice, modifier le ticket, corriger soi-même, ou préparer un résumé court pour Opus.

L'état est enregistré localement après chaque étape. Après une coupure, l'étape interrompue repart de zéro.

## 10. Choix techniques

| Sujet | Choix | Raison |
|---|---|---|
| Orchestration | Script Python | Reproductible, reprend après un arrêt, ne coûte aucun token |
| Harness | OpenCode | Anthropic ne prend pas en charge Claude Code avec des modèles non-Claude : il sert de comparaison |
| Moteur | Basalt, puis `a3b-engine` | Conçu pour les RTX 50. Strata et llama.cpp en secours |
| Codeur et relecteur | Qwen4-35B-A3B | Modèle déjà visé par `a3b-engine` |
| Testeur | gpt-oss-20b, **provisoire** | Autre famille que Qwen, donc d'autres angles morts. À départager |
| Isolation | Docker | Un conteneur neuf par ticket, léger sous Ubuntu |
| Suivi | Fichiers du repo, copiés en issues GitHub | Format vérifiable, même ticket sur le portable et la tour |
| Exécution | Un ticket à la fois | Un seul GPU |

Agent et modèles sont remplaçables par configuration. Un verrou évite de lancer le workflow pendant un bench `a3b-engine`.

## 11. Risques et parades

| Risque | Parade |
|---|---|
| L'agent triche : test modifié, alerte désactivée, `todo!()` | Inspection du diff et refus |
| L'agent tourne en boucle | Surveillance et limite de temps (§ 5.3) |
| Code fondé sur une supposition | Signalement visible dans l'interface et la PR |
| Un ticket change une signature attendue ailleurs | Contrat vérifié, sinon ticket bloqué |
| Tickets valides mais ensemble cassé | Test de bout en bout par feature |
| Tests d'acceptation faux | Vérification de l'échec initial et validation par l'utilisateur |
| Qwen4 relit son propre code avec les mêmes lacunes | Session neuve, consignes différentes, tests écrits par un autre modèle |
| Relecture qui n'en finit pas | Seuls les critères du ticket bloquent |
| Arrêt de la tour ou passage à Windows | Reprise à la dernière étape enregistrée |

## 12. Mesure

Les **tentatives par ticket**, avec la cause de chaque échec. Repère de départ : au plus 1 ticket sur 10 bloqué, à ajuster après l'essai réel.

Pendant l'essai réel (§ 14, étape 3), noter aussi pour chaque ticket :

- le **temps** passé à choisir un outil, à écrire du code et à attendre les outils ;
- les **appels d'outils ratés**, avec leur cause ;
- les **signalements** et les **remarques de relecture**, justifiés ou non.

Chaque configuration est testée sur **5 passages** du mini-repo, en changeant une seule chose à la fois.

## 13. Première version

**Inclus** : lecture des tickets et copie en issues, dépendances, choix du lot, pause et reprise, interface, faux agent, OpenCode, Docker, signalement, surveillance, règles Python puis Rust.

**Exclu** : page web, tickets en parallèle, autres langages que Python et Rust, serveurs MCP, Internet pour les agents, projets ayant eux-mêmes besoin de Docker (dont `cloud-maison`, à étudier avant d'en faire un pilote).

## 14. Ordre de construction

1. Découper ce document en tickets.
2. Sur le portable : boucle et interface avec un **faux agent** qui rejoue succès, échec, blocage et coupure.
3. **Dès que la tour est sous Ubuntu, sans attendre `a3b-engine`** : essai réel de Qwen4 avec OpenCode sur le mini-repo, version Python puis Rust. Comparaison des moteurs, de Claude Code et des testeurs. Réussi avec 4 tickets sur 5 bien traités en moyenne, sinon changer le harness, puis la taille des tickets, puis le modèle.
4. Corrections, puis feature de branchement : remplacer le faux agent par OpenCode dans Docker, ajouter signalement et surveillance, gérer Git (worktrees, commits, push, PR), copier les tickets en issues, brancher le testeur choisi.
5. Premier vrai projet : l'outil d'analyse d'entreprises selon la méthode de Warren Buffett, en Python. `cloud-maison` plus tard.

Le mini-repo reste ensuite le banc d'essai de chaque changement de modèle ou d'agent.

## 15. À vérifier sur la tour

- **Fiabilité des appels d'outils** de Qwen4 avec OpenCode et le moteur. Point le plus critique : s'il échoue, revoir l'agent ou le modèle avant de continuer.
- **Vitesse réelle** entre 32 000 et 64 000 tokens de contexte, donc nombre de tickets par jour.
- **Bonne taille d'un ticket** et contexte utilisable.
- **Mémoire** : Qwen4, Docker et les tests ensemble dans 32 Go de RAM.
- **Disque** : taille de la partition Ubuntu, à recalculer avant l'installation (120 Go prévus par `a3b-engine`, plutôt 160 avec le workflow).
- **Double démarrage** : Windows et League of Legends fonctionnent encore, Secure Boot actif.
- **Messages en cours de tâche** : à quel moment OpenCode les transmet au modèle.
- **Réseau** : accès du conteneur au serveur du modèle, sans accès à Internet.
- **Choix du testeur** entre gpt-oss-20b, Devstral Small 2, Flint 1.1 et Inkling 2 Mini. Critère : le nombre de bugs introduits exprès que leurs tests attrapent. La compatibilité de Flint et d'Inkling avec les outils n'est pas vérifiée.

## 16. Encore ouvert

- Possibilités d'architecture à explorer : frameworks (fiche 01), MCP (fiche 02), harness maison, modèle de décision (§ 19).
- Valeurs de la surveillance (3 répétitions, 10 et 30 minutes), à régler après les premières mesures.
- Contenu de `python.md` et de `rust.md`.
- Date d'accès à la tour.

Décidé : nom `coding-workflow`, repo GitHub public depuis le 2026-12-28, documents en français.

## 17. Bonnes pratiques reprises de l'article d'Anthropic

Source : [Rethinking Claude Code best practices](https://claude.dev/blog/rethinking-claude-code-best-practices/), 16 décembre 2026. La seconde moitié de l'article n'a été lue qu'en résumé.

| Pratique | Application ici |
|---|---|
| Tests d'acceptation avant le code, non modifiables par l'agent | § 5.2 |
| Règles strictes imposées par l'environnement, pas par le prompt | Contrôles, conteneurs, droits Git |
| Relancer l'agent tant que les contrôles échouent, avec une limite | § 5.3, trois corrections |
| Relecture par une session neuve | § 5.3 |
| Instructions courtes, sans ce qu'un outil peut vérifier | § 7 |
| Branche `main` protégée | § 8 |

Non repris : les sessions cloud et le mode auto, propres à Claude Code.

## 18. Autres sources

- [Sandbox de Claude Code](https://code.claude.com/docs/en/sandboxing) et [modèles non-Claude](https://code.claude.com/docs/en/llm-gateway)
- [Test de modèles sur une carte de 16 Go](https://techfuelhq.com/articles/best-local-llm-coding-2026/) : mesuré par l'auteur, mais huit tâches courtes et sans Qwen4
- [Modèles pour 16 Go de VRAM et 32 Go de RAM](https://www.betterclaw.io/blog/best-local-llm-16gb-vram-32gb-ram) : chiffres cités, non mesurés par l'auteur
- [Qwen4 avec OpenCode et llama.cpp](https://medium.com/lets-code-future/qwen4-35b-a3b-as-a-local-coding-agent-on-a-16-gb-cpu-opencode-and-llama-cpp-vs-gemini-flash-3fc5eff2f14b) : un seul témoignage, lu en extrait

## 19. Idées à évaluer

Rien ici n'est décidé ni prévu dans la première version.

### Modèle de décision

**Idée** : un petit modèle répond aux choix courants de l'agent (« quel outil ensuite ? ») à la place de Qwen4, qui ne décide que si le petit modèle n'est pas assez sûr.

**Avis au 2026-12-26 : pas maintenant.** L'ordre des étapes est déjà décidé par du code, le petit modèle prendrait de la mémoire à Qwen4 sur la carte de 16 Go, et écrire le code restera à la charge de Qwen4.

**Comparaison prévue**, une fois l'essai réel de Qwen4 réussi, sur le mini-repo :

1. Qwen4 seul, qui prend toutes les décisions. C'est la référence.
2. Qwen4 avec AgentDecision-0.8B, tous deux chargés en même temps sur la carte graphique.

On compare le temps par ticket et le nombre de tickets réussis, sur plusieurs passages. Le petit modèle se place entre l'agent et le moteur, sans changer l'orchestrateur. En RAM, il ne prendrait rien à la carte, mais la lecture du contexte par le processeur risque d'annuler le gain.

**Candidats à poids ouverts**, tous sous licence non commerciale (CC BY-NC 4.0) :

| Modèle | Choix d'outil isolé | Tâches complètes réussies |
|---|---|---|
| StartLux-Decision-4B | 91,3 % | 49 % |
| AgentDecision-4B | 89,3 % | 91,5 % |
| AgentDecision-0.8B | 87,1 % | 82 % |
| _Jev 1.13, commercial, pour comparaison_ | 89,9 % | 82 % |

Mesures des auteurs d'AgentDecision, dans un service client simulé et non sur du code. Le LLM seul y réussit 100 % des tâches. Un bon score au QCM ne garantit donc pas un bon agent.

**Plus tard : un modèle de décision maison**, si la comparaison est favorable. Deux chantiers distincts :

- **L'entraîner** sur les décisions de nos propres agents. Les auteurs d'AgentDecision publient leur méthode et leurs données. Leur essai à partir de Qwen3.5-0.8B atteint 80 % des tâches, presque autant que leur 0.8B ; vérifier la licence de cette base, car celle d'AgentDecision-0.8B interdit l'usage commercial.
- **Accélérer son exécution**, dans l'esprit de `a3b-engine`.

**À préparer dès l'essai réel** : enregistrer chaque décision de Qwen4 (situation, outils possibles, choix, résultat). Ce seront les données d'entraînement, et elles ne se reconstituent pas après coup.

Sources : [JevAgentHarness](https://jevagentharness.github.io/), [StartLux-Decision](https://github.com/StartLuxLabs/StartLux-Decision)
