# 04. Tout tourne sous Ubuntu, en dual-boot

**Origine** : ton choix, le 2026-12-28. Il remplace Windows 11, prévu dans le document du 23 décembre.

## Problème

La tour doit faire tourner le moteur et le workflow, et rester un PC normal pour jouer.

## Options

| Option | Pour | Contre |
|---|---|---|
| **Ubuntu en dual-boot** | Docker y est direct et léger. Déjà choisi pour `a3b-engine` (D-005). | Il faut redémarrer pour jouer. |
| Tout sous Windows | Pas de redémarrage. | Docker passe par une machine virtuelle. `a3b-engine` n'y tournera pas avant son portage. |
| WSL2 (Linux dans Windows) | Pas de redémarrage. | Écarté dans `a3b-engine` : une couche de plus et des lectures de fichiers lentes. |

## Choix

Le moteur, l'orchestrateur et les agents tournent sous Ubuntu. On choisit Ubuntu ou Windows dans un menu au démarrage, sans ligne de commande. Une icône « Redémarrer sous Windows » pourra s'ajouter.

Le portable garde Windows. L'orchestrateur y fonctionne déjà avec le faux agent, ce qui suffit pour le développer.

## À ne pas oublier

- **Laisser Secure Boot actif** : l'anti-triche de League of Legends le demande. Le guide d'`a3b-engine` propose de le désactiver, il ne faut pas suivre cette option. Tester le jeu juste après l'installation.
- **Taille d'Ubuntu** : 120 Go sont prévus, dont environ 90 pour `a3b-engine`. Avec Docker, un autre moteur et un modèle testeur, prévoir plutôt 160 Go. C'est une estimation, à refaire avant l'installation car agrandir ensuite est pénible.
- **Une seule carte graphique** : le workflow doit être en pause pendant les mesures d'`a3b-engine`.

## Mini-cours

En dual-boot, chaque système a sa partie du disque et **un seul tourne à la fois**, avec toute la machine pour lui. Une machine virtuelle fait l'inverse : deux systèmes en même temps, qui se partagent la RAM.

Source : [exigences de Vanguard pour League of Legends](https://gamerstogether.cz/en/lol-vanguard-anticheat/) (site non officiel)
