#!/bin/sh
# Installe le dictionnaire total Español → Français + Diccionario español dans KOReader, sur la Kobo branchée au Mac :
#   curl -fsSL https://raw.githubusercontent.com/gregguuus/mots-kobo/main/kobo/dico.sh | sh
# (MOTSKOBO_BRANCH=<branche> pour une autre branche ; MOTSKOBO_VOLUME=<dossier> si la Kobo n'est pas /Volumes/KOBOeReader)
set -e
REPO=gregguuus/mots-kobo
BRANCH=${MOTSKOBO_BRANCH:-main}
BASE=${MOTSKOBO_DL:-https://github.com/$REPO/raw/$BRANCH/dictionnaires}
V=${MOTSKOBO_VOLUME:-/Volumes/KOBOeReader}
echo ""
echo "== Dictionnaire total espagnol → français + dictionnaire espagnol, pour KOReader =="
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
N=es-total
echo "Téléchargement du dictionnaire (≈ 40 Mo)…"
curl -fsSL "$BASE/$N.tar.gz" -o "$TMP/$N.tar.gz"
rm -rf "$D/$N" "$D/es-fr-riche" "$D/fr-es-riche"    # remplace aussi les anciens dictionnaires séparés
tar -xzf "$TMP/$N.tar.gz" -C "$D"
echo "  installé : $D/$N"
rm -rf "$TMP"
sync
if command -v diskutil >/dev/null 2>&1; then diskutil eject "$V" >/dev/null && echo "Kobo éjectée."; fi
echo ""
echo "C'est fini ! Débranche la Kobo, ouvre un livre en espagnol dans KOReader et maintiens un mot."
echo "Au premier lancement : Recherche > Réglages > Dictionnaires > Gérer les dictionnaires, coche « Español → Français + Diccionario español (total) »"
echo "et mets-le en premier. Un seul dictionnaire : traductions françaises ET définitions entièrement en espagnol."
