# Dictionnaires Espagnol ↔ Français pour KOReader

Deux dictionnaires StarDict hors ligne, faits pour **lire des livres en espagnol sur la Kobo** avec KOReader :
maintiens un mot, la traduction s'affiche.

| | Entrées | Formes reconnues (→ lemme) | Mots courants couverts¹ |
|---|---|---|---|
| **Espagnol → Français (riche)** | 419 669 | 599 949 | 97 % des 5 000 mots les plus fréquents, 86 % des 30 000 |
| **Français → Espagnol (riche)** | 254 016 | 194 513 | 96 % des 5 000, 81 % des 30 000 |

¹ Mots de la liste de fréquence `wordfreq`, trouvés *avec* une traduction ou une définition (pas seulement une glose anglaise). Les mots
manquants des listes sont surtout de l'anglais, des mots d'internet ou des mots écrits sans accent (*tambien*, *aqui*).

## Ce que montre une entrée
- **Équivalents français** classés : en gras ceux corroborés par plusieurs sources, en petit (« aussi : ») ceux qui ne viennent que d'un wordnet ; genre des noms.
- **Définition du Wiktionnaire** : prononciation (API), sens numérotés, exemples traduits, synonymes, étymologie.
- **Ligne « EN »** : glose anglaise courte (utile quand la source française est pauvre).
- **Toutes les formes** : le mot sélectionné peut être conjugué (*tuvieron*, *fuésemos*), au pluriel ou au féminin (*jóvenes*, *heureuses*),
  ou collé à des pronoms (*dámelo*, *diciéndole*, *verlo*). L'entrée dit « forme de **tener** — passé simple, 3e pers. du plur. » et affiche les
  équivalents du verbe : un seul appui suffit, pas de second lookup.

## Installer sur la Kobo (une fois, depuis le Mac)
KOReader doit déjà être installé sur la Kobo. Branche-la, touche « Connecter », puis :
```
curl -fsSL https://raw.githubusercontent.com/gregguuus/mots-kobo/main/kobo/dico.sh | sh
```
Dans KOReader : *Recherche › Réglages › Dictionnaires › Gérer les dictionnaires*, coche les deux nouveaux et mets « Espagnol → Français (riche) » en premier
(ou, sans le Mac, copie à la main les dossiers de `dictionnaires/*.tar.gz` dans `koreader/data/dict/`).

## Reconstruire
```
pip install -r dico/requirements.txt
python3 dico/fetch_sources.py        # télécharge les sources libres dans dico/work (≈ 400 Mo)
python3 dico/parse_sources.py
python3 dico/build.py                # écrit dico/work/out/{es-fr-riche,fr-es-riche}
python3 dico/validate.py dico/work/out/es-fr-riche dico/work/out/fr-es-riche   # tri, décalages, dictzip
python3 -m unittest dico/test_morph.py
```
`DICO_WORK=<dossier>` change le dossier de travail. `check.py <out> mot1,mot2 mot3` mesure la couverture et affiche des entrées.

## Limites connues
- Le sens **français → espagnol** est plus mince : le Wikcionario français-espagnol ne compte que ~7 400 entrées ; le reste vient d'Apertium, du wordnet et du
  Wiktionnaire inversé. Pour l'espagnol → français, c'est l'inverse : le Wiktionnaire est riche.
- Les « aussi : … » (wordnet) contiennent parfois un faux ami (*rápidamente* → « jeûner ») : ils ne sont affichés en petit que pour cette raison.
- Pas de lemmatisation dans KOReader : les formes sont **pré-générées**. Un mot irrégulier rare, absent du Wiktionnaire, peut manquer.
- Des définitions comme « Première personne du singulier… » viennent telles quelles du Wiktionnaire.

Sources et licences : voir [`LICENCES.md`](LICENCES.md).
