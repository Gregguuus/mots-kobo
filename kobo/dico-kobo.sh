#!/bin/sh
# À lancer SUR la Kobo (terminal de KOReader), avec le Wi-Fi activé. Aucun câble, aucun ordinateur.
# Installe le dictionnaire es-total dans KOReader sans toucher aux autres dictionnaires.
REPO=gregguuus/mots-kobo
BRANCH=${MOTSKOBO_BRANCH:-claude/kobo-discussion-lrzga7}
URL=${MOTSKOBO_DL:-https://github.com/$REPO/raw/$BRANCH/dictionnaires/es-total.tar.gz}
D=${MOTSKOBO_DICT:-/mnt/onboard/.adds/koreader/data/dict}
[ -d "$D" ] || mkdir -p "$D" || { echo "Impossible de créer $D"; exit 1; }
T="$D/.es-total.tar.gz"
echo "Téléchargement (≈ 53 Mo), patiente…"
if command -v curl >/dev/null 2>&1; then curl -fL -o "$T" "$URL"; else wget -O "$T" "$URL"; fi
if [ ! -s "$T" ]; then rm -f "$T"; echo "ÉCHEC du téléchargement : vérifie que le Wi-Fi est connecté."; exit 1; fi
rm -rf "$D/es-total" "$D/es-fr-riche" "$D/fr-es-riche"
tar -xzf "$T" -C "$D" || { echo "ÉCHEC de l'extraction"; rm -f "$T"; exit 1; }
rm -f "$T"; sync
echo "FINI : $D/es-total installé. Redémarre KOReader, puis Dictionnaire > Paramètres : coche « Español → Français + Diccionario español (total) »."
