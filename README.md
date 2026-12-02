# Montage Studio

Montage automatique des recs Fortnite : Cup, Ranked Reload, Ranked Battle Royale,
Arène Box Fight (rang + manches) et Créatif 1v1 (score lu en haut de l'écran).

**Télécharger l'app : [page de téléchargement](https://github.com/camraa/montage-studio/releases/tag/installateur)** (Windows 10/11 64 bits) : `MontageStudio_Setup_SansNVIDIA.exe` (un seul fichier, marche sur tous les PC) ou l'édition NVIDIA, plus rapide (`MontageStudio_Setup.exe` + ses fichiers `.bin` dans le même dossier).

## Les fichiers à double-cliquer
| Fichier | Quand | Durée |
|---|---|---|
| **STUDIO.bat** | Tester une modif : **Pull origin** puis double-clic. L'app s'ouvre directement depuis le code. | quelques s |
| *(rien)* | **Mises à jour automatiques** : chaque envoi de code publie une mise à jour toute seule (voir plus bas). | ~1 min |
| **PUBLIER_MAJ.bat** | Secours : publier à la main depuis ton PC (version et notes automatiques). | ~30 s |
| *(rien)* | **Installateur** (`MontageStudio_Setup.exe`) : fabriqué par GitHub. Pour le refaire (nouvelle bibliothèque) : onglet Actions > « Publier l'installateur » > Run workflow. | ~1 h |

Une mise à jour peut ajouter de nouveaux fichiers de code : pas besoin de réinstaller l'app pour ça.

## Mises à jour automatiques
Le dépôt est public : chaque envoi de code publie une mise à jour dans ses **Releases** (GitHub Actions,
aucun jeton à régler). Les apps la récupèrent au lancement et toutes les 20 min.
Pour envoyer du code sans publier : mettre le mot-clé no-maj entre crochets dans le message du commit.
Lien de téléchargement pour les clients : https://github.com/camraa/montage-studio/releases/tag/installateur

## Mises à jour signées (recommandé)
Sans signature, quelqu'un qui prendrait le contrôle de ton compte GitHub pourrait envoyer son propre code
dans l'app de tous tes clients. Avec la signature, l'app n'installe que les mises à jour signées par **ta clé
privée**, qui reste sur ton PC.

1. Une seule fois : `PUBLIER_MAJ.bat --nouvelle-cle`. La clé privée est créée dans
   `%APPDATA%\MontageStudio-publication\cle_privee_maj.txt` : **fais-en une copie de secours** (clé USB,
   gestionnaire de mots de passe). Sans elle, plus aucune mise à jour possible pour les apps installées.
2. Envoie `update_key.py` sur GitHub (il contient la clé publique, rien de secret).
3. Onglet Actions > « Publier l'installateur » > Run workflow : les apps installées avec ce nouvel installateur
   refusent toute mise à jour non signée. Les anciennes installations continuent comme avant jusqu'à leur réinstallation.
4. Ensuite, publie avec `PUBLIER_MAJ.bat` (GitHub ne publie plus tout seul : il n'a pas ta clé, c'est le but).

Dans tous les cas, les tests (`tests/`) doivent passer avant une publication, sur GitHub comme sur ton PC.

## Sur un nouveau PC
GitHub Desktop → Clone → `camraa/montage-studio`, puis **STUDIO.bat** (installe ce qu'il faut au 1er lancement).
Pour installer l'app (exe) : télécharge `MontageStudio_Setup.exe` depuis https://github.com/camraa/montage-studio/releases/tag/installateur

## Ce que fait le montage
- Coupe le salon, le matchmaking, le début du bus, les creux de plus de 5 min sans kill ni palier de top, et le spectate de fin.
- Carton récap avant chaque game : points et avancement de la Cup, ou rang + ELO gagné en Ranked.
- Musique sur les cartons, qui baisse toute seule quand tu parles ou que le jeu fait du bruit.
  Ajoute tes musiques libres de droits dans `musiques\` (mp3, wav, ogg, m4a, flac).
- Cup : musique stressante sur les 2 dernières minutes de chaque partie (dossier `musiques\fin_de_zone\`),
  plus discrète et qui baisse sous ta voix. Réglable ou désactivable dans l'onglet Rendu.
- Toutes les musiques fournies sont composées par code : libres de droits, utilisables sur YouTube.
- Rendu 4K 60 i/s sur la carte graphique : `[PRÉ-UPLOAD] <nom> - <mode> 4K.mp4` dans Vidéos ;
  le rec d'origine est rangé dans `Vidéos\Vidéos brutes`. Un `.txt` avec titre + chapitres YouTube est créé à côté.
- Miniatures : onglet Miniatures → 4 variantes → Exporter vers `Vidéos\Miniatures`.

## Pour les réseaux
- **Shorts TikTok** (Rendu → Créer les Shorts) : les meilleurs enchaînements de kills en vidéos verticales
  1080x1920 avec gros titre auto et **sous-titres de ta voix** mot par mot → `Vidéos\Shorts`.
  Tes **réactions au son** (voix qui monte d'un coup) comptent aussi : bonus pour un fight où tu réagis,
  et une grosse réaction sans kill peut devenir un Short. Piste du micro réglable (onglet Rendu → Shorts).
- **Fenêtre** : glisser la barre de titre contre le haut de l'écran = plein écran, contre un côté = moitié,
  dans un coin = quart (aperçu bleu comme Windows) ; tirer vers le bas pour restaurer ; double-clic = agrandir.
  Icône dans la zone de notification (ouvrir, mises à jour, quitter) + notification à la fin d'une analyse / d'un rendu.
  Version et état des mises à jour toujours visibles en haut à droite (⚠ = problème, détail au survol).
- **Reprise après plantage** : si l'app ou le PC s'arrête pendant une analyse ou un rendu, la tâche apparaît
  « interrompue » dans la File avec **Reprendre là où ça s'est arrêté** : l'analyse repart de la dernière image lue,
  le rendu garde les morceaux déjà finis. Le montage final s'écrit sous « (en cours) » et n'est renommé qu'une
  fois complet : un ancien montage n'est jamais remplacé par une vidéo cassée.
- **Mode direct** (onglet Progression → Mode direct) : pendant que tu joues, l'app lit ton rang à l'écran au salon
  (sans compte Epic), met à jour la Progression (session « Mode direct » du jour) et un widget pour le live :
  `http://127.0.0.1:8765/live/widget` (source Navigateur / Lien, 400×120). L'app doit rester ouverte.
- **Bip sur les gros mots** (onglet Rendu → Gros mots, activé par défaut) : ta voix est transcrite,
  chaque gros mot (FR + EN, insultes) est coupé et remplacé par un bip, dans le montage et les Shorts
  (sous-titres masqués : « p***** »). Mots en plus réglables. Piste du micro : onglet Rendu → Shorts.
- **Texte YouTube** (touche Y, ou bouton « Texte YouTube » dans la file après un rendu) : 3 titres,
  description avec chapitres détaillés (kills, points / ELO par game), tags — boutons Copier.
  Aussi enregistré dans `<montage>.txt` à côté de la vidéo.
- **Progression** (onglet Progression, touche 5) : chaque rec analysé s'ajoute tout seul — rang en fin de
  session (Ranked), points par cup, kills, jours de grind. « Miniature de progression » ouvre une miniature
  préremplie (rang de départ du grind, rang actuel, jour du grind, ELO de la dernière session).
- **Sous-titres YouTube** : option « Fichier .srt » dans l'onglet Rendu (à envoyer avec la vidéo).
- **Compteur en direct** pendant les games : partie, kills (s'allume à chaque kill), points ou rang.
- **Carton de fin de Cup** avec le graphique des points partie par partie.
- **Studio de bannières** (onglet Bannières) : miniatures Cup (classement, mystère #?, duo, gros titre),
  Ranked (grind, avant/après), bannière de chaîne, écran de fin, bandeau de stream, bannière X.
  Ton skin est détouré depuis le rec (curseur sur ton skin → « Détourer »). Tes vraies icônes de rangs / cups :
  dépose-les en PNG dans le dossier « Mes icônes » (elles remplacent les badges dessinés).

## Dans l'app
- Raccourcis : Espace lecture, S couper, Suppr supprimer, A ajouter, Ctrl+S, Ctrl+Z, Ctrl+R.
- Fenêtre façon Mac : boutons rouge / orange / vert, double-clic sur la barre du haut pour agrandir.
  Cadre Windows classique : Affichage → Fenêtre façon Mac (décocher), puis relancer.
- Refaire l'analyse d'un rec : Projet → Refaire le scan complet.
