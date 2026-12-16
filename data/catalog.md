# SinDocQA document catalog

Place this file at `data/catalog.md`. One row per collected document, based on the collectors' `Title.docx`, with the columns from the collection brief added. File names are the new names used inside `data/accepted/`, `data/noisy/` and `data/rejected/`.

## Status meanings

| Status | Meaning | Folder |
|---|---|---|
| ACCEPTED | Clean text, used in the main library | `data/accepted/` |
| NOISY | Text has encoding defects; kept only for the extraction-noise experiment, never in the main library | `data/noisy/` |
| REJECTED | Unusable (scanned, mostly tables, mixed language, or not informative) | `data/rejected/` |

ID prefixes: `D` = accepted, `N` = noisy, `R` = rejected. New accepted documents continue as D12, D13, ...

## Catalog

| id | file_name | title | topic | source_name | source_url | date_accessed | type | pages | sinhala_copy_test | read_aloud_ok | can_write_3_questions | licence_note | status | reject_reason | notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D01 | D01_volleyball_si.pdf | වොලිබෝල් | sport | Sinhala Wikipedia | https://w.wiki/3K8B$ | TODO | PDF | 9 | PASS (auto) | TODO | TODO | Wikipedia CC BY-SA | ACCEPTED | | Doubled ා after extraction; fix in cleaning |
| D02 | D02_sigiriya_si.pdf | සීගිරිය | history | Sinhala Wikipedia | https://si.wikipedia.org/wiki/%E0%B7%83%E0%B7%93%E0%B6%9C%E0%B7%92%E0%B6%BB%E0%B7%92%E0%B6%BA | TODO | PDF | 8 | PASS (auto) | TODO | TODO | Wikipedia CC BY-SA | ACCEPTED | | Doubled ා after extraction; fix in cleaning |
| D03 | D03_education_sl_si.pdf | ශ්‍රී ලංකාවේ අධ්‍යාපනය | education | Sinhala Wikipedia | https://w.wiki/3K8Be | TODO | PDF | 4 | PASS (auto) | TODO | TODO | Wikipedia CC BY-SA | ACCEPTED | | Doubled ා after extraction; fix in cleaning |
| D04 | D04_consumer_protection_si.pdf | පාරිභෝගික ආරක්ෂණය | consumer | Sinhala Wikipedia | https://w.wiki/3K7rk | TODO | PDF | 5 | PASS (auto) | TODO | TODO | Wikipedia CC BY-SA | ACCEPTED | | Doubled ා after extraction; fix in cleaning |
| D05 | D05_univ_colombo_si.pdf | කොළඹ විශ්වවිද්‍යාලය | education | Sinhala Wikipedia | https://w.wiki/3K7tH | TODO | PDF | 7 | PASS (auto) | TODO | TODO | Wikipedia CC BY-SA | ACCEPTED | | Doubled ා after extraction; fix in cleaning |
| D06 | D06_law_si.pdf | නීතිය | law | Sinhala Wikipedia | https://w.wiki/3K7vq | TODO | PDF | 12 | PASS (auto) | TODO | TODO | Wikipedia CC BY-SA | ACCEPTED | | Doubled ා after extraction; fix in cleaning |
| D07 | D07_degree_institutes_si.pdf | ශ්‍රී ලංකාවේ උපාධි ප්‍රධානය සඳහා වරලත් ආයතන ලැයිස්තුව | education | Sinhala Wikipedia | https://w.wiki/3K7v4 | TODO | PDF | 4 | PASS (auto) | TODO | TODO | Wikipedia CC BY-SA | ACCEPTED | | Borderline: mostly a list of 17 institutions. Drop if 3 questions cannot be written from single paragraphs |
| D08 | D08_photosynthesis_si.pdf | ප්‍රභාසංශ්ලේෂණය | science | Sinhala Wikipedia | https://si.wikipedia.org/w/index.php?title=%E0%B6%B4%E0%B7%8A%E2%80%8D%E0%B6%BB%E0%B6%B7%E0%B7%8F%E0%B7%83%E0%B6%82%E0%B7%81%E0%B7%8A%E0%B6%BD%E0%B7%9A%E0%B7%82%E0%B6%AB%E0%B6%BA | TODO | PDF | 4 | PASS (auto) | TODO | TODO | Wikipedia CC BY-SA | ACCEPTED | | Some pages put one word per line; join lines in cleaning |
| D09 | D09_sinharaja_si.pdf | සිංහරාජ වනාන්තරය (Sinharaja Forest) | environment | Sinhala Wikipedia | https://si.wikipedia.org/wiki/%E0%B7%83%E0%B7%92%E0%B6%82%E0%B7%84%E0%B6%BB%E0%B7%8F%E0%B6%A2_%E0%B7%80%E0%B6%B1%E0%B7%8F%E0%B6%B1%E0%B7%8A%E0%B6%AD%E0%B6%BB%E0%B6%BA | TODO | PDF | 26 | PASS (auto) | TODO | TODO | Wikipedia CC BY-SA | ACCEPTED | | Longest Wikipedia file; cut references section in cleaning |
| D10 | D10_icc_si.pdf | ජාත්‍යන්තර ක්‍රිකට් කවුන්සිලය | sport | Sinhala Wikipedia | https://w.wiki/3K8Bn | TODO | PDF | 8 | PASS (auto) | TODO | TODO | Wikipedia CC BY-SA | ACCEPTED | | Doubled ා after extraction; fix in cleaning |
| D11 | D11_anuradhapura_si.pdf | අනුරාධපුර නව නගරය | history | Sinhala Wikipedia | NOT RECORDED (missing from Title.docx) | TODO | PDF | 3 | PASS (auto) | TODO | TODO | Wikipedia CC BY-SA | ACCEPTED | | Collectors must add the page URL |
| N01 | N01_ird_ssl_notice_si.pdf | Notice regarding registration for Social Security Contribution Levy (PN/SSCL/2022-02) | tax | Inland Revenue Department | https://www.ird.gov.lk/si/type%20of%20taxes/sitepages/social%20security%20contribution%20levy%20(sscl).aspx?menuid=1207 | TODO | PDF | 3 | FAIL (wrong characters, e.g. දදපාර්තදම්න්තු) | NO (defects seen) | TODO | Public government document | NOISY | | High Sinhala ratio but glyph substitutions; cannot be repaired by rule |
| N02 | N02_terminal_benefits_si.pdf | Exemption of severance pay for employees | tax | Inland Revenue Department | www.ird.gov.lk (exact URL TODO) | TODO | PDF | 3 | FAIL (wrong characters, e.g. දස්වාන්ත) | NO (defects seen) | TODO | Public government document | NOISY | | Glyph substitutions; cannot be repaired by rule |
| N03 | N03_census_summary_si.pdf | Census of Population and Housing 2024: Executive Summary | statistics | Department of Census and Statistics | https://www.statistics.gov.lk/Population/StaticalInformation/CPH2024 | TODO | PDF | 2 | FAIL (wrong characters, e.g. වතාරතුරු) | NO (defects seen) | TODO | Public government document | NOISY | | Glyph substitutions; number-heavy text |
| N04 | N04_ird_tpr_guide_si.pdf | Registration and Update Guide (TPR Guidelines) | tax | Inland Revenue Department | www.ird.gov.lk (exact URL TODO) | TODO | PDF | 16 | FAIL (wrong characters, e.g. හඳුනාෙැනීගේ) | NO (defects seen) | TODO | Public government document | NOISY | | Glyph substitutions; "call 1944" line repeats on all pages |
| N05 | N05_first_instruction_si.pdf | First Instruction 2025-2026 (UGC student registration) | university | University Grants Commission | https://www.ugc.ac.lk/downloads/admissions/student_registration_25_26/First%20Instruction_%202025-2026.pdf | TODO | PDF | 4 | FAIL (vowel signs in wrong order; pages 3-4 Tamil legacy font) | NO (defects seen) | TODO | Public government document | NOISY | | Use pages 1-2 only after repair |
| N06 | N06_appropriation_act_si.pdf | Appropriation Act (03-2025) | law | Government document portal | https://documents.gov.lk/web/acts | TODO | PDF | 56 | FAIL (312 replacement characters) | NO (defects seen) | TODO | Public government document | NOISY | | Mostly financial tables; title line repeats on 54 pages |
| R01 | R01_accounting_assets_si.pdf | Accounting and Reconciliation of value of non-financial assets of the Government | finance | Treasury | http://www.treasury.gov.lk (exact URL TODO) | TODO | PDF | 3 | FAIL (no text layer) | n/a | NO | Public government document | REJECTED | scanned | No extractable text |
| R02 | R02_letter_nonfinancial_si.pdf | Letter: Non-financial Assets (Sinhala) | finance | Treasury | http://www.treasury.gov.lk (exact URL TODO) | TODO | PDF | 2 | FAIL (no text layer) | n/a | NO | Public government document | REJECTED | scanned | No extractable text |
| R03 | R03_letter_lands_si.pdf | Letter: lands and buildings (sad-letter-lands-bdgs) | finance | Treasury | http://www.treasury.gov.lk (exact URL TODO) | TODO | PDF | 2 | FAIL (no text layer) | n/a | NO | Public government document | REJECTED | scanned | No extractable text |
| R04 | R04_excess_votes_si.pdf | Sad-Excess & Error Votes | finance | Treasury | http://www.treasury.gov.lk (exact URL TODO) | TODO | PDF | 5 | FAIL (91 Sinhala characters) | n/a | NO | Public government document | REJECTED | too much table content / image | Content is a table image |
| R05 | R05_iit_guide_si.pdf | Guide to filing individual income tax return online | tax | Inland Revenue Department | www.ird.gov.lk (exact URL TODO) | TODO | PDF | 110 | FAIL (573 detached vowel signs, garbled) | NO | NO | Public government document | REJECTED | broken font and too much table/form content | Too long to repair or proofread |
| R06 | R06_f1_form_si.pdf | Listing Stage F1 Questionnaires (Census 2024) | statistics | Department of Census and Statistics | https://www.statistics.gov.lk/Population/StaticalInformation/CPH2024 | TODO | PDF | 6 | PASS (auto) | TODO | NO | Public government document | REJECTED | not informative | Blank survey questionnaire; no answerable passages |
| R07 | R07_dishanathi_si.pdf | Dishanathi (Vol. 1) | statistics | Department of Census and Statistics | https://www.statistics.gov.lk/Publication/newPage | TODO | PDF | 48 | MIXED (55% Sinhala) | n/a | NO | Public government document | REJECTED | mixed language | About half the pages are English statistical tables. Could serve as a cross-lingual test set later |
| - | (not received) | Solar system | science | Sinhala Wikipedia | https://si.wikipedia.org/wiki/%E0%B7%83%E0%B7%9E%E0%B6%BB%E0%B6%9C%E0%B7%8A%E2%80%8D%E0%B6%BB%E0%B7%84_%E0%B6%B8%E0%B6%AB%E0%B7%8A%E0%B6%A9%E0%B6%BD%E0%B6%BA | TODO | - | - | - | - | - | Wikipedia CC BY-SA | NOT RECEIVED | | Listed in Title.docx but no file was in the zip. Collectors to supply; it would become D12 |

## Summary

| Status | Count |
|---|---|
| ACCEPTED | 11 (D01-D11) |
| NOISY | 6 (N01-N06) |
| REJECTED | 7 (R01-R07) |
| NOT RECEIVED | 1 (Solar system) |

## What the collectors still need to do

1. Fill `date_accessed` for every row.
2. Add the exact page URLs where only a domain is given (IRD and Treasury rows) and the missing URL for D11.
3. Run the 60-second copy test and the read-aloud check on every ACCEPTED row and replace TODO with PASS/FAIL and YES/NO. The PASS (auto) entries come from a script (Sinhala letter ratio), which cannot detect wrong letters.
4. Confirm `can_write_3_questions` for each accepted document.
5. Supply the Solar system file, and 8-10 more clean documents (passport/licence/ID FAQs, exam rules, a health leaflet, a university handbook).

## Notes

- Links copied from `Title.docx` had a `utm_source=chatgpt.com` tracking parameter; it has been removed from every URL.
- Wikipedia PDFs extract with doubled `ා` (for example අධ්‍යාාපන). The cleaning step collapses it for matching.
- Sinhala ratio alone does not prove correct text. The four NOISY IRD/census files score 94-99% yet contain wrong characters.
