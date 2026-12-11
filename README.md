<p align="center">
  <h1 align="center">matchum (맞춤)</h1>
  <p align="center">국립국어원 어문 규범에 맞춰 한국어 글을 쓰고, 고친 곳마다 근거 조항을 밝히는 에이전트 스킬</p>
</p>

<p align="center">
  <a href="https://github.com/mimirlog/matchum/actions/workflows/ci.yml"><img src="https://github.com/mimirlog/matchum/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT"></a>
  <a href="https://github.com/mimirlog/matchum/releases"><img src="https://img.shields.io/github/v/release/mimirlog/matchum" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/Agent%20Skills-Claude%20%7C%20Codex-8A2BE2" alt="Agent Skills">
</p>

<p align="center"><b>한국어</b> · <a href="README.en.md">English</a></p>

## 데모

직접 지은 짧은 안내문을 검수한 결과입니다. 점검 스크립트(`check.py`)가 후보 7개를 찾았고, 스킬이 이를 확인해 아래처럼 고쳤습니다.

**교정 전**

```text
이번주 회의 결과를 공유해드립니다.
다음 회의는 2026.12.18 10 : 00에 열립니다.
안건은 몇일 뒤에 정리해서 보내 드릴께요.
참석이 어려우면 미리 연락해주세요.
```

**교정 결과**

```text
이번 주 회의 결과를 공유해 드립니다.
다음 회의는 2026. 12. 18. 10:00에 열립니다.
안건은 며칠 뒤에 정리해서 보내 드릴게요.
참석이 어려우면 미리 연락해 주세요.
```

**수정 내역**

| # | 원문 | 수정 | 구분 | 근거 |
|---|---|---|---|---|
| 1 | 이번주 | 이번 주 | 오류 | 『표준국어대사전』 — '이번 주'는 두 단어 |
| 2 | 공유해드립니다 | 공유해 드립니다 | 오류 | 한글 맞춤법 제47항 해설 — '-하다' 파생어 활용형이 3음절 이상이면 보조 용언을 붙여 쓸 수 없음 |
| 3 | 2026.12.18 | 2026. 12. 18. | 오류 | 문장 부호 1.(2) — 마침표 뒤를 띄우고 '일' 자리 마침표를 생략하지 않음 |
| 4 | 10 : 00 | 10:00 | 오류 | 문장 부호 6. 붙임 — 시와 분을 가르는 쌍점은 앞뒤를 붙여 씀 |
| 5 | 몇일 | 며칠 | 오류 | 한글 맞춤법 제27항 붙임 2 |
| 6 | 드릴께요 | 드릴게요 | 오류 | 한글 맞춤법 제53항 — '-(으)ㄹ게'는 된소리로 적지 않음 |
| 7 | 연락해주세요 | 연락해 주세요 | 오류 | 한글 맞춤법 제47항 해설 — '-하다' 파생어 활용형이 3음절 이상이면 보조 용언을 붙여 쓸 수 없음 |

## Quick start

```
/plugin marketplace add mimirlog/matchum
/plugin install matchum@matchum
```

설치한 뒤 Claude Code에서 "이 글 맞춤법이랑 띄어쓰기 검수해 줘"처럼 요청하면 됩니다. claude.ai와 Codex는 아래 [설치](#설치)를 보세요.

## 무엇을 하나요

- **작성 모드**: 보고서, 메일, 공문 같은 한국어 글을 새로 쓸 때 띄어쓰기, 맞춤법, 문장 부호를 규범에 맞게 씁니다.
- **검수 모드**: 주어진 글을 고치고, 고친 곳마다 근거 조항을 표로 보여 줍니다.

검수할 때 지키는 원칙은 다음과 같습니다.

- 규범 위반(오류), 허용 표기 혼용 정리(통일), 문체 제안(권장)을 구분합니다.
- 규정이 허용한 표기는 틀렸다고 하지 않습니다.
- 인용문, 공식 명칭, 코드는 고치지 않습니다.
- 사전 확인이 필요한 낱말은 추측하지 않고 따로 표시합니다.

## 설치

### Claude Code (플러그인)

```
/plugin marketplace add mimirlog/matchum
/plugin install matchum@matchum
```

### Claude Code (직접 복사)

`plugins/matchum/skills/matchum` 폴더를 `~/.claude/skills/`에 복사합니다.

```bash
git clone https://github.com/mimirlog/matchum.git
mkdir -p ~/.claude/skills
cp -r matchum/plugins/matchum/skills/matchum ~/.claude/skills/
```

### claude.ai

1. [Releases](https://github.com/mimirlog/matchum/releases)에서 `matchum.skill`을 내려받습니다. 저장소를 내려받은 경우에는 `python3 scripts/package_skill.py`로 직접 만들 수 있습니다.
2. claude.ai의 스킬 설정 화면에서 파일을 올립니다. 조직 계정이면 관리자가 스킬 기능을 허용해야 합니다.

### OpenAI Codex (CLI, ChatGPT 데스크탑앱)

`plugins/matchum/skills/matchum` 폴더를 Codex의 사용자 스킬 폴더에 복사합니다.

```bash
git clone https://github.com/mimirlog/matchum.git
mkdir -p ~/.codex/skills
cp -r matchum/plugins/matchum/skills/matchum ~/.codex/skills/
```

- Codex 문서의 최신 안내는 `~/.agents/skills/`입니다. 쓰는 버전에서 위 폴더의 스킬이 보이지 않으면 그 폴더에 복사하세요.
- 한 저장소에서만 쓰려면 그 저장소의 `.agents/skills/`에 복사합니다.
- 복사한 뒤 Codex(데스크탑앱이면 앱 전체)를 다시 시작합니다. `/skills`로 목록을 확인하고, `$matchum`으로 직접 부를 수 있습니다.

### (선택) 해설서 참고 자료 추가하기

배포본에는 문장 부호 규정 전문과 핵심 점검표만 들어 있습니다. 국립국어원 해설서 본문은 저작권 때문에 넣지 않았습니다([NOTICE.md](NOTICE.md) 참고). 해설서를 추가하면 점검표에 없는 세부 규정까지 조항과 쪽수를 근거로 검수합니다.

1. 국립국어원 누리집(https://korean.go.kr)에서 다음 두 PDF를 내려받습니다.
   - 『‘한글 맞춤법’, ‘표준어 규정’ 해설』(2018)
   - 『문장 부호 해설』(2014)
2. 참고 자료를 만듭니다.

   ```bash
   pip install pypdf
   python3 scripts/build_references.py \
     --spelling "한글 맞춤법 표준어 규정 해설.pdf" \
     --punctuation "문장 부호 해설.pdf"
   ```

   - 기본값으로는 저장소 안의 스킬 폴더에 `references/local/`이 생깁니다.
   - 이미 설치한 스킬에 바로 넣으려면 `--skill-dir`로 설치한 폴더를 지정합니다. 예: Claude Code는 `--skill-dir ~/.claude/skills/matchum`, Codex는 `--skill-dir ~/.codex/skills/matchum`(`~/.agents/skills/`에 복사했다면 `--skill-dir ~/.agents/skills/matchum`).
3. claude.ai에서 쓰려면 `python3 scripts/package_skill.py`로 `.skill` 파일을 다시 만들어 올립니다.

`references/local/`은 `.gitignore`에 들어 있어 커밋되지 않습니다. 이 파일들은 개인적으로만 써 주세요.

## 사용 예시

- "이 보고서 맞춤법이랑 띄어쓰기 검수해 줘"
- "matchum 기준으로 공지 메일 써 줘"
- "첨부한 문서 문장 부호만 봐 줘"
- "고친 글만 줘"(수정 내역 없이 교정문만 받기)

요청 내용이 스킬 설명과 맞으면 Claude나 Codex가 스킬을 자동으로 불러옵니다. 반드시 적용하려면 스킬 이름을 직접 언급하세요(Codex에서는 `$matchum`).

## 어떻게 동작하나

검수는 두 단계로 합니다.

1. **점검 스크립트**: 셸을 쓸 수 있으면 `scripts/check.py`가 형태로 찾을 수 있는 오류 후보를 먼저 찾습니다. 날짜 형식, 쌍점·물결표 띄어쓰기, 자주 틀리는 낱말, 사이시옷, 보조 용언, 의존 명사 같은 것들입니다. 표준 라이브러리만 쓰고, 로컬 파일만 읽으며, 네트워크를 쓰지 않습니다.

   ```bash
   python3 plugins/matchum/skills/matchum/scripts/check.py 글.md          # 사람이 읽는 출력
   python3 plugins/matchum/skills/matchum/scripts/check.py 글.md --json   # JSON 출력
   ```

   후보에는 등급이 붙습니다. **높음**은 거의 확실한 오류, **확인**은 문맥을 보고 판단할 후보, **통일**은 같은 문서 안의 혼용 후보입니다.
2. **지침에 따른 판단**: 에이전트가 `SKILL.md`의 작업 흐름과 핵심 점검표에 따라 스크립트 후보를 확인하고, 스크립트가 못 보는 것(뜻에 따른 구별, 문맥, 인용문)을 직접 봅니다. 결과는 "교정 결과 → 수정 내역 → 확인이 필요한 항목" 세 절로 냅니다.

수정 내역의 **구분**은 세 가지입니다.

| 구분 | 뜻 |
|---|---|
| 오류 | 규범 위반. 고쳐야 합니다. |
| 통일 | 원칙과 허용 표기가 한 문서에 섞인 것. 더 많이 쓴 쪽으로 맞춥니다. |
| 권장 | 규범 위반은 아닌 문체 제안. 원할 때만 반영합니다. |

**근거**는 "한글 맞춤법 제○항", "표준어 규정 제○항", "문장 부호 ○.(○)"처럼 적습니다. 조항이 따로 없는 것은 『표준국어대사전』, 외래어 표기법처럼 실제 근거를 적습니다.

## gongmoon과 함께 쓰기

[gongmoon](https://github.com/mimirlog/gongmoon)은 공문서 형식과 공공언어 표현(쉬운 말, 번역 투)을 보는 자매 스킬입니다. 두 스킬을 함께 설치하면 gongmoon이 matchum의 점검표와 점검 스크립트를 함께 써서 두 결과를 하나의 수정 내역 표로 합칩니다. 공문서 형식이 부딪치면(예: `붙임` 뒤 쌍점) gongmoon을 따릅니다.

두 스킬이 지키는 연동 약속(표 형식, JSON 필드, 절 제목)은 [docs/matchum-gongmoon-contract.md](docs/matchum-gongmoon-contract.md)에 있고, `tests/test_contract.py`가 이를 검사합니다.

## 한계와 FAQ

- **사전을 대신하지 않습니다.** 합성어 여부처럼 사전을 봐야 하는 것은 추측하지 않고 "확인이 필요한 항목"에 적습니다. 웹 검색을 쓸 수 있으면 『표준국어대사전』을 찾아봅니다.
- **스크립트는 후보만 냅니다.** 정규식으로 형태만 보므로 문맥 판단은 에이전트가 합니다. "확인" 등급 후보는 맞는 표기일 수 있습니다.
- **해설서 본문은 들어 있지 않습니다.** 배포본은 규정 전문과 요약 점검표만 담습니다. 더 깊이 검수하려면 [해설서 참고 자료](#선택-해설서-참고-자료-추가하기)를 직접 만드세요.
- **공문서 서식은 보지 않습니다.** 기안문의 항목 기호나 끝 표시 같은 공문서 형식은 gongmoon이 맡습니다.
- **Q. 허용 표기도 고치나요?** 아니요. `먹어보다`처럼 규정이 허용한 표기는 오류로 보지 않습니다. 한 문서 안에서 원칙과 허용이 섞였을 때만 "통일"로 맞춥니다.
- **Q. 인용문 안의 오류는요?** 남의 말을 옮긴 것이라 고치지 않고 "확인이 필요한 항목"에 알립니다.

## 기여

잘못 고친 곳이나 놓친 오류는 [이슈](https://github.com/mimirlog/matchum/issues)의 "교정 오류 신고" 양식으로 알려 주세요. 코드와 점검표를 고치는 방법, 테스트, 예문 규칙은 [CONTRIBUTING.md](CONTRIBUTING.md)에 있습니다. 보안 문제는 [SECURITY.md](SECURITY.md)를 보세요.

## 라이선스

- 저장소 작성자가 쓴 코드와 문서: [MIT](LICENSE)
- 문장 부호 규정 전문과 참고한 해설서: [NOTICE.md](NOTICE.md)

이 저장소는 국립국어원이나 문화체육관광부와 관계가 없는 개인 프로젝트입니다.
