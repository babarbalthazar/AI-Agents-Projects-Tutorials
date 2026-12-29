# Short Form Script Agent

Base de connaissances en français pour un agent IA qui écrit des scripts de vidéos courtes. Elle vient de quatre vidéos :

| Clé | Vidéo | Fiches |
|---|---|---|
| `hooks` | Kallaway, [Give me 15 mins, and I'll make your hooks impossible to skip](https://www.youtube.com/watch?v=2byPP_9F0-Q) | 31 |
| `hooks1000` | heyDominik, [I Studied 1,000 Hooks, Here's How to ACTUALLY Go Viral](https://www.youtube.com/watch?v=Xqy9L-88wcw) | 33 |
| `story` | Kallaway, [How To Become A Master Storyteller](https://www.youtube.com/watch?v=t5Z-Q1bg1tU) | 32 |
| `brand` | Caleb Ralston, [How to Build a Personal Brand (Full Course)](https://www.youtube.com/watch?v=Ch4Sl0POBhU) | 335 |

Chaque fiche contient une idée, une courte citation originale, un lien vers le moment de la vidéo, une étape (`stage`), un type et une priorité de 1 (essentiel) à 3 (contexte).

## Utilisation

**Sans code** (projet Claude, GPT personnalisé) : collez `AGENT_PROMPT.md` dans les instructions et ajoutez `KNOWLEDGE.md` aux fichiers.

**Avec code** (Python 3, aucune dépendance) :

```bash
python build_db.py                                  # crée knowledge.db et KNOWLEDGE.md
python search.py "curiosité contraste" --stage hook
```

`search()` dans `search.py` s'importe comme outil d'agent, avec `AGENT_PROMPT.md` comme prompt système.

## Modifier la base

Modifiez `knowledge/*.jsonl`, puis relancez `build_db.py`. La construction échoue si un champ est invalide ou un identifiant en double.

Elle vérifie aussi que chaque citation figure dans la transcription à 45 secondes près de l'horodatage, si `transcripts/<clé>.json` existe :

```json
{"segments": [{"start": 37, "text": "..."}]}
```

Les transcriptions appartiennent aux auteurs et ne sont pas publiées ici. Celles utilisées viennent de sozai.app (`hooks`, `story`, `brand`) et de 2outube.com (`hooks1000`).

## Limites

- Le travail part des transcriptions, pas de l'image : ce qui est montré sans être dit n'est pas couvert.
- Les transcriptions sont automatiques et peuvent contenir des erreurs de mots.
- Les chiffres et résultats sont ceux annoncés par les auteurs, sans vérification. Les constats sur les plateformes dans la vidéo de Ralston datent de février 2025.
