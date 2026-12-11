# 보안 정책

## 취약점 신고

보안 문제는 공개 이슈에 올리지 말고 GitHub의 비공개 취약점 신고로 알려 주세요.

1. 저장소의 **Security** 탭으로 갑니다.
2. **Report a vulnerability**를 눌러 내용을 적습니다. ([바로 가기](https://github.com/mimirlog/matchum/security/advisories/new))

재현 방법, 영향을 받는 파일과 버전, 가능하면 고치는 방안을 함께 적어 주세요. 확인되면 고친 버전을 릴리스하고 신고자와 함께 공개 범위를 정합니다.

## 지원 버전

가장 최근 릴리스만 보안 수정을 받습니다.

## 이 스킬이 하는 일의 범위

이 스킬은 에이전트가 셸에서 스크립트를 실행하게 하므로, 스크립트가 하는 일을 밝혀 둡니다.

- `plugins/matchum/skills/matchum/scripts/check.py`
  - 명령줄에 준 파일 하나(또는 표준 입력)를 읽기만 합니다. 파일을 쓰거나 지우지 않습니다.
  - Python 표준 라이브러리(`argparse`, `json`, `re`, `sys`, `dataclasses`)만 씁니다.
  - 네트워크에 접속하지 않고, 다른 프로그램을 실행하지 않습니다.
- `scripts/build_references.py`: 사용자가 준 로컬 PDF를 읽어 스킬 폴더의 `references/local/`에 마크다운 파일을 씁니다. 외부 패키지 `pypdf`를 씁니다. 네트워크에 접속하지 않습니다.
- `scripts/package_skill.py`: 스킬 폴더를 묶어 `dist/matchum.skill`(zip)을 씁니다. 네트워크에 접속하지 않습니다.

스킬 지침(`SKILL.md`)은 웹 검색을 쓸 수 있을 때 국립국어원 누리집과 『표준국어대사전』을 찾아보라고 안내합니다. 이 검색은 에이전트 호스트(Claude, Codex)의 도구와 권한 설정을 따르며, 저장소의 스크립트가 하지 않습니다.
