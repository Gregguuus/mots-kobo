# Dictionnaire total Español ⇄ Français pour KOReader

**Un seul** dictionnaire StarDict hors ligne, pour **lire des livres en espagnol sur la Kobo** avec KOReader : maintiens un mot, tout s'affiche
au même endroit — équivalents français, **définition entièrement en espagnol**, et le sens français → espagnol.

| | |
|---|---|
| Entrées | 744 487 |
| Formes reconnues (conjugaisons, pluriels, pronoms collés → mot de base) | 1 507 624 |
| Mots courants espagnols couverts¹ | 92 % des 30 000 plus fréquents |
| Mots courants français couverts¹ | 87 % des 30 000 plus fréquents |
| Taille sur la Kobo | ≈ 71 Mo (archive 44 Mo) |

¹ Liste de fréquence `wordfreq`, mots écrits avec leurs accents (les mots manquants sont surtout de l'anglais, du web, des mots sans accent).

## Ce que montre une entrée
- **Équivalents français** classés : en gras ceux corroborés par plusieurs sources, en petit (« aussi : ») ceux qui ne viennent que d'un wordnet ; genre des noms.
- **Définition en espagnol** (Wikcionario) : sens numérotés, exemples, synonymes, étymologie — sous un bandeau « DEFINICIÓN EN ESPAÑOL ».
- **Français → espagnol** : les mots français ont leur propre entrée ; si un mot existe dans les deux langues (*animal*), les deux apparaissent sous des bandeaux.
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
- Le sens **français → espagnol** est plus mince : le Wikcionario français-espagnol ne compte que ~7 400 entrées ; le reste vient d'Apertium, du wordnet et du
  Wiktionnaire inversé. Pour l'espagnol → français, c'est l'inverse : le Wiktionnaire est riche.
- Les « aussi : … » (wordnet) contiennent parfois un faux ami (*rápidamente* → « jeûner ») : ils ne sont affichés en petit que pour cette raison.
- Pas de lemmatisation dans KOReader : les formes sont **pré-générées**. Un mot irrégulier rare, absent du Wiktionnaire, peut manquer.
- Des définitions comme « Première personne du singulier… » viennent telles quelles du Wiktionnaire.

Sources et licences : voir [`LICENCES.md`](LICENCES.md).
