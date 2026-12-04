# Sources et licences des dictionnaires Espagnol ↔ Français

Les dictionnaires « Espagnol → Français (riche) » et « Français → Espagnol (riche) » sont un **assemblage** de plusieurs
ressources libres. Chaque source garde sa licence ; le contenu est fourni pour un **usage personnel**, sans garantie.

| Source | Ce qu'elle apporte | Licence |
|---|---|---|
| **Wiktionnaire** (fr.wiktionary.org), section espagnol, extrait par [wiktextract](https://github.com/tatuylonen/wiktextract) / kaikki.org, mis en StarDict par [alexis-morain](https://github.com/alexis-morain/koreader-spanish-french-dictionary) | définitions françaises des mots espagnols, formes conjuguées et pluriels décrits un à un | CC BY-SA 4.0 et GFDL (scripts : MIT) |
| **Wikcionario** (es.wiktionary.org) mis en StarDict par [xxyzz](https://github.com/xxyzz/wiktionary_stardict) (`es-es`) | définitions entièrement en espagnol, exemples, sinónimos | CC BY-SA 4.0 (scripts : GPLv3+) |
| **Wiktionnaire / Wikcionario** mis en StarDict par [xxyzz/wiktionary_stardict](https://github.com/xxyzz/wiktionary_stardict) (`es-fr`, `fr-es`) | prononciation (API), exemples traduits, synonymes, étymologie, définitions en espagnol des mots français | CC BY-SA 4.0 (scripts : GPLv3+) |
| **Wiktionary anglais** mis en TSV par [Vuizur/Wiktionary-Dictionaries](https://github.com/Vuizur/Wiktionary-Dictionaries) | la ligne « EN » (glose anglaise) | CC BY-SA 4.0 |
| **[Apertium](https://github.com/apertium/apertium-fr-es)** `apertium-fr-es` | liste lexicale bilingue français-espagnol révisée à la main (équivalents sûrs, genres) | GNU GPL v2 ou ultérieure |
| **[Open Multilingual Wordnet](https://github.com/omwn/omw-data)** : WOLF (français) et MCR (espagnol) | équivalents alignés par sens (affichés après « aussi : ») | WOLF : CeCILL-C · MCR : CC BY 3.0 |
| **[spacy-lookups-data](https://github.com/explosion/spacy-lookups-data)** | tables forme → lemme espagnol/français | MIT (voir le dépôt pour les données d'origine) |
| **[verbecc](https://pypi.org/project/verbecc/)** | génération des conjugaisons (outil, rien n'est copié) | LGPL |
| **[wordfreq](https://pypi.org/project/wordfreq/)** | classement par fréquence (outil, rien n'est copié) | Apache-2.0 (données CC BY-SA 4.0) |

Contenu du Wiktionnaire : © les contributeurs du Wiktionnaire, CC BY-SA 4.0 — https://fr.wiktionary.org/wiki/<mot>.
Citations : Ylonen, T. (2022) *Wiktextract: Wiktionary as Machine-Readable Structured Data*, LREC ; Bond, F. & Foster, R. (2013)
*Linking and extending an open multilingual wordnet*, ACL ; Sagot, B. & Fišer, D. (2008) *WOLF* ; Gonzalez-Agirre, A. et al., *MCR*.

Modifications apportées : mise en forme HTML pour StarDict, fusion des sources, formes conjuguées / pluriels / féminins
et formes à pronoms collés (*dámelo*, *diciéndole*) générées par règles, classement des équivalents par corroboration entre sources.
Si tu redistribues ces dictionnaires, conserve ces mentions et les licences ci-dessus.
Le code de construction (`dico/*.py`) est fourni sans garantie.
