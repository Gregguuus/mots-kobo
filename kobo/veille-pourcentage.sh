#!/bin/sh
# Depuis le MAC, par Wi-Fi (serveur SSH de KOReader) : l'écran de veille de la Kobo affiche le pourcentage de lecture.
# Usage : sh veille-pourcentage.sh <adresse IP de la Kobo>          (ajoute « --supprimer » pour annuler)
set -e
IP=$1; [ -n "$IP" ] || { echo "Usage : sh veille-pourcentage.sh <adresse IP de la Kobo> [--supprimer]"; exit 1; }
PORT=${MOTSKOBO_PORT:-2222}; USER_=${MOTSKOBO_USER:-root}
DIR=${MOTSKOBO_KOREADER:-/mnt/onboard/.adds/koreader}/patches
F="$DIR/2-veille-pourcentage.lua"
SSH="ssh -n -p $PORT -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=10 $USER_@$IP"
if [ "$2" = "--supprimer" ]; then
  $SSH "rm -f $F && echo supprimé" || { echo "Connexion impossible."; exit 1; }
  echo "Retiré. Redémarre KOReader. (Le message de veille déjà enregistré reste : à changer dans Écran de veille > Message.)"; exit 0
fi
T=$(mktemp)
cat > "$T" <<'LUA'
-- Écran de veille : affiche le pourcentage de lecture du livre (%p) — installé par mots-kobo
G_reader_settings:saveSetting("screensaver_message", "%p %")
G_reader_settings:makeTrue("screensaver_show_message")
LUA
$SSH "mkdir -p $DIR && echo connecté" || { echo "Connexion impossible : le serveur SSH de KOReader est-il activé, et la Kobo sur le même Wi-Fi ?"; exit 1; }
ssh -p $PORT -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null $USER_@$IP "cat > $F && echo installé" < "$T"
rm -f "$T"
echo "FINI. Sur la Kobo : désactive le serveur SSH, redémarre KOReader (menu > Quitter, puis rouvre-le). Ensuite, à chaque mise en veille, le pourcentage s'affiche."
