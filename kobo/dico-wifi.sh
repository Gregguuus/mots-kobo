#!/bin/sh
# Depuis le MAC, sans câble : envoie le dictionnaire à la Kobo par le Wi-Fi (serveur SSH de KOReader).
# Usage : sh dico-wifi.sh <adresse IP de la Kobo> [es-total|en-total]   (par défaut : es-total)
set -e
IP=$1
[ -n "$IP" ] || { echo "Usage : sh dico-wifi.sh <adresse IP de la Kobo>   (ex. 192.168.1.23)"; exit 1; }
N=${2:-es-total}
case "$N" in es-total|en-total) ;; *) echo "Dictionnaire inconnu : $N (es-total ou en-total)"; exit 1;; esac
PORT=${MOTSKOBO_PORT:-2222}
USER_=${MOTSKOBO_USER:-root}
REPO=gregguuus/mots-kobo
BRANCH=${MOTSKOBO_BRANCH:-claude/kobo-discussion-lrzga7}
URL=${MOTSKOBO_DL:-https://github.com/$REPO/raw/$BRANCH/dictionnaires/$N.tar.gz}
DEST=${MOTSKOBO_DICT:-/mnt/onboard/.adds/koreader/data/dict}
T=$(mktemp -d)
echo "1/3 Téléchargement du dictionnaire sur le Mac (≈ 53 Mo)…"
curl -fL --progress-bar -o "$T/$N.tar.gz" "$URL"
echo "2/3 Connexion à la Kobo ($IP:$PORT)…"
SSH="ssh -n -p $PORT -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=10 $USER_@$IP"
$SSH "mkdir -p $DEST && echo connecté" || { echo "Connexion impossible : le serveur SSH de KOReader est-il activé, et la Kobo sur le même Wi-Fi que le Mac ?"; exit 1; }
echo "3/3 Envoi et installation (quelques minutes)…"
ssh -p $PORT -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null $USER_@$IP "cd $DEST && rm -rf $N && tar -xzf - && sync && echo installé" < "$T/$N.tar.gz"
rm -rf "$T"
case "$N" in en-total) TITRE="English → Français + English dictionary (total)";; *) TITRE="Español → Français + Diccionario español (total)";; esac
echo "FINI. Sur la Kobo : désactive le serveur SSH, redémarre KOReader, puis Dictionnaire > Paramètres : coche « $TITRE »."
