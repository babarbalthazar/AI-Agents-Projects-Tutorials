# Short Form Script Agent

Base de connaissances en français pour un agent IA qui écrit des scripts de vidéos courtes, explique leur diffusion et analyse leurs résultats. Elle contient 724 fiches tirées de 16 vidéos :

| Clé | Vidéo | Date | Fiches |
|---|---|---|---|
| `hooks` | Kallaway, [Give me 15 mins, and I'll make your hooks impossible to skip](https://www.youtube.com/watch?v=2byPP_9F0-Q) | juillet 2025 | 31 |
| `hooks1000` | heyDominik, [I Studied 1,000 Hooks, Here's How to ACTUALLY Go Viral](https://www.youtube.com/watch?v=Xqy9L-88wcw) | juillet 2025 | 33 |
| `story` | Kallaway, [How To Become A Master Storyteller](https://www.youtube.com/watch?v=t5Z-Q1bg1tU) | novembre 2024 | 32 |
| `brand` | Caleb Ralston, [How to Build a Personal Brand (Full Course)](https://www.youtube.com/watch?v=Ch4Sl0POBhU) | avril 2025 | 335 |
| `mosseri2026` | Colin and Samir, avec Adam Mosseri, [How to Win on Instagram in 2027](https://www.youtube.com/watch?v=sxizdQ2hRfk) | octobre 2026 | 39 |
| `mosseri2025` | Build Your Tribe, avec Adam Mosseri, [Head of INSTAGRAM reveals secrets to GROWING in 2026](https://www.youtube.com/watch?v=b_MGyd8TKdQ) | avril 2025 | 32 |
| `algo` | Kallaway, [How Social Media Algorithms Actually Work (And How to Beat Them)](https://www.youtube.com/watch?v=8cQidXgtGmU) | mars 2026 | 25 |
| `algo_goals` | Kallaway, [I Reversed Engineered Social Media Algorithms](https://www.youtube.com/watch?v=94ezZMYPzls) | vers septembre 2026 | 21 |
| `shifts` | Kallaway, [The NEW Way to WIN on Social Media in 2026](https://www.youtube.com/watch?v=ImzoNTrgvFg) | avril 2026 | 15 |
| `igdata` | heyDominik, [How to Force the Instagram Algorithm to Push Your Reels (based on data)](https://www.youtube.com/watch?v=6u4MGM_KZ5I) | octobre 2026 | 31 |
| `igupdates` | Build Your Tribe, [7 New Instagram Algorithm Updates for 2027](https://www.youtube.com/watch?v=AbaIva6oY68) | décembre 2026 | 17 |
| `igsignals` | Build Your Tribe, [NEW Instagram Algorithm: How To Go Viral And Get Followers](https://www.youtube.com/watch?v=dzYQ2bTku2U) | vers octobre 2026 | 17 |
| `trust` | Anatomy of a Brand, avec Caleb Ralston, [What the Man Behind 3 Billion Organic Impressions Actually Thinks About Virality](https://www.youtube.com/watch?v=MHz81ELDrs8) | avril 2026 | 29 |
| `formula` | Caleb Ralston, [The Formula to Make ANY Personal Brand Blow Up](https://www.youtube.com/watch?v=3We6G9-UkLo) | octobre 2026 | 20 |
| `contagious` | Think School, avec Jonah Berger, [The Science of VIRALITY](https://www.youtube.com/watch?v=wPQez8ft91g) | août 2026 | 33 |
| `jobs` | Dao Nguyen (TED), [What makes something go viral?](https://www.youtube.com/watch?v=Kab-mpU-YVM) | janvier 2018 | 14 |

Chaque fiche contient une idée, une courte citation originale, un lien vers le moment de la vidéo, une étape (`stage`), un type et une priorité de 1 (essentiel) à 3 (contexte). Elle indique aussi sa date et son niveau de preuve (`evidence`) :

- `platform` : parole d'un responsable d'Instagram ;
- `research` : travaux d'un chercheur ;
- `data` : chiffres d'un créateur ou étude qu'il cite ;
- `opinion` : avis de l'auteur.

## Utilisation

**Sans code** (projet Claude, GPT personnalisé) : collez `AGENT_PROMPT.md` dans les instructions et ajoutez `KNOWLEDGE.md` aux fichiers.

**Avec code** (Python 3, aucune dépendance) :

```bash
python build_db.py                                  # crée knowledge.db et KNOWLEDGE.md
python search.py "curiosité contraste" --stage hook
python search.py "portée" --evidence platform       # seulement la parole d'Instagram
python diagnose.py posts.example.csv                # trouve le point faible de chaque vidéo
```

`search()` et `diagnose()` s'importent comme outils d'agent, avec `AGENT_PROMPT.md` comme prompt système.

## Suivre ses vidéos

Copiez `posts.example.csv` (données fictives) en `posts.csv`, que Git ignore, et ajoutez une ligne par vidéo : date, titre, type de hook, sujet, durée et temps moyen vu en secondes, vues, skip rate en %, partages. Laissez vide une mesure inconnue.

`diagnose.py` vérifie dans l'ordre le hook, la rétention, le partage puis le ciblage, et s'arrête au premier point faible. Il compare chaque vidéo à la médiane du compte dès cinq autres vidéos, et montre les hooks et sujets qui marchent le mieux dès trois vidéos.

## Modifier la base

Modifiez `knowledge/*.jsonl`, puis relancez `build_db.py`. La construction échoue si un champ est invalide ou un identifiant en double.

Elle vérifie aussi que chaque citation figure dans la transcription à 45 secondes près de l'horodatage, si `transcripts/<clé>.json` existe :

```json
{"segments": [{"start": 37, "text": "..."}]}
```

Les transcriptions appartiennent aux auteurs et ne sont pas publiées ici. Celles utilisées viennent de sozai.app (`hooks`, `story`, `brand`) et de 2outube.com (toutes les autres).

## Limites

- Le travail part des transcriptions, pas de l'image : ce qui est montré sans être dit n'est pas couvert.
- Les transcriptions sont automatiques et peuvent contenir des erreurs de mots.
- Les chiffres et résultats sont ceux annoncés par les auteurs, sans vérification. Les seuils de `diagnose.py` viennent surtout des données non publiées de heyDominik et concernent Instagram.
- Le fonctionnement interne de l'algorithme n'est pas public. Le test sur 200 personnes ou le « score de confiance » sont des modèles de créateurs.
- Les règles d'Instagram changent. Revérifiez les fiches `algorithm` et `distribution` après quelques mois. Une date « vers » est estimée.
