#!/bin/sh
# Installe les dictionnaires Espagnol↔Français dans KOReader, sur la Kobo branchée au Mac :
#   curl -fsSL https://raw.githubusercontent.com/gregguuus/mots-kobo/main/kobo/dico.sh | sh
# (MOTSKOBO_BRANCH=<branche> pour une autre branche ; MOTSKOBO_VOLUME=<dossier> si la Kobo n'est pas /Volumes/KOBOeReader)
set -e
REPO=gregguuus/mots-kobo
BRANCH=${MOTSKOBO_BRANCH:-main}
BASE=${MOTSKOBO_DL:-https://github.com/$REPO/raw/$BRANCH/dictionnaires}
V=${MOTSKOBO_VOLUME:-/Volumes/KOBOeReader}
echo ""
echo "== Dictionnaires Espagnol ↔ Français pour KOReader =="
if [ ! -d "$V/.kobo" ]; then
  echo "Branche ta Kobo au Mac et touche « Connecter » sur la liseuse…"
  while [ ! -d "$V/.kobo" ]; do sleep 2; done
fi
if [ ! -d "$V/.adds/koreader" ]; then
  echo "KOReader n'est pas installé sur cette Kobo (dossier .adds/koreader introuvable)."
  echo "Installe-le d'abord (https://github.com/koreader/koreader/wiki/Installation-on-Kobo-devices), puis relance cette commande."
  exit 1
fi
D="$V/.adds/koreader/data/dict"
mkdir -p "$D"
TMP=$(mktemp -d)
for N in es-fr-riche fr-es-riche; do
  echo "Téléchargement de $N…"
  curl -fsSL "$BASE/$N.tar.gz" -o "$TMP/$N.tar.gz"
  rm -rf "$D/$N"
  tar -xzf "$TMP/$N.tar.gz" -C "$D"
  echo "  installé : $D/$N"
done
rm -rf "$TMP"
sync
if command -v diskutil >/dev/null 2>&1; then diskutil eject "$V" >/dev/null && echo "Kobo éjectée."; fi
echo ""
echo "C'est fini ! Débranche la Kobo, ouvre un livre en espagnol dans KOReader et maintiens un mot."
echo "Au premier lancement, KOReader : Recherche > Réglages > Dictionnaires > Gérer les dictionnaires"
echo "puis coche « Espagnol → Français (riche) » (et « Français → Espagnol (riche) ») et mets le premier en haut de la liste."
