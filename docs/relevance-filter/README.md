# SinDocQA | Fix for unrelated search results

SinDocQA now shows **No matches** when it cannot find a sufficiently relevant passage in the indexed documents. The fix applies to both Sinhala and Singlish questions.

## What went wrong

For example, a user could ask **“අද කොළඹ කාලගුණය කොහොමද?”** (“What is the weather in Colombo today?”). The library contains no live weather reports, yet the app could still display a passage and source links. A passage mentioning Colombo could rank first even if it said nothing about today's weather.

The problem was in the decision to display a result. Ranking answers the question “Which passage is closest?” Even a collection of poor matches has a first-place result.

Three parts of the old implementation allowed unrelated excerpts through.

1. `ask()` passed the highest reranker score to `not_sure()`. That code path returned immediately, skipping the existing semantic similarity and keyword coverage checks.
2. Even when `not_sure` was true, `ask()` still selected a best passage and returned up to three excerpts.
3. The web app displayed a warning alongside those excerpts, so users could mistake them for an answer.

## How the fix works

The search engine still retrieves and ranks candidate passages. It now checks **each candidate separately** before selecting an answer. The same passage must pass all three checks.

| Check | What it measures |
| --- | --- |
| Semantic similarity | Whether the multilingual E5 model places the question and passage close together in meaning. |
| Keyword coverage | How much of the question's important vocabulary appears in the passage. The check compares word prefixes, ignores common question words and gives more weight to rarer terms. |
| Reranker score | How relevant the cross-encoder finds the passage when it reads the question and passage together. |

Only qualifying passages can appear in the results or supply the best passage. If none qualify, `ask()` stops before selecting a passage. For the weather question, it returns the following response.

```json
{
  "reply": null,
  "understood_as": null,
  "not_sure": true,
  "passage": "",
  "results": []
}
```

The app shows **No matches**, suggests rephrasing the question and hides the copy button. Greetings and help requests still receive their usual replies.

## Files changed

| File | Responsibility |
| --- | --- |
| [src/qa.py](../../src/qa.py) | Shares the relevance checks between `search()` and `ask()` and returns an empty result when no passage qualifies. |
| [src/settings.json](../../src/settings.json) | Stores the thresholds for Sinhala and Singlish. |
| [app/app.py](../../app/app.py) | Stops rendering excerpts and source links when `not_sure` is true. |
| [tests/test_relevance.py](../../tests/test_relevance.py) | Tests unsupported questions, expected sources, misleadingly high reranker scores and greetings. |

The fix uses the existing models and documents. It requires no model retraining.

## Thresholds

These values apply to the models and document collection used in commit `9bbdac1`. Reranker scores are raw model outputs and can be negative. They are not percentages.

| Setting | Value | Meaning |
| --- | ---: | --- |
| `e5_limit` | 0.80 | Minimum semantic similarity for either script |
| `cover_limit` | 0.10 | Minimum weighted keyword coverage for either script |
| `rerank_limit_si` | -1.0 | Minimum Sinhala reranker score |
| `rerank_limit_sg` | -1.5 | Default minimum Singlish reranker score |
| `strong_cover_sg` | 0.30 | Singlish coverage at which the more permissive threshold applies |
| `rerank_limit_sg_strong_cover` | -2.5 | Minimum Singlish reranker score when coverage reaches 0.30 |

Converting Singlish to Sinhala can introduce spelling differences. Allowing a lower reranker score when key terms match recovered some valid Singlish results. Both the semantic similarity and keyword coverage checks still apply.

## Test results and limitations

The [labeled question set](../../eval/merged/questions.csv) contains 111 questions in its test split. The filter correctly withheld results for **19 of 23 unsupported questions**. It returned excerpts for **78 of 88 answerable questions**. Of those 78, **74** included the labeled evidence in at least one returned excerpt.

| Input | Unsupported questions correctly rejected | Answerable questions with results | Answerable questions with labeled evidence in the results |
| --- | ---: | ---: | ---: |
| Sinhala | 12/14 | 57/61 | 56/61 |
| Singlish | 7/9 | 21/27 | 18/27 |
| **Total** | **19/23** | **78/88** | **74/88** |

Four unsupported questions still received results, and ten answerable questions received none. A passage can discuss the right topic while omitting the requested detail. Conversely, a valid paraphrase may share too few words with the source. Review both types of error when adjusting thresholds.

## How to verify the fix

Run these commands from the project root with the [project environment](../../README.md#setup) active.

**Run the four regression tests**

```bash
python -m unittest discover -s tests -v
```

**Check the web app**

```bash
python app/app.py
```

Open the local URL printed in the terminal and try these questions.

| Question | Expected behavior |
| --- | --- |
| අද කොළඹ කාලගුණය කොහොමද? | No matches, no excerpts and no copy button |
| loke thiyena usama kanda mokakda | No matches |
| passport ekata apply karanne kohomada | Passport document `A01` appears first |
| විශ්වවිද්‍යාල ශිෂ්‍යාධාර ගෙවීම අත්හිටුවන්න පුළුවන් හේතු මොනවාද? | Bursary document `A09` appears first |

**Reproduce the evaluation**

```bash
python src/evaluate_all.py relevance
```

Open `eval/results/check_relevance.html`. The report includes development and test questions. Use the two test columns for the table above. The report calls rejected questions “warned” and counts labeled evidence under “answer top 3”.
