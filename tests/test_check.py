"""check.py 회귀 테스트. 저장소 루트에서 `python3 -m unittest discover tests`로 실행한다."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/matchum/skills/matchum/scripts"))

from check import check  # noqa: E402


def found(text: str, level: str | None = None) -> set[str]:
    """찾은 후보의 원문 조각 집합(인용문 안 후보 제외)."""
    return {f.found for f in check(text) if not f.in_quote and (level is None or f.level == level)}


class MustCatch(unittest.TestCase):
    """틀린 표기는 반드시 후보로 나와야 한다: (글, 나와야 할 원문 조각, 등급)."""

    CASES = [
        # 문장 부호
        ("회의는 2026.12.7 에 열렸다.", "2026.12.7", "높음"),
        ("기간은 9월 15일 ~ 9월 25일이다.", "15일 ~ 9월", "높음"),
        ("시작은 10 : 20이다.", "10 : 20", "높음"),
        ("일시 : 12월 7일", "일시 :", "높음"),
        ("수정 · 보완했다.", "정 · 보", "높음"),
        ("광주, 대구, ……", ", ……", "높음"),
        ("「표준국어대사전」을 찾았다.", "「표준국어대사전」", "확인"),
        ("『개인정보 보호법』 제15조", "『개인정보 보호법』", "확인"),
        ('고객이 "늦었네요"고 말했다.', '"고', "확인"),
        # 자주 틀리는 표기
        ("몇일 뒤에 보자.", "몇일", "높음"),
        ("이번주 회의", "이번주", "높음"),
        ("갯수를 셌다.", "갯수", "높음"),
        ("최대값을 구했다.", "최대값", "높음"),
        ("윗층으로 갔다.", "윗층", "높음"),
        ("진행이 됬다.", "됬", "높음"),
        ("그렇게 하면 되요.", "되요", "높음"),
        ("처리가 안되서 늦었다.", "안되서", "높음"),
        ("연락 드릴께요.", "릴께", "높음"),
        ("금새 끝났다.", "금새", "높음"),
        ("그리고 나서 보냈다.", "그리고 나서", "높음"),
        ("메세지를 보냈다.", "메세지", "높음"),
        ("합격율이 올랐다.", "합격율", "높음"),
        ("비률이 낮다.", "비률", "높음"),
        # 띄어쓰기
        ("검토해보고 알려 주세요.", "검토해보", "높음"),
        ("결과를 공유해드리겠습니다.", "공유해드리", "높음"),
        ("할수 있다.", "할수", "확인"),
        ("담당자는 박지성 입니다.", "박지성 입니다", "높음"),
        ("이것은 중요한 것 입니다.", "것 입니다", "높음"),
        ("김민지팀장에게 보고했다.", "김민지팀장", "확인"),
        ("홍길동씨가 왔다.", "홍길동씨", "확인"),
        ("회의가 진행 됬습니다.", "진행 됬습니다", "확인"),
        ("일정이 확정 되었다.", "확정 되었다", "확인"),
        ("그건 안되면 곤란하다.", "안되", "확인"),
    ]

    def test_cases(self):
        for text, piece, level in self.CASES:
            with self.subTest(text=text):
                self.assertIn(piece, found(text, level), f"{text!r}에서 {piece!r}({level})를 찾지 못함")


class MustNotFlag(unittest.TestCase):
    """바른 표기는 '높음'으로 잡으면 안 된다. 허용 표기·한 단어로 굳은 말·인용·코드 포함."""

    CLEAN = [
        "이번 주 회의는 2026. 12. 7.(월)에 열렸습니다.",
        "김민지 팀장입니다. 그것은 제 일입니다.",
        "구해본다, 나가버렸다, 찾아보다, 알아보다, 돌려주다처럼 붙여 써도 됩니다.",
        "사흘 만에 끝났다. 너뿐이다. 법대로 하자. 갈지 모르겠다.",
        "비가 오는데 우산이 없다. 확인한바 문제가 없었다.",
        "수정·보완, 10:20, 3:1, 1,000원/개.",
        '그는 "이건 안 돼요."라고 말했다.',
        "「개인정보 보호법」 제15조와 『표준국어대사전』을 참고했다.",
        "`python check.py 할수있다.md`를 실행한다.",
        "할 수 있다. 있을 수밖에 없다. 수많은 사람.",
        "되돌리다, 되묻다, 되새기다. 시대가 바뀌었다.",
        "사업이 잘 안되면 다시 생각한다.",
        "비율, 이율, 백분율, 실패율, 성공률, 합격률, 출석률.",
        "검토해 보고 연락해 주세요. 정리해 드립니다.",
        "기간은 2026. 5.~10.이다.",
    ]

    def test_clean(self):
        for text in self.CLEAN:
            with self.subTest(text=text):
                self.assertEqual(found(text, "높음"), set(), f"{text!r}에서 오탐")

    def test_clean_no_candidates_at_all(self):
        # '확인' 후보도 나오지 않아야 하는 글
        for text in self.CLEAN[:4] + self.CLEAN[5:11] + self.CLEAN[12:]:
            with self.subTest(text=text):
                self.assertEqual(found(text), set(), f"{text!r}에서 오탐")


class Saisios(unittest.TestCase):
    """사이시옷(한글 맞춤법 제30항): 낱말 목록은 높음, '값'·'빛' 일반 규칙은 확인."""

    CATCH = [
        ("장마비가 내렸다.", "장마비", "높음"),
        ("등교길에 만났다.", "등교길", "높음"),
        ("만두국을 먹었다.", "만두국", "높음"),
        ("전세집을 구했다.", "전세집", "높음"),
        ("보라빛 하늘이었다.", "보라빛", "높음"),
        ("초기값을 바꾼다.", "초기값", "높음"),
        ("결과값이 다르다.", "결과값", "높음"),
        ("나무잎이 떨어졌다.", "나무잎", "높음"),
        ("아래집에 산다.", "아래집", "높음"),
        ("사과값이 올랐다.", "사과값", "확인"),
        ("오이값이 내렸다.", "오이값", "확인"),
        ("가지빛 옷을 입었다.", "가지빛", "확인"),
    ]

    # '확인' 후보도 나오면 안 되는 글
    CLEAN = [
        "최댓값, 최솟값, 사괏값, 장맛비, 등굣길, 만둣국, 전셋집, 보랏빛, 햇빛, 나뭇잎.",  # 이미 바른 표기
        "데이터값, 센서값, 커피값, 키값, 해시값, 아파트값, 오렌지빛, 핑크빛.",  # 외래어 앞말
        "전세방, 제사상, 개최국, 참가국, 외국, 사진집, 편집, 수집, 준비, 회비.",  # 한자어끼리, 한자 형태소
        "아래층, 위쪽, 뒤편, 뒤뜰.",  # 뒷말이 된소리·거센소리
        "기본값, 평균값, 입력값, 집값, 땅값, 불빛, 달빛, 눈빛.",  # 앞말에 받침
        "상위집단, 이후날짜, 어느값을 고를지, 뒤문제.",  # 낱말 경계
    ]

    def test_catch(self):
        for text, piece, level in self.CATCH:
            with self.subTest(text=text):
                self.assertIn(piece, found(text, level), f"{text!r}에서 {piece!r}({level})를 찾지 못함")

    def test_suggestion(self):
        fs = {f.found: f.suggest for f in check("사과값과 장마비, 가지빛")}
        self.assertEqual(fs["사과값"], "사괏값")
        self.assertEqual(fs["장마비"], "장맛비")
        self.assertEqual(fs["가지빛"], "가짓빛")

    def test_no_double_report(self):
        # 낱말 목록에 있는 말은 일반 규칙으로 한 번 더 알리지 않는다
        kinds = [f.kind for f in check("최대값과 초기값")]
        self.assertNotIn("사이시옷(일반 규칙)", kinds)

    def test_clean(self):
        for text in self.CLEAN:
            with self.subTest(text=text):
                self.assertEqual(found(text), set(), f"{text!r}에서 오탐")


class MeaningPairs(unittest.TestCase):
    """뜻에 따라 구별하는 말: 위치만 '확인'으로 알리고, 낱말마다 문서에서 한 번만 낸다."""

    def pairs(self, text):
        return [f for f in check(text) if f.kind == "뜻 구별어"]

    def test_catch(self):
        for text, piece in [("법인카드로 결재했다.", "결재"), ("능력 개발에 힘쓴다.", "개발"),
                            ("반듯이 누웠다.", "반듯이"), ("감사인으로써 의견을 냈다.", "로써"),
                            ("계약을 경신했다.", "경신"), ("과녁을 맞췄다.", "맞췄"), ("편지를 부쳤다.", "부쳤")]:
            with self.subTest(text=text):
                fs = self.pairs(text)
                self.assertTrue(fs and all(f.level == "확인" for f in fs))
                self.assertIn(piece, {f.found for f in fs})

    def test_once_per_word(self):
        fs = self.pairs("결재를 올렸다.\n결재가 났다.\n다시 결재했다.\n대금을 결제했다.")
        self.assertEqual(sorted(f.found for f in fs), ["결재", "결제"])
        first = next(f for f in fs if f.found == "결재")
        self.assertEqual(first.line, 1)
        self.assertIn("3곳", first.suggest)

    def test_outside_quote_preferred(self):
        fs = self.pairs('그는 "결재 바랍니다"라고 했다.\n오늘 결재했다.')
        self.assertEqual([(f.line, f.in_quote) for f in fs], [(2, False)])

    def test_not_flagged(self):
        # 짝과 무관한 말 안의 같은 글자
        for text in ("대부분 끝났다.", "사단법인 설립", "맞춤법을 지킨다.", "도로서비스 개선",
                     "하늘이 맑다.", "존재고 뭐고", "부친께서 오셨다.", "저리 가라.", "절이 있다.", "부치료"):
            with self.subTest(text=text):
                self.assertEqual(self.pairs(text), [])


class AuxMixingScope(unittest.TestCase):
    """보조 용언 혼용은 붙여 쓰기가 허용되는 것끼리만 센다(SKILL.md '통일의 범위', 약속 §5-6)."""

    def mixing(self, text):
        return [f for f in check(text) if f.kind == "보조 용언 혼용"]

    def test_mandatory_spacing_not_counted(self):
        # 반드시 띄어 쓰는 '-하여 주시기', '-해 주다', '-되어 버리다'만 띄어 썼고 허용 표기는 붙여 씀 → 혼용 아님
        for text in ("서류를 검토하여 주시기 바랍니다. 일정을 정리해 주세요. 변경 사항을 알려드립니다.",
                     "자료를 제출하여 주십시오. 결과를 공유해 드립니다. 결과는 따로 적어두었습니다.",
                     "계획이 취소되어 버렸다. 다시 연락하여 주세요. 회의록은 받아두었다."):
            with self.subTest(text=text):
                self.assertEqual(self.mixing(text), [])

    def test_noun_with_josa_not_counted(self):
        # '단어와 주어'처럼 조사 '와' 뒤의 낱말은 보조 용언이 아니다
        self.assertEqual(self.mixing("서술어와 주어를 맞춘다. 내용을 알려드립니다. 파일을 넣어두었다."), [])

    def test_real_mixing_still_caught(self):
        text = "메모를 적어 두고, 사진을 찍어 두고, 파일을 받아두었다. 서류는 검토하여 주시기 바랍니다."
        fs = self.mixing(text)
        self.assertEqual([f.found for f in fs], ["받아두"])

    def test_hayeo_joined_is_error(self):
        self.assertIn("검토하여주", found("서류를 검토하여주시기 바랍니다.", "높음"))


class ChecklistExamples(unittest.TestCase):
    """SKILL.md 점검표에 예로 든 틀린 표기와 평가에서 놓친 유형은 스크립트가 잡는다."""

    CATCH = [
        ("계획이 오늘 안에 결정되야 한다.", "되야"),
        ("서류가 접수되서 다행이다.", "되서"),
        ("기한을 넘겨서 안돼서 다시 냈다.", "안돼"),
        ("그 방법은 안되.", "안되"),
        ("현재 처리 상태: 안됨", "안됨"),
        ("오류가 수정 됐지만 다시 봐야 한다.", "수정 됐지만"),
        ("문제가 해결 되지만 늦다.", "해결 되지만"),
        ("모든 항목을 일일히 확인했다.", "일일히"),
        ("틈틈히 공부했다.", "틈틈히"),
        ("이번주부터 시행한다.", "이번주"),
        ("다음주에 발표한다.", "다음주"),
        ("민원이 열건 들어왔다.", "열건"),
        ("방법은 두가지이다.", "두가지"),
        ("문의가 몇번 왔다.", "몇번"),
        ("입사한지 3년이 지났다.", "입사한지"),
        ("시작한지 오래되었다.", "시작한지"),
        ("업무 처리가 원할하지 않다.", "원할하"),
        ("로그인 회수를 제한한다.", "로그인 회수"),
        ("그의 책 「말의 품격」을 소개했다.", "「말의 품격」"),
        ("「바다의 시간」을 읽고 감상문을 썼다.", "「바다의 시간」"),
        ("참가비는 1인당 2만5천 원이다.", "2만5천"),
        ("예산은 12억3456만 원이다.", "12억3456"),
        ("지난 여름에 다녀왔다.", "지난 여름"),
        ("지난 해 실적을 본다.", "지난 해"),
        ("신청서를 접수중입니다.", "접수중"),
        ("현재 공사중이라 통행할 수 없다.", "공사중"),
        ("붙임 서식( 신청서 )을 낸다.", "( 신청서 )"),
        ("결과(최종 )를 알린다.", "(최종 )"),
        ("이로서 회의를 마칩니다.", "이로서"),
        ("우리의 바램이 이루어졌다.", "바램"),
        ("그건 아니예요.", "아니예요"),
        ("구지 그럴 필요 없다.", "구지"),
    ]

    CLEAN = [
        "계획이 결정돼야 한다. 서류가 접수돼서 다행이다. 되도록 빨리 낸다.",
        "기한을 넘겨서 안 돼서 다시 냈다. 처리 상태: 안 됨. 그 사람 참 안됐다.",
        "모든 항목을 일일이 확인했다. 틈틈이 공부했다. 꼼꼼히 봤다.",
        "민원이 열 건 들어왔다. 한번 해 보자. 한가지로 묶는다. 방법은 두 가지다.",
        "입사한 지 3년이 지났다. 그가 어떤지 모르겠다. 무엇인지 한 번 보자.",
        "가스레인지 두 대, 스펀지 한 개.",
        "업무 처리가 원활하지 않다. 사용 횟수를 제한한다. 미수금을 회수했다.",
        "「개인정보 보호법」을 읽어 보면 알 수 있다. 『말의 품격』을 읽었다. 「소나기」는 단편 소설이다.",
        "참가비는 2만 5천 원이다. 12억 3456만 원. 10만 원권.",
        "지난해와 지난겨울, 지난주와 지난달.",
        "업무에 집중합니다. 회의 도중 나갔다. 부재중 전화. 접수 중입니다.",
        "성명(     ), 한자(한자:      ), 빈칸 ( ) 채우기, 점수( 6 ).",
    ]

    def test_catch(self):
        for text, piece in self.CATCH:
            with self.subTest(text=text):
                self.assertIn(piece, found(text), f"{text!r}에서 {piece!r}를 찾지 못함")

    def test_clean(self):
        for text in self.CLEAN:
            with self.subTest(text=text):
                self.assertEqual(found(text), set(), f"{text!r}에서 오탐")

    def test_skill_md_wrong_forms(self):
        # SKILL.md에 '×'나 '→'로 틀린 예로 든 낱말(어미 '-…' 꼴은 뺀다)
        import re
        text = (ROOT / "plugins/matchum/skills/matchum/SKILL.md").read_text(encoding="utf-8")
        words = set(re.findall(r"`([^`]+)` ×", text)) | set(re.findall(r"`([^`]+)`→`", text))
        words -= {"뵈어"}  # '뵈어→봬' 준말 설명이라 틀린 표기가 아님
        for w in sorted(x for x in words if not x.startswith("-")):
            with self.subTest(word=w):
                self.assertTrue(found(w + " 문장."), f"SKILL.md 예시 {w!r}를 스크립트가 잡지 못함")


class SlashScope(unittest.TestCase):
    def slash(self, text):
        return [f for f in check(text) if f.kind == "빗금 띄어쓰기"]

    def test_single_word_contrast_caught(self):
        self.assertTrue(self.slash("자료는 남반구 / 북반구로 나뉜다."))

    def test_multi_word_contrast_not_flagged(self):
        for text in ("상반기 실적 / 하반기 계획을 본다.", "기간 연장 / 계약 해지 중 하나를 고른다.",
                     "꽃이 피며 / 새가 운다."):
            with self.subTest(text=text):
                self.assertEqual(self.slash(text), [])


class QuotesAndCode(unittest.TestCase):
    def test_inside_quote_marked(self):
        fs = check('그는 "이건 안되요"라고 했다.')
        self.assertTrue(fs and all(f.in_quote for f in fs if f.found == "되요"))

    def test_code_fence_ignored(self):
        self.assertEqual(check("```\n몇일 갯수 되요\n```\n"), [])


class Consistency(unittest.TestCase):
    def test_list_period_mixed_within_list(self):
        text = "- 1차 검토 완료.\n- 2차 검토 진행 중\n- 3차 검토 예정.\n"
        self.assertTrue(any(f.kind == "목록 끝 마침표 혼용" for f in check(text)))

    def test_lists_consistent_each(self):
        # 목록마다 방식이 달라도 각 목록 안이 일관되면 통일 후보를 내지 않는다
        text = "- 검토 완료.\n- 보고 완료.\n\n본문 문장입니다.\n\n- 검토 예정\n- 보고 예정\n"
        self.assertFalse(any(f.kind == "목록 끝 마침표 혼용" for f in check(text)))

    def test_list_sentence_without_period_is_error(self):
        # 서술어로 끝나는 항목의 마침표 누락은 통일이 아니라 오류
        text = "- 1차 검토를 마쳤습니다.\n- 2차 검토를 진행합니다\n"
        fs = check(text)
        self.assertTrue(any(f.kind == "서술문 끝 마침표" and f.level == "높음" for f in fs))
        self.assertFalse(any(f.kind == "목록 끝 마침표 혼용" for f in fs))

    def test_aux_mandatory_spacing_not_counted(self):
        # 반드시 띄우는 '공유해 드립니다'와 허용 표기 '알려주세요'는 혼용이 아니다
        text = "자료를 공유해 드립니다. 미리 알려주세요. 일찍 예약해 두었습니다."
        self.assertFalse(any(f.kind == "보조 용언 혼용" for f in check(text)))

    def test_aux_verb_mixed(self):
        # '보다'는 '찾아보다'처럼 한 단어로 굳은 말이 많아 혼용 계산에서 뺀다
        text = "메모를 적어 두고, 사진을 찍어 두고, 파일을 받아두었다."
        self.assertTrue(any(f.kind == "보조 용언 혼용" for f in check(text)))


class Regressions(unittest.TestCase):
    """공공언어 자료로 돌려 보고 찾은 오탐·표시 문제."""

    def test_aux_hada_after_endings(self):
        # '-도록 하다', '-긴 하다', '-야 하다'의 '하다'는 보조 용언이라 띄어 쓰는 것이 맞다
        for text in ("쉽게 쓸 수 있도록 하면 좋다.", "맞긴 합니다.", "반드시 사용해야 한다.", "참석하게 하는 방법"):
            with self.subTest(text=text):
                self.assertFalse(any(f.kind == "-하다/-되다 띄어쓰기" for f in check(text)))

    def test_hada_noun_still_caught(self):
        self.assertIn("표시 하기", found("단위를 표시 하기 바란다."))

    def test_nouns_ending_in_su(self):
        self.assertFalse(any(f.kind == "의존 명사 띄어쓰기" for f in check("필수 항목과 실수 사례, 근무 일수")))

    def test_list_heading_nouns(self):
        text = "1. 모집 개요\n2. 지원 필요\n3. 주요"
        self.assertFalse(any(f.kind == "서술문 끝 마침표" for f in check(text)))

    def test_list_sentence_still_caught(self):
        text = "1. 모집합니다\n2. 지원합니다."
        self.assertTrue(any(f.kind == "서술문 끝 마침표" for f in check(text)))

    def test_snippet_not_cut_mid_word(self):
        text = "1. 관련 근거: 정보보안과-1024(2026. 12. 1.)\n2. 이번 교육을 실시합니다."
        for f in check(text):
            with self.subTest(f=f):
                self.assertNotIn("…보보안과", f.found)
                self.assertNotRegex(f.found, r"^…?보보안과")

    def test_attachment_colon_is_check_only(self):
        fs = [f for f in check("붙임 : 계획서 1부.") if f.kind.startswith("쌍점")]
        self.assertTrue(fs and all(f.level == "확인" for f in fs))


if __name__ == "__main__":
    unittest.main()
