<p align="center">
  <h1 align="center">matchum (맞춤)</h1>
  <p align="center">An agent skill that writes and proofreads Korean text by the official orthography rules of the National Institute of Korean Language, citing the rule behind every correction</p>
</p>

<p align="center">
  <a href="https://github.com/mimirlog/matchum/actions/workflows/ci.yml"><img src="https://github.com/mimirlog/matchum/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT"></a>
  <a href="https://github.com/mimirlog/matchum/releases"><img src="https://img.shields.io/github/v/release/mimirlog/matchum" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/Agent%20Skills-Claude%20%7C%20Codex-8A2BE2" alt="Agent Skills">
</p>

<p align="center"><a href="README.md">한국어</a> · <b>English</b></p>

## Demo

Below is a review of a short notice written for this demo. The checker script (`check.py`) found 7 candidates, and the skill confirmed and corrected them. The skill itself answers in Korean; the English glosses here are for this README only.

**Before**

```text
이번주 회의 결과를 공유해드립니다.
다음 회의는 2026.12.18 10 : 00에 열립니다.
안건은 몇일 뒤에 정리해서 보내 드릴께요.
참석이 어려우면 미리 연락해주세요.
```

**Corrected text**

```text
이번 주 회의 결과를 공유해 드립니다.
다음 회의는 2026. 12. 18. 10:00에 열립니다.
안건은 며칠 뒤에 정리해서 보내 드릴게요.
참석이 어려우면 미리 연락해 주세요.
```

**Corrections** (columns: #, original, correction, type, basis)

| # | 원문 | 수정 | 구분 | 근거 |
|---|---|---|---|---|
| 1 | 이번주 | 이번 주 | 오류 (error) | Standard Korean Dictionary — "이번 주" is two words |
| 2 | 공유해드립니다 | 공유해 드립니다 | 오류 (error) | Hangul Orthography Art. 47 (commentary) — an auxiliary verb cannot be attached after a derived "-하다" verb form of three or more syllables |
| 3 | 2026.12.18 | 2026. 12. 18. | 오류 (error) | Punctuation Rules 1.(2) — space after each period; the period standing for "day" may not be dropped |
| 4 | 10 : 00 | 10:00 | 오류 (error) | Punctuation Rules 6. — a colon between hours and minutes takes no spaces |
| 5 | 몇일 | 며칠 | 오류 (error) | Hangul Orthography Art. 27, note 2 |
| 6 | 드릴께요 | 드릴게요 | 오류 (error) | Hangul Orthography Art. 53 — the ending "-(으)ㄹ게" is not written with a tense consonant |
| 7 | 연락해주세요 | 연락해 주세요 | 오류 (error) | Hangul Orthography Art. 47 (commentary) — same as #2 |

## Quick start

```
/plugin marketplace add mimirlog/matchum
/plugin install matchum@matchum
```

Then ask Claude Code something like "이 글 맞춤법이랑 띄어쓰기 검수해 줘" ("proofread the spelling and spacing of this text"). For claude.ai and Codex, see [Installation](#installation).

## What it does

- **Writing mode**: when writing new Korean text such as reports, emails, or official letters, it follows the rules for spacing, spelling, and punctuation.
- **Review mode**: it corrects the given text and shows a table citing the rule for each change.

Principles it follows when reviewing:

- It separates rule violations (오류, error), consolidating mixed permitted spellings (통일, consistency), and style suggestions (권장, suggestion).
- It does not call a spelling wrong when the rules permit it.
- It does not touch quotations, official names, or code.
- Words that need a dictionary check are flagged, not guessed.

## Installation

### Claude Code (plugin)

```
/plugin marketplace add mimirlog/matchum
/plugin install matchum@matchum
```

### Claude Code (copy the folder)

Copy the `plugins/matchum/skills/matchum` folder into `~/.claude/skills/`.

```bash
git clone https://github.com/mimirlog/matchum.git
mkdir -p ~/.claude/skills
cp -r matchum/plugins/matchum/skills/matchum ~/.claude/skills/
```

### claude.ai

1. Download `matchum.skill` from [Releases](https://github.com/mimirlog/matchum/releases). From a clone, you can build it yourself with `python3 scripts/package_skill.py`.
2. Upload the file in claude.ai's skill settings. On an organization account, an admin must allow skills.

### OpenAI Codex (CLI, ChatGPT desktop app)

Copy the `plugins/matchum/skills/matchum` folder into Codex's user skill folder.

```bash
git clone https://github.com/mimirlog/matchum.git
mkdir -p ~/.codex/skills
cp -r matchum/plugins/matchum/skills/matchum ~/.codex/skills/
```

- Current Codex documentation uses `~/.agents/skills/`. If your version does not list the skill from the folder above, copy it there instead.
- To use it in one repository only, copy it into that repository's `.agents/skills/`.
- Restart Codex (the whole app, for the desktop app) after copying. Check the list with `/skills`, and call it directly with `$matchum`.

### (Optional) Adding the commentary references

The distribution contains only the full text of the Punctuation Rules and the core checklist. The commentary books of the National Institute of Korean Language are not included because of copyright (see [NOTICE.md](NOTICE.md)). With them added, the skill can cite detailed provisions and page numbers that the checklist does not cover.

1. Download these two PDFs from the Institute's website (https://korean.go.kr).
   - 『‘한글 맞춤법’, ‘표준어 규정’ 해설』 (2018), commentary on the Hangul Orthography and Standard Language Rules
   - 『문장 부호 해설』 (2014), commentary on the Punctuation Rules
2. Build the references.

   ```bash
   pip install pypdf
   python3 scripts/build_references.py \
     --spelling "한글 맞춤법 표준어 규정 해설.pdf" \
     --punctuation "문장 부호 해설.pdf"
   ```

   - By default this creates `references/local/` in the skill folder inside the repository.
   - To add them to an installed skill directly, pass the installed folder with `--skill-dir`. For example, `--skill-dir ~/.claude/skills/matchum` for Claude Code or `--skill-dir ~/.codex/skills/matchum` for Codex (`--skill-dir ~/.agents/skills/matchum` if you copied it to `~/.agents/skills/`).
3. For claude.ai, rebuild the `.skill` file with `python3 scripts/package_skill.py` and upload it again.

`references/local/` is listed in `.gitignore` and is never committed. Please keep these files for personal use only.

## Usage examples

- "이 보고서 맞춤법이랑 띄어쓰기 검수해 줘" (proofread this report's spelling and spacing)
- "matchum 기준으로 공지 메일 써 줘" (write a notice email following matchum)
- "첨부한 문서 문장 부호만 봐 줘" (check only the punctuation of the attached document)
- "고친 글만 줘" (give me only the corrected text, without the table)

Claude or Codex loads the skill automatically when the request matches its description. To make sure it is used, mention the skill by name (`$matchum` in Codex).

## How it works

Review happens in two steps.

1. **Checker script**: when a shell is available, `scripts/check.py` first finds error candidates that can be detected by form: date formats, spacing around colons and tildes, commonly misspelled words, the linking ㅅ (사이시옷), auxiliary verbs, bound nouns, and so on. It uses only the Python standard library, reads only local files, and makes no network access.

   ```bash
   python3 plugins/matchum/skills/matchum/scripts/check.py text.md          # human-readable output
   python3 plugins/matchum/skills/matchum/scripts/check.py text.md --json   # JSON output
   ```

   Each candidate has a level: **높음** (high, almost certainly an error), **확인** (check, decide from context), or **통일** (consistency, mixed usage within the document).
2. **Judgment by the instructions**: the agent follows the workflow and core checklist in `SKILL.md` to confirm the script's candidates, and looks at what the script cannot see (meaning-dependent word choice, context, quotations) itself. The result comes in three sections: corrected text → corrections → items that need checking.

The **type** column of the corrections table has three values.

| Type | Meaning |
|---|---|
| 오류 (error) | A rule violation. It must be fixed. |
| 통일 (consistency) | A document mixes the principle and a permitted spelling. It is aligned to the form used more often. |
| 권장 (suggestion) | A style suggestion, not a violation. Applied only on request. |

The **basis** is written as "한글 맞춤법 제○항" (Hangul Orthography Art. ○), "표준어 규정 제○항" (Standard Language Rules Art. ○), or "문장 부호 ○.(○)" (Punctuation Rules ○.(○)). Where no article applies, the actual source is named, such as the Standard Korean Dictionary or the Loanword Orthography.

## Using it with gongmoon

[gongmoon](https://github.com/mimirlog/gongmoon) is a sister skill that checks Korean public-document formats and public-language style (plain words, translationese). With both installed, gongmoon uses matchum's checklist and checker script and merges the two results into one corrections table. Where official-document format conflicts (for example, a colon after `붙임`, "attachment"), gongmoon wins.

The integration contract between the two skills (table format, JSON fields, section headings) is in [docs/matchum-gongmoon-contract.md](docs/matchum-gongmoon-contract.md) (Korean), and `tests/test_contract.py` checks it.

## Limitations and FAQ

- **It does not replace a dictionary.** Questions that need a dictionary, such as whether a compound is one word, are not guessed but listed under "items that need checking". With web search available, it looks up the Standard Korean Dictionary.
- **The script only proposes candidates.** It matches forms with regular expressions, so context is judged by the agent. A "확인" candidate may well be correct.
- **The commentary text is not included.** The distribution holds the rule text and a summary checklist only. For deeper review, build the [commentary references](#optional-adding-the-commentary-references) yourself.
- **It does not check official-document layout.** Item symbols, end marks and other public-document formats are handled by gongmoon.
- **Q. Does it change permitted spellings?** No. Spellings the rules permit, such as `먹어보다`, are not errors. It aligns them ("통일") only when a document mixes the principle and the permitted form.
- **Q. What about errors inside quotations?** Quotations are someone else's words, so they are not changed; the issue is listed under "items that need checking".

## Contributing

Please report wrong corrections or missed errors with the "교정 오류 신고" (correction report) form in [Issues](https://github.com/mimirlog/matchum/issues). How to change the code and checklist, run the tests, and write examples is in [CONTRIBUTING.md](CONTRIBUTING.md) (Korean). For security issues, see [SECURITY.md](SECURITY.md).

## License

- Code and documents written by the repository author: [MIT](LICENSE)
- Full text of the Punctuation Rules and the commentary consulted: [NOTICE.md](NOTICE.md)

This is a personal project, not affiliated with the National Institute of Korean Language or the Ministry of Culture, Sports and Tourism.
