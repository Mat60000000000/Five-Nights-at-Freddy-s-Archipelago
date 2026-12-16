# Historique des versions

## 0.10.2

- Le client reconnaît aussi les versions modifiées ou renommées des jeux (par exemple avec des sous-titres) :
  d'abord par le nom du .exe (« FiveNightsatFreddys_SousTitresFR.exe »), sinon par le titre de la fenêtre.
- FNAF 1 : le Honk fonctionne aussi avec ces versions modifiées.
- Clients : FNAF 1 0.4.7, FNAF 2 0.4.5, FNAF 3 0.2.3, FNAF 4 0.1.20. Pas besoin de régénérer une partie en cours.

## 0.10.1 – première version publique

- 4 APWorlds : FNAF 1, FNAF 2, FNAF 3 et FNAF 4 (un par jeu).
- Clients : FNAF 1 0.4.5, FNAF 2 0.4.4, FNAF 3 0.2.2, FNAF 4 0.1.19 (inclus dans chaque APWorld, bouton « FNAF N Client » dans le Launcher).
- FNAF 4 : verrous sur les deux portes, le placard, Fermer (Shift) et la lampe (Ctrl) ; 8 checks de jumpscares, le nez de Freddy,
  Fun with Plushtrap ; option `progressive_tools` (en nuit 1, les outils arrivent heure par heure) ; menu des triches bloqué.
- Préréglages de logique `strict` / `normal` / `reckless`. FNAF 4 en reckless : le placard n'est exigé qu'à partir de la nuit 5 (Fredbear).
- Logique personnalisée (une option par capacité) et poids des pièges (un curseur par piège), réglables dans l'Options Creator.
- Nouvelles options : `trap_duration` (short / normal / long) et `battery_pack_percentage`.
- Les clics sur un deuxième écran ou hors du jeu ne sont jamais bloqués (FNAF 2, 3 et 4).

Limites connues : Windows et versions Steam uniquement. Sister Location n'est pas pris en charge. La détection des victoires
des nuits 6 et 7 de FNAF 4 et le DeathLink ont encore peu été testés en vraie partie.
