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

The search engine checks **each candidate separately** before selecting an answer. For example, `passport එකට apply කරන්නේ කොහොමද?` keeps the Sinhala words while the engine translates `passport` and `apply`. A vocabulary of domain terms and common Singlish spellings takes priority over approximate spelling matches.

The following checks apply to prose.

| Check | What it measures |
| --- | --- |
| Semantic similarity | Whether the multilingual E5 model places the question and passage close together in meaning. |
| Keyword coverage | How much of the question's important vocabulary appears in the passage. The check compares word prefixes, ignores common question words and gives more weight to rarer terms. |
| Reranker score | How relevant the cross-encoder finds the passage when it reads the question and passage together. |

The engine also checks for details such as a requested section number, a named role or a duration. It checks the highlighted text as well as the longer excerpt. These rules cover specific question patterns and cannot verify every possible claim.

When a heading repeats at the start of the next excerpt, the engine keeps the version with the data. For university location questions, an exact match in a directory row can override a low reranker score for the full table. The row must still meet the semantic similarity and keyword coverage requirements.

For Webometrics questions that specify a year and a national rank, the engine reads the PDF table columns directly. The heading in D07 is on page 3 and the rows are on page 4. The app shows the university name above a single source row. Checking the year column matters because the 2018 and 2016 editions list different universities in first place. A missing edition returns **No matches**.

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
| [src/evidence.py](../../src/evidence.py) | Checks requested details and selects matching location rows from university directories. |
| [src/settings.json](../../src/settings.json) | Stores the thresholds for Sinhala and Singlish. |
| [app/app.py](../../app/app.py) | Stops rendering excerpts and source links when `not_sure` is true. |
| [tests/test_relevance.py](../../tests/test_relevance.py) | Tests unsupported questions, expected sources, misleadingly high reranker scores and greetings. |

The fix uses the existing models and documents. It requires no model retraining.

## Thresholds

Reranker scores are raw model outputs and can be negative. They are not percentages.

| Setting | Value | Meaning |
| --- | ---: | --- |
| `e5_limit` | 0.80 | Default minimum semantic similarity |
| `strong_cover` | 0.30 | Coverage needed for a positive reranker score to qualify for a lower similarity threshold |
| `e5_limit_strong_match` | 0.78 | Minimum similarity for those strongly supported passages |
| `cover_limit` | 0.10 | Minimum weighted keyword coverage for either script |
| `rerank_limit_si` | -1.0 | Minimum Sinhala reranker score |
| `rerank_limit_sg` | -1.5 | Default minimum Singlish reranker score |
| `strong_cover_sg` | 0.30 | Singlish coverage at which the more permissive threshold applies |
| `rerank_limit_sg_strong_cover` | -2.5 | Minimum Singlish reranker score when coverage reaches 0.30 |

Converting Singlish to Sinhala can introduce spelling differences. Allowing a lower reranker score when key terms match recovered some valid Singlish results. Both the semantic similarity and keyword coverage checks still apply.

## Test results and limitations

The [labeled question set](../../eval/merged/questions.csv) contains 111 questions in its test split. Some of these questions guided the vocabulary and evidence rules, so the results measure regression performance on familiar examples. Use fresh questions to estimate performance on unseen wording.

| Test split | Unsupported questions rejected | Answerable questions with results | Expected evidence in any result | Expected evidence in the highlight |
| --- | ---: | ---: | ---: | ---: |
| Earlier filter (`9bbdac1`) | 19/23 | 78/88 | 74/88 | Unrecorded |
| Updated filter, Sinhala | 14/14 | 61/61 | 60/61 | 53/61 |
| Updated filter, Singlish | 9/9 | 27/27 | 26/27 | 24/27 |
| **Updated filter, total** | **23/23** | **88/88** | **86/88** | **77/88** |

The evidence check looks for the full normalized reference phrase. For example, Q204 returns the university's location, but the reference includes the following month from another column. The shorter highlight misses that exact match. Conversely, showing a relevant document alone does not guarantee a useful answer. In Q193 the excerpts mention the Sigiriya paintings without identifying the figures depicted. In Q135 the reference phrase spans two excerpts.

## How to verify the fix

Run these commands from the project root with the [project environment](../../README.md#setup) active.

**Run the regression tests**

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
| passport එකට apply කරන්නේ කොහොමද? | Passport document `A01` appears first |
| සබරගමුව විශ්වවිද්‍යාලය පිහිටලා තියෙන්නේ කොහේද? | The highlight includes බෙලිහුල්ඔය from `D07` |
| 2018 webometrics shrenigatha kirime palaweni sthanaya gaththa vishwavidyalaya mokakda | පේරාදෙණිය විශ්වවිද්‍යාලය with one source row from `D07`, page 4 |
| විශ්වවිද්‍යාල ශිෂ්‍යාධාර ගෙවීම අත්හිටුවන්න පුළුවන් හේතු මොනවාද? | Bursary document `A09` appears first |

**Reproduce the evaluation**

```bash
python src/evaluate_all.py relevance
```

Open `eval/results/check_relevance.html`. The report includes development and test questions. Use the two test columns for the table above. The report calls rejected questions “warned” and counts labeled evidence under “answer top 3” and “best passage”.
