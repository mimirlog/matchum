"""matchum ↔ gongmoon 연동 약속 테스트(docs/matchum-gongmoon-contract.md §4.1).

gongmoon이 기대는 matchum의 제공 인터페이스가 그대로인지 확인한다.
여기서 실패하면 기능 버그가 아니라 약속 위반이다. 테스트를 고치지 말고 유지 관리자와 먼저 정한다.

실행: 저장소 루트에서 `python3 -m unittest tests.test_contract`
"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "plugins/matchum/skills/matchum"
SKILL_MD = SKILL_DIR / "SKILL.md"
CHECK_PY = SKILL_DIR / "scripts/check.py"
FIXTURES = sorted(p for p in (ROOT / "tests/fixtures").glob("review-*.md") if not p.name.endswith(".key.md"))

VIOLATION = "연동 약속 위반 — 유지 관리자 승인 없이 바꾸지 말 것"
FIELDS = {"line": int, "level": str, "kind": str, "found": str, "suggest": str, "basis": str, "in_quote": bool}
LEVELS = {"높음", "확인", "통일"}


def msg(section: str, detail: str) -> str:
    return f"{VIOLATION} (docs/matchum-gongmoon-contract.md {section}): {detail}"


def short(item, size: int = 120) -> str:
    """실패 메시지에 넣을 원소 요약(길면 자름)."""
    text = json.dumps(item, ensure_ascii=False)
    return text if len(text) <= size else text[:size] + "…"


class ContractCase(unittest.TestCase):
    # 기본 메시지(SKILL.md 줄 목록 전체 등)를 붙이지 않고 약속 위반 메시지만 보인다
    longMessage = False
    maxDiff = 0


def run_check(*args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(CHECK_PY), *args], input=stdin,
                          capture_output=True, text=True, encoding="utf-8")


class Location(ContractCase):
    """§2.1 위치"""

    def test_paths(self):
        self.assertEqual(SKILL_DIR.name, "matchum", msg("§2.1", "스킬 폴더 이름은 matchum"))
        self.assertTrue(SKILL_MD.is_file(), msg("§2.1", "matchum/SKILL.md가 없음"))
        self.assertTrue(CHECK_PY.is_file(), msg("§2.1", "matchum/scripts/check.py가 없음"))


class SkillMarkdown(ContractCase):
    """§2.2 SKILL.md"""

    @classmethod
    def setUpClass(cls):
        cls.lines = SKILL_MD.read_text(encoding="utf-8").splitlines()

    def test_checklist_heading(self):
        self.assertIn("## 핵심 점검표", self.lines, msg("§2.2", "'## 핵심 점검표' 절 제목이 없음"))

    def test_output_sections_in_order(self):
        heads = ["## 교정 결과", "## 수정 내역", "## 확인이 필요한 항목"]
        for h in heads:
            self.assertIn(h, self.lines, msg("§2.2", f"출력 절 제목 {h!r}이 없음"))
        pos = [self.lines.index(h) for h in heads]
        self.assertEqual(pos, sorted(pos), msg("§2.2", "출력 세 절의 순서가 교정 결과 → 수정 내역 → 확인이 필요한 항목이 아님"))

    def test_table_header(self):
        self.assertIn("| # | 원문 | 수정 | 구분 | 근거 |", self.lines, msg("§2.2", "수정 내역 표 머리 줄이 바뀜"))


class CheckJson(ContractCase):
    """§2.3 check.py CLI"""

    def assert_contract_output(self, proc: subprocess.CompletedProcess, label: str) -> list:
        self.assertEqual(proc.returncode, 0, msg("§2.3", f"{label}: 종료 코드가 0이 아님({proc.returncode}) {proc.stderr.strip().splitlines()[-1:]}"))
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError as e:
            self.fail(msg("§2.3", f"{label}: --json 출력이 JSON이 아님({e})"))
        self.assertIsInstance(data, list, msg("§2.3", f"{label}: --json 출력이 배열이 아님"))
        for n, item in enumerate(data):
            for field, typ in FIELDS.items():
                self.assertIn(field, item, msg("§2.3", f"{label} #{n}: 필드 {field!r}가 없음 — {short(item)}"))
                value = item[field]
                ok = isinstance(value, typ) and not (typ is int and isinstance(value, bool))
                self.assertTrue(ok, msg("§2.3", f"{label} #{n}: {field!r}의 형이 {typ.__name__}가 아님 — {short(item)}"))
            self.assertIn(item["level"], LEVELS, msg("§2.3", f"{label} #{n}: level {item['level']!r}은 약속 밖 값"))
        return data

    def test_fixtures(self):
        self.assertTrue(FIXTURES, "fixture가 없음")
        total = 0
        for path in FIXTURES:
            with self.subTest(fixture=path.name):
                proc = run_check(str(path), "--json")
                try:
                    total += len(json.loads(proc.stdout))
                except json.JSONDecodeError:
                    pass  # 형식 문제는 아래 검사가 알린다
                self.assert_contract_output(proc, path.name)
        self.assertGreater(total, 0, "fixture에서 후보가 하나도 나오지 않아 필드 검사가 비어 있음(약속 위반이 아니라 fixture 문제)")

    def test_stdin(self):
        self.assert_contract_output(run_check("-", "--json", stdin="몇일 뒤 2026.12.7 회의\n"), "표준 입력")

    def test_exit_code_zero_with_findings(self):
        proc = run_check("-", stdin="몇일 뒤 갯수를 셌다.\n")
        self.assertEqual(proc.returncode, 0, msg("§2.3, §5-3", f"후보가 있어도 종료 코드는 0이어야 함(받은 값 {proc.returncode}) {proc.stderr.strip().splitlines()[-1:]}"))

    def test_meaning_pair_kind(self):
        data = self.assert_contract_output(run_check("-", "--json", stdin="예산안 결제를 올렸다.\n"), "뜻 구별어 입력")
        kinds = {item["kind"] for item in data}
        self.assertIn("뜻 구별어", kinds, msg("§2.3, §5-2", f"kind 값 '뜻 구별어'가 나오지 않음(나온 값: {sorted(kinds)})"))


if __name__ == "__main__":
    unittest.main()
