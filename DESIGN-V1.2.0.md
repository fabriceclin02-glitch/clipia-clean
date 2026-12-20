# Clipia Clean — Design v1.2.0 (2026-12-20)

## Décision de Fab

Après comparaison réelle de Net Fab et de Scan Clipia Wars (« Clipia
Wash »), le nettoyage est bon et les deux fonctionnent de la même
manière. Consigne : **améliorer le design uniquement, sans changer le
moteur de nettoyage**.

## Ce qui a changé

- **Nouveau logo Clipia Clean** : sphère dégradée violet → rose → cyan,
  anneau orbital orange, grand « C » blanc, étincelles de propreté.
  Générateur reproductible : `app/creer-logo.py`.
- **Logo central dans l'application** : il occupe le centre du bandeau
  d'accueil, avec le nom CLIPIA CLEAN juste en dessous. Les informations
  utiles sont sur les côtés (atouts à gauche, état et progression à
  droite), pour que le logo reste la pièce maîtresse sans écraser les
  fonctions.
- **Sphère de scan RGB conservée et intégrée au logo** : au repos, un fin
  anneau Clipia ; pendant l'analyse et le nettoyage, les anneaux tournent
  autour du logo et changent de couleur façon RGB, avec la mention
  « SCAN EN COURS… ». Le logo lui-même reste fixe et lisible.
- **Finition professionnelle** : panneaux sombres bordés, onglets
  violets, boutons plus nets, listes et journal harmonisés, pied de page
  Clipia Studio.
- **Nettoyage rapide en deux colonnes** : les 8 catégories, les boutons
  Analyser / Nettoyer et la note de prudence tiennent sur l'écran
  d'accueil de la fenêtre par défaut.
- **Installateur habillé** : nouvelle icône multi-tailles, page
  d'accueil NSIS avec le logo en grand et bandeau supérieur Clipia
  Clean. Les options à cocher existantes sont inchangées (raccourci
  Bureau, raccourci menu Démarrer, lancement à la fin).
- **Léger** : l'application reste en Python/Tkinter bibliothèque
  standard ; le visuel d'interface pèse 41 Ko. Aucune dépendance ajoutée.

## Ajout du même jour : réparation des doublons (ordre de Fab)

Fab, dans le même appel : « Il y a aussi l'histoire des doublons. Ça ne
fonctionne pas. » Diagnostic fait contre Net Fab (le sien, qui marche),
défauts prouvés avec de vrais fichiers :

1. **Seuil silencieux** : l'interface cherchait à partir de 100 Ko sans
   le dire ni permettre de le changer ; Scan Clipia Wars était à 1 Mo
   (une recherche sur des doublons évidents retournait zéro groupe).
2. **Mauvaise copie conservée** : l'ordre alphabétique gardait
   « photo - Copie.jpg » et proposait l'original à la corbeille.
3. **Mauvais dossiers** : Clipia Clean devinait « ~\Documents », souvent
   vide quand Windows a déplacé les bibliothèques vers OneDrive ; aucun
   moyen d'ajouter un dossier.
4. **Affichage depuis le thread d'arrière-plan** : Tkinter exige le
   thread principal ; les listes pouvaient ne jamais se remplir.

Corrections (alignées sur Net Fab) : vrais dossiers connus Windows
(SHGetKnownFolderPath, OneDrive compris, + Vidéos et Musique), liste de
dossiers modifiable (ajouter/retirer), seuil réglable affiché (défaut
100 Ko, 0 = tout), tri de conservation de Net Fab (pas un nom en
« copie », puis le plus ancien, puis le chemin le plus court), et
affichage refait dans le thread principal pour tous les onglets.
La même correction de seuil et de conservation a été appliquée à
**Scan Clipia Wars v1.2.1**.

Vérification bout-en-bout (`tests/test_doublons.py`, 20 contrôles, plus
un test de l'onglet réel sous écran virtuel) : même contenu/noms
différents, même nom/dossiers différents, petits fichiers (seuil 0),
même taille/contenu différent (jamais regroupés), copie conservée =
l'original le plus ancien.

## Ajout du même jour (2) : audit de TOUS les onglets (ordre de Fab)

Fab : « Et les onglets d'après, c'est pareil. Le registre et je sais
plus quoi. » Audit onglet par onglet, contre Net Fab et Windows réel :

- **Nettoyage rapide** : marche (validé par Fab, 960 Mo via Clipia
  Wash) — **non touché** : `src/moteur.py` et `src/corbeille.py`
  inchangés, empreintes SHA-256 identiques à l'origine.
- **Doublons** : réparé (voir ci-dessus).
- **Gros fichiers — réparé** : l'onglet scannait TOUT le dossier
  utilisateur (~), AppData compris — long sur une petite machine et
  fichiers système proposés à la corbeille — alors que l'étiquette
  disait « dossiers personnels ». Il utilise maintenant la même liste
  de dossiers que l'onglet Doublons (comme Net Fab), étiquette
  corrigée ; la limite de résultats arrête désormais toute la
  recherche (avant : seulement le dossier courant). Et le seuil,
  figé à 100 Mo dans le code (ni affiché ni réglable), est devenu un
  réglage visible « Seuil (Mo) » dans l'onglet, comme le seuil des
  doublons. Vérifié dans l'interface réelle : seuil 100 → 3 fichiers
  triés par taille décroissante avec étiquette [installateur] ;
  seuil 160 → 1 seul ; seuil 40 → le fichier de 50 Mo apparaît ;
  envoi en corbeille du seul fichier sélectionné, les autres intacts.
- **Registre prudent — réparé** :
  - *faux positifs* : une entrée de démarrage sans guillemets avec un
    chemin à espaces (« C:\Program Files\…\app.exe /option ») était
    coupée au premier espace et déclarée « orpheline » à tort.
    L'extraction coupe maintenant à la fin du premier « .exe ».
  - *suppressions impossibles* : `DeleteKey` échoue sur les clés de
    désinstallation ayant des sous-clés → suppression récursive en
    repli.
  - *message cryptique* : quand Windows refuse le point de
    restauration, l'interface dit maintenant les vraies causes
    (protection système désactivée, point de moins de 24 h, droits
    admin) au lieu de « droits admin ? ». Les gardes sont inchangées :
    pas de point de restauration ou pas d'export .reg = rien n'est
    touché.
- **Journal** : fonctionnait ; bouton Recharger ancré en bas (même
  risque d'être masqué que les boutons Corbeille, corrigé aussi).

Vérifications : `tests/test_onglets.py` (16 contrôles : fichiers
réels de 50 à 200 Mo créés pour l'occasion, 6 formes d'entrées Run) +
test des trois onglets dans l'interface réelle sous écran virtuel
(gros fichiers trouvés et étiquetés, registre honnête hors Windows,
journal relu). Le registre reste à valider sur un vrai Windows : son
analyse lit winreg, absent de cette machine.

## Ce qui n'a PAS changé

Le nettoyage de base est strictement identique : `src/moteur.py` et
`src/corbeille.py` ont les mêmes empreintes SHA-256 qu'avant toute
cette session. Les fichiers modifiés sur les ordres explicites de Fab
sont `src/doublons.py`, `src/gros_fichiers.py`, `src/registre.py` et
l'interface `src/clipia_clean.py`.

## Vérifications faites

- `python tests/test_clipia_clean.py` : **23 vérifications, tout passe** ;
  `python tests/test_doublons.py` : **20 vérifications, tout passe**,
  plus le test bout-en-bout de l'onglet Doublons dans l'interface réelle.
- Interface lancée et capturée sous écran virtuel : accueil au repos et
  scan RGB en cours, toutes les catégories et les boutons visibles.
- Logo vérifié sur fond sombre, en 512 px, en icône et dans les visuels
  d'installation.

## Reste à faire pour obtenir le nouvel installateur

La compilation Windows ne se fait pas depuis cette machine Linux :
le dossier doit passer par la chaîne déjà prévue (GitHub Actions
Windows, voir `README.md`) pour produire le nouveau
`Setup-ClipiaClean.exe` v1.2.0. **Rien n'a été publié.**
