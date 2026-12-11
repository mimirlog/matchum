# 기여 안내

matchum에 관심을 가져 주셔서 고맙습니다. 잘못 고친 곳이나 놓친 오류를 알려 주시는 것만으로도 큰 도움이 됩니다.

## 이슈로 알리기

- **교정 오류 신고**: 스킬이 맞는 표기를 고쳤거나 틀린 표기를 놓쳤을 때. 원문 조각, 기대한 결과, 실제 결과, 사용 환경을 적어 주세요. 개인정보와 회사 내부 정보는 지우고 문제가 되는 조각만 붙여 주세요.
- **버그 신고**: 설치, 스크립트 실행, 패키징 문제.
- **기능 제안**: 새 점검 항목. 근거 조항과 직접 지은 예문을 함께 적어 주세요.
- 보안 문제는 공개 이슈 대신 [SECURITY.md](SECURITY.md)의 방법으로 알려 주세요.

## 개발 환경

Python 3.9 이상만 있으면 됩니다. 점검 스크립트와 테스트는 표준 라이브러리만 씁니다. (`scripts/build_references.py`만 `pypdf`가 필요합니다.)

```bash
git clone https://github.com/mimirlog/matchum.git
cd matchum
python3 -m unittest discover -s tests          # 전체 테스트
python3 -m unittest tests.test_contract        # 연동 약속 테스트만
python3 plugins/matchum/skills/matchum/scripts/check.py 글.md   # 점검 스크립트 직접 실행
```

CI는 push와 풀 리퀘스트마다 Python 3.9, 3.11, 3.13에서 같은 테스트를 돌립니다.

## 저장소 구조

```
.claude-plugin/marketplace.json        Claude Code 마켓플레이스 정의
plugins/matchum/
  .claude-plugin/plugin.json           플러그인 정보
  skills/matchum/
    SKILL.md                           스킬 본체(작업 흐름, 핵심 점검표)
    references/punctuation-rules.md    문장 부호 규정 전문
    references/local/                  (선택) 해설서에서 만든 참고 자료, 커밋하지 않음
    scripts/check.py                   기계적 점검 스크립트
scripts/
  build_references.py                  해설서 PDF → references/local/
  package_skill.py                     claude.ai용 .skill 파일 만들기
tests/
  test_check.py                        check.py 회귀 테스트
  test_contract.py                     gongmoon 연동 약속 테스트
  fixtures/                            스킬 전체를 사람이 평가할 때 쓰는 시험 문서와 정답표
docs/
  matchum-gongmoon-contract.md         gongmoon과의 연동 약속
```

## 점검표와 스크립트를 고칠 때

- **근거를 적습니다.** 점검표 항목이나 `check.py` 규칙에는 근거 조항(한글 맞춤법 제○항, 표준어 규정 제○항, 문장 부호 ○.(○))을 함께 적습니다. 조항이 없으면 『표준국어대사전』, 외래어 표기법처럼 실제 근거를 적습니다.
- **잡을 것과 잡으면 안 되는 것을 함께 넣습니다.** `check.py` 규칙을 더하거나 고치면 `tests/test_check.py`에 잡아야 할 예(`MustCatch` 등)와 잡으면 안 되는 예(`MustNotFlag`, 각 클래스의 `CLEAN`)를 함께 넣습니다. 맞는 표기를 "높음"으로 잡는 오탐은 놓침보다 나쁩니다. 확신이 낮으면 "확인" 등급으로 둡니다.
- **SKILL.md에 틀린 예로 든 낱말은 스크립트가 잡아야 합니다.** 점검표에 `` `틀린 표기` × ``나 `` `틀린 표기`→`바른 표기` `` 꼴로 예를 더하면 `test_skill_md_wrong_forms`가 스크립트가 그것을 잡는지 검사합니다.
- **허용 표기는 오류가 아닙니다.** 규정이 허용한 표기(보조 용언 붙여 쓰기 등)를 오류로 잡는 규칙은 넣지 않습니다.

## 예문 규칙

- 테스트와 문서의 예문은 **직접 지은 것만** 씁니다.
- 국립국어원 해설서, 책, 기사 등 저작권이 있는 글의 문장은 옮기지 않습니다. 조항 번호와 낱말 하나 정도의 용례만 씁니다([NOTICE.md](NOTICE.md) 참고).
- 실제 업무 문서, 공문, 메일을 예문으로 쓰지 않습니다. 이름, 연락처, 기관 내부 정보가 들어가지 않게 합니다.
- `references/local/`(해설서에서 만든 파일)은 커밋하지 않습니다. `.gitignore`에 들어 있습니다.

## 연동 약속을 바꿀 때

자매 스킬 [gongmoon](https://github.com/mimirlog/gongmoon)은 matchum의 다음 항목에 기댑니다. 자세한 내용은 [docs/matchum-gongmoon-contract.md](docs/matchum-gongmoon-contract.md)에 있습니다.

- `SKILL.md`의 `## 핵심 점검표` 절 제목, 출력 세 절(`## 교정 결과`, `## 수정 내역`, `## 확인이 필요한 항목`)과 그 순서
- 수정 내역 표 머리 `| # | 원문 | 수정 | 구분 | 근거 |`와 구분 값(오류/통일/권장)
- `scripts/check.py`의 위치, `--json` 출력의 필드 7개와 등급 3종(높음/확인/통일), 종료 코드 0, `뜻 구별어` kind 값

이 항목을 바꾸는 변경은 다음 순서로 합니다.

1. 이슈에 바꾸려는 내용과 이유를 적고 관리자의 승인을 받습니다.
2. 약속 문서를 먼저 고칩니다(버전을 올리고 변경 이력을 적습니다).
3. matchum과 gongmoon 두 저장소에 함께 반영합니다. 한쪽만 바뀐 상태로 릴리스하지 않습니다.
4. `tests/test_contract.py`가 새 약속에 맞게 통과하는지 확인합니다. 이 테스트를 고쳐서 통과시키는 것은 약속 문서가 바뀐 뒤에만 합니다.

필드를 **추가**하는 것은 허용되지만, 필드 삭제·이름 변경, 새 등급 추가, 절 제목 변경은 위 절차가 필요합니다.

## 풀 리퀘스트

- 테스트가 통과해야 합니다.
- `CHANGELOG.md`의 맨 위 버전 항목에 변경 내용을 적습니다.
- 풀 리퀘스트 양식의 체크 목록(테스트, 예문, CHANGELOG, 연동 약속 영향)을 채워 주세요.

## 릴리스

`v1.2.3` 꼴의 태그를 push하면 `release.yml`이 테스트를 돌린 뒤 `python3 scripts/package_skill.py --no-local`로 `matchum.skill`을 만들어 GitHub Release에 첨부합니다. 버전은 [유의적 버전](https://semver.org/lang/ko/)을 따르고, `plugin.json`과 `marketplace.json`의 버전을 함께 올립니다.
