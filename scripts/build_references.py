#!/usr/bin/env python3
"""국립국어원 해설 PDF에서 스킬용 참고 자료(references/local/*.md)를 만든다.

해설서 본문은 저작권 문제로 저장소에 넣지 않았다. 국립국어원 누리집에서
PDF를 직접 내려받은 뒤 이 스크립트로 각자 만들어 쓴다.

필요한 PDF
  1. 『‘한글 맞춤법’, ‘표준어 규정’ 해설』(국립국어원, 2018)
  2. 『문장 부호 해설』(국립국어원, 2014)

사용법
  pip install pypdf
  python scripts/build_references.py --spelling <1번 PDF> --punctuation <2번 PDF>

결과 파일은 기본적으로 저장소 안의 스킬 폴더 아래 references/local/에 생긴다. 이 폴더는 .gitignore에 들어 있어 커밋되지 않는다.
이미 설치한 스킬 폴더에 바로 넣으려면 --skill-dir 옵션으로 그 폴더를 지정한다.
  예: --skill-dir ~/.claude/skills/matchum (Claude Code)
      --skill-dir ~/.agents/skills/matchum (Codex)
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SKILL_DIR = ROOT / "plugins/matchum/skills/matchum"
OUT = DEFAULT_SKILL_DIR / "references/local"

# 쪽머리, 쪽 번호처럼 본문이 아닌 줄
NOISE = re.compile(
    r"^\s*("
    r"‘한글 맞춤법’, ‘표준어 규정’ 해\s*설"
    r"|Ⅰ\.\s*‘한글 맞춤법’ 해설"
    r"|Ⅱ\.\s*‘표준어 규정’ 해설"
    r"|\d{1,3}"
    r"|\d+\s+문장 부호 해설"
    r"|｜문장 부호｜.*\d+"
    r")\s*$"
)
# PDF 글꼴의 사용자 정의 영역 글자를 일반 부호로 바꾼다.
GLYPHS = {"\U000F00DA": "예)", "\U000F0854": "『", "\U000F0855": "』"}


def read_pages(path: Path) -> list[str]:
    try:
        from pypdf import PdfReader  # --help는 pypdf 없이도 보이도록 여기서 불러온다
    except ImportError:
        sys.exit("pypdf가 필요합니다: pip install pypdf")
    return [(page.extract_text() or "") for page in PdfReader(str(path)).pages]


def clean(text: str) -> str:
    for src, dst in GLYPHS.items():
        text = text.replace(src, dst)
    return "\n".join(line for line in text.splitlines() if not NOISE.match(line))


def find_page(pages: list[str], marker: str, start: int = 13) -> int:
    """start쪽 이후에서 공백을 무시하고 marker가 처음 나오는 쪽(1부터)을 찾는다.

    앞쪽 차례(목차)에 같은 문구가 있으므로 본문이 시작되는 쪽부터 찾는다.
    """
    for number, text in enumerate(pages, start=1):
        if number >= start and marker in text.replace(" ", ""):
            return number
    raise SystemExit(f"'{marker}'를 찾지 못했습니다. PDF 판이 다른지 확인하세요.")


def write(name: str, title: str, source: str, pages: list[str], first: int, last: int) -> None:
    parts = [
        f"# {title}\n",
        f"> 출처: {source}. `[p.N]`은 원본 PDF 쪽 번호. "
        "PDF에서 텍스트로 추출한 것이며 줄바꿈은 원본 그대로다.\n",
    ]
    for number in range(first, last + 1):
        parts.append(f"\n[p.{number}]\n{clean(pages[number - 1])}")
    (OUT / name).write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"  {name}: p.{first}~{last}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--spelling", type=Path, help="『‘한글 맞춤법’, ‘표준어 규정’ 해설』 PDF")
    parser.add_argument("--punctuation", type=Path, help="『문장 부호 해설』 PDF")
    parser.add_argument("--skill-dir", type=Path, default=DEFAULT_SKILL_DIR,
                        help="SKILL.md가 있는 스킬 폴더(기본값: 저장소 안의 스킬 폴더)")
    args = parser.parse_args()
    if not (args.spelling or args.punctuation):
        parser.error("--spelling, --punctuation 중 하나 이상을 지정하세요.")

    global OUT
    skill_dir = args.skill_dir.expanduser().resolve()
    if not (skill_dir / "SKILL.md").exists():
        parser.error(f"{skill_dir}에 SKILL.md가 없습니다. 스킬 폴더를 지정하세요.")
    OUT = skill_dir / "references/local"
    OUT.mkdir(parents=True, exist_ok=True)

    if args.spelling:
        source = "국립국어원 『‘한글 맞춤법’, ‘표준어 규정’ 해설』(2018)"
        pages = read_pages(args.spelling)
        spacing = find_page(pages, "띄어쓰기제5장")
        misc = find_page(pages, "그밖의것제6장")
        standard = find_page(pages, "표준어사정원칙\n제1부")
        pronunciation = find_page(pages, "표준발음법\n제2부")
        print("한글 맞춤법·표준어 규정 해설:")
        write("spelling.md", "한글 맞춤법 제1~4장 해설", source, pages, 13, spacing - 1)
        write("spacing.md", "한글 맞춤법 제5장 띄어쓰기 해설", source, pages, spacing, misc - 1)
        write("spelling-misc.md", "한글 맞춤법 제6장 그 밖의 것 해설", source, pages, misc, standard - 1)
        write("standard-language.md", "표준어 규정 제1부 표준어 사정 원칙 해설", source, pages, standard, pronunciation - 1)
        write("pronunciation.md", "표준어 규정 제2부 표준 발음법 해설", source, pages, pronunciation, len(pages) - 2)

    if args.punctuation:
        source = "국립국어원 『문장 부호 해설』(2014)"
        pages = read_pages(args.punctuation)
        body_end = find_page(pages, "｢문장부호｣전문") - 1
        print("문장 부호 해설:")
        write("punctuation.md", "문장 부호 해설", source, pages, 9, body_end)

    print(f"완료: {OUT}")


if __name__ == "__main__":
    main()
