#!/bin/sh
# Depuis le MAC, sans câble : envoie le dictionnaire à la Kobo par le Wi-Fi (serveur SSH de KOReader).
# Usage : sh dico-wifi.sh <adresse IP de la Kobo>
set -e
IP=$1
[ -n "$IP" ] || { echo "Usage : sh dico-wifi.sh <adresse IP de la Kobo>   (ex. 192.168.1.23)"; exit 1; }
PORT=${MOTSKOBO_PORT:-2222}
USER_=${MOTSKOBO_USER:-root}
REPO=gregguuus/mots-kobo
BRANCH=${MOTSKOBO_BRANCH:-claude/kobo-discussion-lrzga7}
URL=${MOTSKOBO_DL:-https://github.com/$REPO/raw/$BRANCH/dictionnaires/es-total.tar.gz}
DEST=${MOTSKOBO_DICT:-/mnt/onboard/.adds/koreader/data/dict}
T=$(mktemp -d)
echo "1/3 Téléchargement du dictionnaire sur le Mac (≈ 53 Mo)…"
curl -fL --progress-bar -o "$T/es-total.tar.gz" "$URL"
echo "2/3 Connexion à la Kobo ($IP:$PORT)…"
SSH="ssh -n -p $PORT -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=10 $USER_@$IP"
$SSH "mkdir -p $DEST && echo connecté" || { echo "Connexion impossible : le serveur SSH de KOReader est-il activé, et la Kobo sur le même Wi-Fi que le Mac ?"; exit 1; }
echo "3/3 Envoi et installation (quelques minutes)…"
ssh -p $PORT -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null $USER_@$IP "cd $DEST && rm -rf es-total es-fr-riche fr-es-riche && tar -xzf - && sync && echo installé" < "$T/es-total.tar.gz"
rm -rf "$T"
echo "FINI. Sur la Kobo : désactive le serveur SSH, redémarre KOReader, puis Dictionnaire > Paramètres : coche « Español → Français + Diccionario español (total) »."
