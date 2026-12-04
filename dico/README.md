# Dictionnaire total Español → Français + Diccionario español (KOReader)

**Un seul** dictionnaire StarDict hors ligne, pour **lire des livres en espagnol sur la Kobo** avec KOReader : maintiens un mot, tout s'affiche
au même endroit — équivalents français très riches **et** définition entièrement en espagnol.

| | |
|---|---|
| Entrées | 498 891 |
| Formes reconnues (conjugaisons, pluriels, pronoms collés → mot de base) | 1 315 254 |
| Mots espagnols courants couverts¹ | 97 % des 5 000 plus fréquents, 90 % des 30 000 |
| Taille sur la Kobo | ≈ 59 Mo (archive 40 Mo) |

¹ Liste de fréquence `wordfreq`, mots écrits avec leurs accents (les mots manquants sont surtout de l'anglais, du web, des mots sans accent).

## Ce que montre une entrée
- **Équivalents français** classés : en gras ceux corroborés par plusieurs sources, en petit (« aussi : ») ceux qui ne viennent que d'un wordnet ; genre des noms.
- **Définition en espagnol** (Wikcionario) : sens numérotés, exemples, synonymes, étymologie — sous un bandeau « DEFINICIÓN EN ESPAÑOL ».
- **« via l'anglais »** : pour ~24 000 mots sans traduction française, des équivalents tirés du wordnet à partir de la glose anglaise (plus incertains, en petit).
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
(ou, sans le Mac, copie à la main le dossier de `dictionnaires/es-total.tar.gz` dans `koreader/data/dict/`).

## Reconstruire
```
pip install -r dico/requirements.txt
python3 dico/fetch_sources.py        # télécharge les sources libres dans dico/work (≈ 400 Mo)
python3 dico/parse_sources.py
python3 dico/build_total.py          # écrit dico/work/out/es-total (le dictionnaire unique)
python3 dico/validate.py dico/work/out/es-total   # tri, décalages, dictzip
python3 -m unittest dico/test_morph.py
```
`DICO_WORK=<dossier>` change le dossier de travail. `check.py <out> mot1,mot2 mot3` mesure la couverture et affiche des entrées.

## Limites connues
- Le sens français → espagnol n'est volontairement plus inclus (code `build.py` conservé si besoin).
- Les mots rares absents du Wiktionnaire français n'ont qu'une définition en espagnol (et, si possible, un équivalent « via l'anglais »).
- Les « aussi : … » (wordnet) contiennent parfois un faux ami (*rápidamente* → « jeûner ») : ils ne sont affichés en petit que pour cette raison.
- Pas de lemmatisation dans KOReader : les formes sont **pré-générées**. Un mot irrégulier rare, absent du Wiktionnaire, peut manquer.
- Des définitions comme « Première personne du singulier… » viennent telles quelles du Wiktionnaire.

Sources et licences : voir [`LICENCES.md`](LICENCES.md).
