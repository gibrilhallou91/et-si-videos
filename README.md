# Et si ? — usine à vidéos TikTok

Ce dépôt fabrique automatiquement des vidéos verticales (1080×1920) pour la chaîne **« Et si ? »** :
personnage en blocs animé, voix off française gratuite, gros sous-titres style gaming et musique douce.
Tout tourne gratuitement sur GitHub Actions.

## Fabriquer une vidéo

- **Automatique** : chaque fois que tu modifies un fichier dans stories/, la vidéo de cette histoire se fabrique.
- **À la main** : onglet **Actions → Fabriquer les vidéos → Run workflow**, puis tape le nom du dossier (ex. enfants-adultes).

Après 2 à 4 minutes, ouvre l'exécution terminée (coche verte) et télécharge **videos** en bas de la page.
C'est un fichier .zip qui contient la vidéo .mp4, prête à poster sur TikTok et YouTube Shorts.

## Créer une nouvelle histoire

1. Copie le dossier stories/enfants-adultes et renomme-le (ex. stories/super-pouvoir), sans espaces ni accents.
2. Modifie histoire.json : le titre, puis pour chaque scène :
   - texte : ce que dit la voix off ;
   - decor : chambre, salon, classe, bureau, ville ou chaos ;
   - personnages : heros, leo, maman, papa, adulte, enfant, avec :
     - x : position de 0 (gauche) à 1 (droite), ou x0 / x1 pour le faire marcher,
     - anim : idle, parle, marche, saute, panique, leve_main,
     - options : "expression": "surpris", "taille": 1.3, "pupitre": true ;
   - objets (facultatif) : {"type": "bus", "x0": -0.45, "x1": 0.55}.
3. Enregistre (Commit) : la vidéo se fabrique toute seule.

## Réglages

- voix : voix edge-tts. Exemples : fr-FR-HenriNeural (homme), fr-FR-RemyMultilingualNeural (homme),
  fr-FR-DeniseNeural (femme).
- vitesse : par ex. -4% (plus lent) ou +5% (plus rapide).
- musique (facultatif) : mets un fichier musique.mp3 libre de droits dans le dossier de l'histoire et
  ajoute "musique": "musique.mp3". Sinon, une musique douce est générée automatiquement.
- volume_musique : 0.13 par défaut.

## Tester sur ton ordinateur (facultatif)

pip install -r requirements.txt
python scripts/fabriquer.py stories/enfants-adultes/histoire.json --sortie sortie/test.mp4

Il faut aussi avoir ffmpeg installé. Ajoute --hors-ligne pour tester l'image sans la voix.

La police Archivo Black (licence libre SIL OFL) est téléchargée automatiquement par GitHub.
