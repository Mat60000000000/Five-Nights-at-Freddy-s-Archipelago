# Five Nights at Freddy's – Archipelago

*[English version](README_EN.md)*

Des mondes et des clients [Archipelago](https://archipelago.gg) pour **Five Nights at Freddy's 1, 2, 3 et 4** (versions Steam).

Tes capacités (portes, lumières, caméras, masque…) sont mélangées dans le multiworld. Tant que tu ne les as pas reçues,
le client **les bloque dans le jeu**. Il n'y a aucun mod et aucun fichier du jeu n'est modifié : le client lit la mémoire du jeu et filtre
la souris et le clavier. Les checks (nuits, heures, jumpscares, bonus) partent tout seuls.

## Jeux

| Jeu | APWorld | Capacités (objets) | Checks en plus (options) | `last_night` |
|---|---|---|---|---|
| FNAF 1 | `fnaf1.apworld` | porte gauche, porte droite, lumière gauche, lumière droite, caméras | jumpscares (Bonnie, Chica, Foxy, Freddy, Freddy après une panne), Golden Freddy (Custom Night 1/9/8/7), le nez de Freddy sur l'affiche du bureau | 2 à 6 (6 = Night 6) |
| FNAF 2 | `fnaf2.apworld` | masque, caméras, lampe, lumière conduit gauche, lumière conduit droit, boîte à musique | les 10 jumpscares (4 withered, 3 toys, Mangle, Golden Freddy, la Marionnette), le nez, et le défi hardcore des 666 honks | 2 à 6 (6 = Night 6) |
| FNAF 3 | `fnaf3.apworld` | caméras, leurre audio, fermeture des conduits, redémarrage audio / caméras / ventilation | jumpscares (Springtrap et les 4 fantômes), le nez, le ballon et les 5 gâteaux des mini-jeux | 2 à 6 (6 = the Nightmare night) |
| FNAF 4 | `fnaf4.apworld` | porte gauche, porte droite, placard, fermer (Shift), lampe (Ctrl) | jumpscares (Nightmare Freddy, Bonnie, Chica, Foxy, Cupcake, Fredbear, Nightmare, Plushtrap), le nez de Freddy, gagner Fun with Plushtrap | 2 à 7 (6 = Night 6, 7 = Nightmare) |

- **FNAF 1** : La Custom Night ne compte jamais comme une nuit de l'histoire.
- **FNAF 2** : Pièges en plus : Music Box Jam, Dead Flashlight, Mask Malfunction. La triche C + D + "+" est bloquée.
- **FNAF 4** : Option progressive_tools : en nuit 1, tes outils arrivent heure par heure. Le menu des triches est bloqué.

Sister Location n'est **pas encore pris en charge**.

## Ce qu'il faut

- Windows
- Les versions **Steam** des jeux. Tu dois les posséder : ils ne sont pas fournis ici.
- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6 ou plus récent
- [Python](https://www.python.org/downloads/) (coche « Add to PATH »), puis : `py -m pip install numpy websockets`

## Installation

1. Télécharge les fichiers `.apworld` sur la page [Releases](../../releases).
2. Double-clique sur chacun, ou copie-les dans le dossier `custom_worlds` d'Archipelago.
3. Crée ton YAML : Launcher Archipelago → **Options Creator**, ou pars des fichiers du dossier [`yamls/`](yamls).
4. Génère la partie en local (obligatoire pour les mondes non officiels). Tu peux ensuite l'héberger sur archipelago.gg.

## Jouer

1. Launcher Archipelago → **FNAF N Client** → connecte-toi à la salle.
2. Windows demande de lancer le moteur **en administrateur**. Accepte : c'est nécessaire pour lire le jeu et bloquer les actions.
3. Lance le jeu et joue. La fenêtre du client a un onglet **Tracker**.
4. Si le moteur ne s'est pas lancé, tape `/moteur` dans le client.

## Options

- `last_night`, `hour_checks`, `jumpscare_checks`, `honk_check` et les bonus propres à chaque jeu.
- `logic_difficulty` : `strict` / `normal` / `reckless`. Règle combien de capacités la logique attend à chaque nuit.
- `starting_abilities` : les capacités que tu as dès le départ.
- **Custom Logic (advanced)** : une option par capacité. `preset` suit `logic_difficulty`, `night_N` veut dire qu'elle est exigée à partir de la nuit N, et `never` qu'elle n'est jamais exigée.
- Pièges : `trap_percentage`, `enabled_traps`, **Trap Weights (advanced)** et `trap_duration` (`short`/`normal`/`long`).
  - Battery Pack : annule ton prochain piège. Se règle avec `battery_packs` et `battery_pack_percentage`.
- `death_link`.

Un réglage personnalisé trop dur (peu de checks, beaucoup de capacités exigées tôt) peut faire échouer la génération.
Archipelago affiche alors une erreur.

## Bon à savoir

- **Antivirus** : le moteur lit la mémoire d'un autre programme, intercepte la souris et le clavier, et tourne en
  administrateur. Certains antivirus peuvent s'en méfier. Tout le code source est dans [`src/`](src).
- Les triches et raccourcis secrets qui permettraient de contourner un verrou sont bloqués.
- Les clics hors de la fenêtre du jeu (deuxième écran, autres applications) ne sont jamais bloqués.
- Bugs et idées : ouvre une [issue](../../issues) avec le journal (`*_ap_log.txt`, dans le dossier `fnafN_moteur` d'Archipelago).

## Crédits

Fait par Mat60, avec l'aide de Claude (Anthropic). Merci aux testeurs !
Five Nights at Freddy's © Scott Cawthon. Projet de fan, sans lien avec lui.
