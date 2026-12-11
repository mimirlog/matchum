#!/usr/bin/env python3
"""한국어 글에서 형태가 정해진 어문 규범 오류 후보를 찾는다.

규칙(정규식)으로 찾을 수 있는 것만 본다. 뜻에 따른 구별(결재/결제 등)이나
문맥 판단은 하지 않으므로, 결과는 "후보"이고 최종 판단은 검수자가 한다.

사용법
  python check.py 파일.md            # 파일 검사
  python check.py - < 글.txt          # 표준 입력 검사
  python check.py 파일.md --json     # JSON으로 출력

출력 등급
  높음  거의 확실한 오류. 인용문 안이나 공식 명칭이 아니면 고친다.
  확인  오류일 가능성이 큰 후보. 문맥을 보고 판단한다.
  통일  허용 표기가 원칙 표기와 섞여 있음. 문서 안에서 한쪽으로 맞출지 판단한다.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass

# ---------------------------------------------------------------------------
# 한글 음절 도우미


# 보조 용언 '하다'가 뒤따르는 어미('있도록 하다', '좋기는 하다', '가야 하다', '가게 하다')
AUX_HADA_END = ("도록", "긴", "기는", "기도", "기만", "야", "려고", "고자", "거나", "든지", "곤", "게")
# 'ㄹ' 받침 + 수/때로 끝나지만 의존 명사가 아닌 낱말
NOT_DEP_NOUN = {"필수", "별수", "실수", "일수", "술수", "칠수", "열수", "물때", "썰물때", "밀물때"}
# 'ㅡ요/ㅡ오/ㅡ다'로 끝나지만 서술어가 아닌 명사(목록 제목에 흔함)
NOUN_LIKE_END = ("개요", "필요", "주요", "중요", "수요", "소요", "동요", "강요", "요요", "과다", "바다",
                 "비디오", "오디오", "라디오", "시나리오", "포트폴리오", "스튜디오")


def tail(text: str, size: int = 20) -> str:
    """긴 항목은 끝부분을 보이되 어절 중간에서 자르지 않는다."""
    text = text.strip()
    if len(text) <= size:
        return text
    start = text.rfind(" ", 0, len(text) - size) + 1  # 잘리는 어절은 통째로 보인다
    return ("…" if start else "") + text[start:]


def jong(ch: str) -> int:
    """한글 음절의 받침 번호(0이면 받침 없음, 4는 ㄴ, 8은 ㄹ). 한글이 아니면 -1."""
    code = ord(ch) - 0xAC00
    if 0 <= code < 11172:
        return code % 28
    return -1


NIEUN, RIEUL = 4, 8

# ---------------------------------------------------------------------------
# 자주 틀리는 낱말: (틀린 형태 정규식, 바른 형태, 근거)
# 뒤에 붙는 말까지 같이 바뀌도록 틀린 부분만 정확히 적는다.

WORDS: list[tuple[str, str, str]] = [
    (r"되요", "돼요", "한글 맞춤법 제35항 붙임 2(되어→돼)"),
    (r"됬", "됐", "한글 맞춤법 제35항 붙임 2(되었→됐)"),
    (r"(?<![가-힣])안되요", "안 돼요", "한글 맞춤법 제35항 붙임 2(되어→돼)·부사 '안' 띄어 씀"),
    (r"(?<![가-힣])안되서", "안 돼서", "한글 맞춤법 제35항 붙임 2(되어→돼)·부사 '안' 띄어 씀"),
    (r"되야", "돼야", "한글 맞춤법 제35항 붙임 2(되어야→돼야)"),
    (r"(?<!안)되서(?!다)", "돼서", "한글 맞춤법 제35항 붙임 2(되어서→돼서)"),
    (r"(?<![가-힣])안되(?=[.,!?]|\s*$)", "안 돼", "한글 맞춤법 제35항 붙임 2(되어→돼)·부사 '안' 띄어 씀"),
    (r"뵈요", "봬요", "한글 맞춤법 제35항 붙임 2(뵈어→봬)"),
    (r"몇일", "며칠", "한글 맞춤법 제27항 붙임 2"),
    (r"갯수", "개수", "한글 맞춤법 제30항(한자어+한자어는 사이시옷 안 씀)"),
    (r"댓가", "대가", "한글 맞춤법 제30항"),
    (r"촛점", "초점", "한글 맞춤법 제30항"),
    (r"최대값", "최댓값", "한글 맞춤법 제30항"),
    (r"최소값", "최솟값", "한글 맞춤법 제30항"),
    (r"대표값", "대푯값", "한글 맞춤법 제30항"),
    (r"근사값", "근삿값", "한글 맞춤법 제30항"),
    (r"뒷편", "뒤편", "한글 맞춤법 제30항(뒷말이 거센소리면 사이시옷 안 씀)"),
    (r"뒷쪽", "뒤쪽", "한글 맞춤법 제30항"),
    (r"윗층", "위층", "표준어 규정 제12항 다만 1"),
    (r"윗쪽", "위쪽", "표준어 규정 제12항 다만 1"),
    (r"웃사람", "윗사람", "표준어 규정 제12항"),
    (r"(?<=[겠었았였])읍니다", "습니다", "표준어 규정 제17항"),
    (r"(?<![가-힣])왠일", "웬일", "『표준국어대사전』"),
    (r"(?<![가-힣])왠만", "웬만", "『표준국어대사전』"),
    (r"(?<![가-힣])금새(?![가-힣])", "금세", "『표준국어대사전』(금시에→금세)"),
    (r"역활", "역할", "『표준국어대사전』"),
    (r"설레임", "설렘", "『표준국어대사전』"),
    (r"(?<![가-힣])일부로(?![가-힣])", "일부러", "『표준국어대사전』"),
    (r"오랫만", "오랜만", "『표준국어대사전』"),
    (r"어떻해", "어떡해", "『표준국어대사전』(어떻게 해→어떡해)"),
    (r"희안", "희한", "『표준국어대사전』"),
    (r"어의없", "어이없", "『표준국어대사전』"),
    (r"(?<![가-힣])않\s+(?=[가-힣])", "안 ", "부사 '안'(아니)과 '않-'(아니하-) 구별"),
    (r"ㄹ런지|[을할갈될]런지", "…ㄹ는지", "『표준국어대사전』(-ㄹ는지)"),
    (r"그리고\s?나서", "그러고 나서", "『표준국어대사전』"),
    (r"(?<![가-힣])일일히", "일일이", "한글 맞춤법 제51항"),
    (r"(?<![가-힣])틈틈히", "틈틈이", "한글 맞춤법 제51항"),
    (r"(?<![가-힣])번번히", "번번이", "한글 맞춤법 제51항"),
    (r"(?<![가-힣])깨끗히", "깨끗이", "한글 맞춤법 제51항"),
    (r"(?<![가-힣])따뜻히", "따뜻이", "한글 맞춤법 제51항"),
    (r"(?<![가-힣])꼼꼼이(?![가-힣])", "꼼꼼히", "한글 맞춤법 제51항"),
    (r"(?<![가-힣])솔직이(?![가-힣])", "솔직히", "한글 맞춤법 제51항"),
    (r"원할하|원할히", "원활하", "『표준국어대사전』(원활하다)"),
    (r"아니예요", "아니에요", "『표준국어대사전』(아니-+-에요)"),
    (r"(?<![가-힣])몇 일(?![가-힣])", "며칠", "한글 맞춤법 제27항 붙임 2"),
    (r"(?<![가-힣])바램(?=[이을은도과에의]|\s|[.,!?]|$)", "바람", "『표준국어대사전』(희망은 '바람')"),
    (r"(?<![가-힣])이로서(?![가-힣])", "이로써", "『표준국어대사전』(이것으로써)"),
    (r"(?<![가-힣])구지(?![가-힣])", "굳이", "한글 맞춤법 제6항(구개음화는 소리대로 적지 않음)"),
    (r"내노라", "내로라", "『표준국어대사전』(내로라하다)"),
    (r"(?<![가-힣])다음주(?![가-힣])|(?<![가-힣])다음주(?=[에는도의까부말])", "다음 주", "『표준국어대사전』(두 단어)"),
    (r"(?<![가-힣])지난 (?:주|달)(?![가-힣])|(?<![가-힣])지난 (?:주|달)(?=[에는도의까부])", "지난주/지난달", "『표준국어대사전』(한 단어)"),
    (r"(?<![가-힣])미리 미리(?![가-힣])", "미리미리", "『표준국어대사전』 표제어"),
    (r"(?<![가-힣])이번주", "이번 주", "『표준국어대사전』(두 단어)"),
    (r"캐비넷", "캐비닛", "외래어 표기법"),
    (r"메세지", "메시지", "외래어 표기법"),
    (r"리더쉽", "리더십", "외래어 표기법"),
    (r"컨텐츠", "콘텐츠", "외래어 표기법"),
    (r"워크샵", "워크숍", "외래어 표기법"),
    (r"악세사리|악세서리", "액세서리", "외래어 표기법"),
    (r"플랭카드|플래카드(?=x)", "플래카드", "외래어 표기법"),
    (r"화이팅", "파이팅", "외래어 표기법"),
]

# ---------------------------------------------------------------------------
# 사이시옷(한글 맞춤법 제30항)
# 낱말 목록(높음): 사전에 사이시옷 표기로 오른 말. 뒷말이 '국', '집', '길', '비'처럼
# 한자 형태소(외국·참가국, 편집·사진집, 준비·회비)와 겹치는 말은 일반 규칙으로 잡으면
# 오탐이 많아 목록으로만 잡는다.

SAI_BASIS = "한글 맞춤법 제30항 — 고유어가 낀 합성어에서 앞말이 모음으로 끝나고 뒷말이 된소리·ㄴ 소리로 나면 사이시옷"
_NOT_JIP = r"(?![단중합계회행필권착념])"  # 집단·집중·집합 등의 한자어 '집'
SAISIOS: list[tuple[str, str]] = [
    # 값
    (r"절대값", "절댓값"), (r"초기값", "초깃값"), (r"기대값", "기댓값"), (r"결과값", "결괏값"),
    (r"함수값", "함숫값"), (r"변수값", "변숫값"), (r"전세값", "전셋값"), (r"나이값", "나잇값"),
    (r"배추값", "배춧값"), (r"고추값", "고춧값"),
    # 비·물·잎·날
    (r"장마비", "장맛비"), (r"(?<![가-힣])해빛", "햇빛"), (r"바다물", "바닷물"), (r"수도물", "수돗물"),
    (r"시내물", "시냇물"), (r"(?<![가-힣])코물", "콧물"), (r"나무잎", "나뭇잎"), (r"(?<![가-힣])깨잎", "깻잎"),
    (r"제사날", "제삿날"), (r"이사날", "이삿날"), (r"(?<![가-힣])후날", "훗날"),
    # 길
    (r"등교길", "등굣길"), (r"하교길", "하굣길"), (r"귀가길", "귀갓길"), (r"기차길", "기찻길"),
    (r"고개길", "고갯길"), (r"나들이길", "나들잇길"),
    # 국
    (r"만두국", "만둣국"), (r"순대국", "순댓국"), (r"북어국", "북엇국"), (r"고기국", "고깃국"),
    (r"조개국", "조갯국"), (r"시래기국", "시래깃국"),
    # 집
    (r"전세집" + _NOT_JIP, "전셋집"), (r"기와집" + _NOT_JIP, "기왓집"), (r"처가집" + _NOT_JIP, "처갓집"),
    (r"외가집" + _NOT_JIP, "외갓집"), (r"부자집" + _NOT_JIP, "부잣집"), (r"고기집" + _NOT_JIP, "고깃집"),
    (r"만두집" + _NOT_JIP, "만둣집"), (r"아래집" + _NOT_JIP, "아랫집"), (r"(?<![가-힣])위집" + _NOT_JIP, "윗집"),
    # 위·아래·뒤 + 낱말
    (r"아래사람", "아랫사람"), (r"뒤머리", "뒷머리"), (r"뒤모습", "뒷모습"), (r"뒤부분", "뒷부분"),
    (r"(?<![가-힣])뒤문(?![제서장자화학])", "뒷문"),
    # 배·빛
    (r"나루배", "나룻배"), (r"고기배", "고깃배"),
    (r"보라빛", "보랏빛"), (r"자주빛", "자줏빛"), (r"장미빛", "장밋빛"), (r"무지개빛", "무지갯빛"),
    (r"구리빛", "구릿빛"), (r"우유빛", "우윳빛"), (r"(?<![가-힣])재빛", "잿빛"),
]

# 일반 규칙(확인): 받침 없는 앞말 + '값'·'빛'. 두 말은 고유어라 앞말이 한자어여도 사이시옷이 붙는다.
# 외래어가 앞말이면 사이시옷을 쓰지 않으므로 외래어로 보이는 앞말은 뺀다.
SAI_GENERAL = re.compile(r"(?<![가-힣])([가-힣]{2,6})(값|빛)")
LOAN_SYLLABLES = set("터스트드크프퍼러케테레베페메데티디피즈츠브그키쉬서더루")
LOAN_WORDS = {"해시", "오렌지", "매크로", "와이", "코코아", "카메라", "비디오", "오디오", "라디오", "토마토", "바나나"}
SAI_SKIP_HEAD = {"어느", "아무", "모두", "이미", "다시", "제일", "가장"}

# ---------------------------------------------------------------------------
# 뜻에 따라 구별하는 말(확인): 철자는 맞아도 문맥에 따라 틀릴 수 있는 짝.
# 판단은 검수자가 하므로 위치만 알린다. 문서마다 낱말별 첫 자리 하나만 내고 나머지는 개수로 적는다.
# (짝 설명, [(낱말 이름, 정규식), ...])

PAIRS: list[tuple[str, list[tuple[str, str]]]] = [
    ("결재(안건 승인)/결제(대금 지급)", [("결재", r"결재"), ("결제", r"결제")]),
    ("지양(피함)/지향(목표로 함)", [("지양", r"지양"), ("지향", r"지향")]),
    ("부문(분야)/부분(전체의 일부)", [("부문", r"부문"), ("부분", r"(?<!대)부분")]),
    ("개발(만들어 냄)/계발(재능·능력을 일깨움)", [("개발", r"개발"), ("계발", r"계발")]),
    ("갱신(기간 연장)/경신(기록 깨뜨림)", [("갱신", r"갱신"), ("경신", r"경신")]),
    ("재고(다시 생각, 창고 물건)/제고(높임)", [("재고", r"(?<![존실])재고"), ("제고", r"제고")]),
    ("사단(일의 실마리)/사달(사고·탈)", [("사단", r"사단(?!법인)"), ("사달", r"사달")]),
    ("가름(나눔)/갈음(대신함)", [("가름", r"가름"), ("갈음", r"갈음")]),
    ("일절(부정·금지)/일체(모든 것)", [("일절", r"일절"), ("일체", r"일체")]),
    ("맞히다(정답·과녁)/맞추다(대어 봄, 맞게 함)", [("맞히다", r"맞[히혀힌힐힘]"), ("맞추다", r"맞[추춰춘출췄]")]),
    ("반드시(꼭)/반듯이(반듯하게)", [("반드시", r"반드시"), ("반듯이", r"반듯이")]),
    ("로서(자격)/로써(수단·도구)", [("로서", r"(?<=[가-힣])로서(?=[\s.,!?]|는|도|의|$)"), ("로써", r"(?<=[가-힣])로써(?=[\s.,!?]|는|도|$)")]),
    ("혼동(뒤섞어 잘못 앎)/혼돈(질서 없음)", [("혼동", r"혼동"), ("혼돈", r"혼돈")]),
    ("체제(조직의 틀)/체계(짜임새)", [("체제", r"체제"), ("체계", r"체계")]),
    ("유래(내력)/유례(같거나 비슷한 예)", [("유래", r"유래"), ("유례", r"유례")]),
    ("늘이다(길이)/늘리다(수량·크기·시간)", [("늘이다", r"(?<![가-힣])늘[이여인였]"), ("늘리다", r"(?<![가-힣])늘[리려린릴렸]")]),
    ("너머(저쪽 공간)/넘어(넘다)", [("너머", r"너머"), ("넘어", r"넘어")]),
    ("안치다(밥 따위)/앉히다(앉게 함)", [("안치다", r"안[치쳐친칠]"), ("앉히다", r"앉[히혀힌힐]")]),
    ("붙이다(맞닿게 함)/부치다(보냄, 힘이 미치지 못함)", [("부치다", r"(?<![가-힣])부[치쳐칠쳤](?![료과])")]),
    ("저리다(감각)/절이다(소금에)", [("저리다", r"(?<![가-힣])저[려린릴]"), ("절이다", r"(?<![가-힣])절[여인였]")]),
]

# 빗금 앞 어절이 조사로 끝나면 대비 어구의 일부가 아니라고 본다
SLASH_JOSA = tuple("은는이가을를에도의로와과")

# 법령·규정 이름의 끝(홑낫표가 맞는 이름)
LAW_END = r"(?:법|법률|령|규칙|규정|지침|조례|고시|훈령|예규|협약)$"

# 의존 명사 '중'을 붙여 쓰기 쉬운 앞말('집중', '도중', '부재중'처럼 한 단어인 말은 넣지 않는다)
DURING = "모집|진행|회의|공사|검토|협의|운영|접수|처리|작업|조사|수업|통화|근무|준비|신청|상담|논의|휴가|출장|교육|점검|심사|평가|수리|정비|운행|이동|식사|외출|조율|확인|대기|녹화|공연|방송|촬영|업무|협상|개발"

# 성명+호칭 붙여 쓰기 후보를 찾을 때 쓰는 흔한 성씨와 호칭·직함
SURNAMES = "김이박최정강조윤장임한오서신권황안송류전홍고문양손배백허유남심노하곽성차주우구민진나지엄채원천방공현함변염여추도소석선설마길연위표명기반왕금옥육인맹제모탁국어은편용"
TITLES = "팀장|과장|부장|차장|대리|사원|주임|실장|본부장|센터장|대표|이사|상무|전무|부사장|사장|회장|교수|박사|선생|위원|위원장|변호사|감사|주무관|사무관|서기관|국장|원장|소장|매니저|책임|선임|수석"

# '-하다', '-되다' 등이 명사와 떨어진 경우를 찾을 때 제외할 앞말(부사 등)
ADVERBS = set(
    "다시 먼저 함께 같이 미리 이미 모두 서로 직접 바로 계속 그냥 아직 이렇게 그렇게 저렇게 어떻게 "
    "자주 가끔 더욱 특히 반드시 꼭 잘못 제대로 충분히 열심히 조금 많이 정말 너무 가장 매우 이제 "
    "아무것도 무엇을 뭘 그것을 이것을 일을 말을 생각을 공부를 노력을 무엇 아무 일단 우선 나중에 "
    "한번 처음 마지막으로 오래 늦게 빨리 일찍 혼자 같이 만큼 뿐 대로 정도 때문에 것 수 데 바 듯".split()
)
JOSA_END = tuple("을를이가은는도만에로와과게히지고며서야요면니데나라자다")
HADA = re.compile(r"^(하(다|고|며|면|여|여서|여야|기|기로|기에|는|지|게|므로|였다|였고|였으며|셨다|신|시고|시면|시기|십시오|겠다|겠습니다|자|던|도록)?|했(다|고|으며|으나|습니다|지만|는데|던)?|합니다|할|한|함|해(서|도|야|요)?|됩니다|되(다|고|며|면|어|어서|어야|기|기로|는|지|지만|는데|었다|었고|었으며|었지만|도록)?|됐(다|고|으며|으나|습니다|지만|는데|던)?|된|될|됨|돼(서|도|야|요)?|시키(다|고|며|면|는|기)?|시킨|시켰(다|고)?)$")

# 붙여 쓰면 오류인 보조 용언: '[2음절 이상]해' + 보조 용언, '[2음절 이상]봐' + 주다/드리다
AUX_BAD_HA = re.compile(r"(?<![가-힣])([가-힣]{2,}해|[가-힣]+하여)((?:주|줘|준|줄|줍|드리|드려|드립|드릴|드린|두|둬|둔|둘|뒀|놓|놔|버리|버려|버린|버렸)(?=[가-힣\s.,!?]|$)|(?:보|봐|봤|본|볼|봅)(?=[고면세시았아요니기는며자게도서야]|[\s.,!?]|$))")
AUX_BAD_COMPOUND = re.compile(r"(?<![가-힣])([가-힣]{2,}봐)(주|줘|준|줄|드리|드려|드립|드릴)")

# 반드시 띄어 써야 하는 본용언 활용형(파생어·합성어이고 3음절 이상): 혼용 계산에서 뺀다
MUST_SPACE_MAIN = re.compile(r"(?:[가-힣]{2,}[해봐]|[가-힣]+하여|[가-힣]+(?:되어|시켜))$")

# 보조 용언 붙여 쓰기/띄어 쓰기 혼용 판단 대상
AUX = r"(주|줘|준|줄|줍|드리|드려|드립|드릴|드린|두|둬|둔|둘|두었|뒀|놓|놔|버리|버려|버린)"
# 한 단어로 굳어 붙여 써야 하는 말(혼용 계산에서 뺀다)
AUX_COMPOUNDS = ("돌려주", "건네주", "내주", "넘겨주", "들려주", "내버려", "내버리", "놓아두", "내려놓", "털어놓", "펼쳐놓", "도와주")


@dataclass
class Finding:
    line: int
    level: str  # 높음 / 확인 / 통일
    kind: str
    found: str
    suggest: str
    basis: str
    in_quote: bool = False


def quote_spans(line: str) -> list[tuple[int, int]]:
    """줄 안에서 따옴표로 둘러싸인 구간(안쪽)."""
    spans = []
    for pat in (r'"[^"\n]*"', r"“[^”\n]*”", r"'[^'\n]*'", r"‘[^’\n]*’"):
        spans += [(m.start(), m.end()) for m in re.finditer(pat, line)]
    return spans


def inside(pos: int, spans: list[tuple[int, int]]) -> bool:
    return any(a < pos < b for a, b in spans)


def mask(line: str) -> str:
    """인라인 코드, 마크다운 링크 주소, 홈 경로(~/)를 같은 길이의 공백으로 가린다."""
    blank = lambda m: "_" * len(m.group(0))
    line = re.sub(r"`[^`\n]*`", blank, line)
    line = re.sub(r"\]\([^)\n]*\)", lambda m: "]" + "_" * (len(m.group(0)) - 1), line)
    line = re.sub(r"https?://\S+", blank, line)
    line = re.sub(r"~/\S*", blank, line)
    return line


def check(text: str) -> list[Finding]:
    out: list[Finding] = []
    lines, fence = [], False
    for raw in text.splitlines():
        if raw.strip().startswith("```"):
            fence = not fence
            lines.append("")
            continue
        lines.append("" if fence else raw)

    def add(i, level, kind, found, suggest, basis, pos=None, spans=None):
        q = inside(pos, spans) if pos is not None and spans is not None else False
        out.append(Finding(i, level, kind, found, suggest, basis, q))

    in_code = False
    for i, raw in enumerate(lines, start=1):
        if raw.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        line = mask(raw)
        spans = quote_spans(line)

        # 1) 날짜: 마침표 뒤 띄어쓰기, '일' 자리 마침표
        for m in re.finditer(r"(?<![\d.])(\d{4})\.\s?(\d{1,2})\.\s?(\d{1,2})(\.?)(?![\d])", line):
            y, mo, d, last = m.groups()
            good = f"{y}. {mo}. {d}."
            if m.group(0) != good and not (m.group(0) == good[:-1] and line[m.end():m.end() + 1] == "."):
                add(i, "높음", "날짜 형식", m.group(0), good, "문장 부호 1.(2) — 마침표 뒤 띄우고 '일' 자리 마침표 생략 불가", m.start(), spans)

        # 2) 기간·범위 물결표 앞뒤 공백
        for m in re.finditer(r"(\S+)\s+[~～∼]\s*(\S+)|(\S+)\s*[~～∼]\s+(\S+)", line):
            add(i, "높음", "물결표 띄어쓰기", m.group(0), re.sub(r"\s*([~～∼])\s*", r"\1", m.group(0)), "문장 부호 17. — 물결표는 앞뒤를 붙여 씀", m.start(), spans)

        # 3) 시간·대비 쌍점 앞뒤 공백 (10 : 30, 3 : 1)
        for m in re.finditer(r"(\d+)\s+:\s*(\d+)|(\d+)\s*:\s+(\d+)", line):
            add(i, "높음", "쌍점 띄어쓰기(시간·대비)", m.group(0), re.sub(r"\s*:\s*", ":", m.group(0)), "문장 부호 6. 붙임 — (3)(4)는 쌍점 앞뒤를 붙여 씀", m.start(), spans)

        # 4) 표제 쌍점 앞 공백 (일시 : …)
        for m in re.finditer(r"([가-힣A-Za-z)\]]+)\s+:(\s|$)", line):
            if m.group(1) == "붙임":
                add(i, "확인", "쌍점 띄어쓰기(표제)", m.group(0).rstrip(), "붙임: (공문서 서식이면 쌍점 없이 '붙임  ')",
                    "문장 부호 6. 붙임; 공문서는 「행정업무규정 시행규칙」 제4조④", m.start(), spans)
                continue
            add(i, "높음", "쌍점 띄어쓰기(표제)", m.group(0).rstrip(), m.group(1) + ":", "문장 부호 6. 붙임 — 쌍점 앞은 붙이고 뒤는 띄움", m.start(), spans)

        # 5) 가운뎃점 앞뒤 공백
        for m in re.finditer(r"(\S)\s+[·ㆍ・]\s*(\S)|(\S)\s*[·ㆍ・]\s+(\S)", line):
            if line.lstrip().startswith(("·", "ㆍ", "・")) and m.start() <= len(line) - len(line.lstrip()):
                continue
            add(i, "높음", "가운뎃점 띄어쓰기", m.group(0), re.sub(r"\s*([·ㆍ・])\s*", r"\1", m.group(0)), "문장 부호 5. — 가운뎃점은 앞뒤를 붙여 씀", m.start(), spans)

        # 6) 줄임표 앞 쉼표
        for m in re.finditer(r",\s*(……|…|\.{3,})", line):
            add(i, "높음", "줄임표 앞 쉼표", m.group(0), m.group(1), "문장 부호 4.(1) 다만 (나)", m.start(), spans)

        # 7) 괄호 안 괄호
        for m in re.finditer(r"\(([^()\n]*\([^()\n]*\)[^()\n]*)\)", line):
            add(i, "높음", "괄호 안 괄호", m.group(0), "[" + m.group(1) + "]", "문장 부호 12.(1) — 바깥쪽 괄호는 대괄호", m.start(), spans)

        # 8) 빗금 앞뒤 공백(한 단어씩 대비)
        for m in re.finditer(r"(?<![^\s(\[\"'“‘:])([가-힣A-Za-z0-9]+) / ([가-힣A-Za-z0-9]+)(?![^\s/])", line):
            if line.count(" / ") >= 2:  # 시의 행 구분일 수 있음
                continue
            before = line[:m.start()].split()
            if before and re.search(r"[가-힣A-Za-z0-9]$", before[-1]) and not before[-1].endswith(SLASH_JOSA):
                continue  # 앞에 어절이 더 붙은 두 어절 이상 대비('상반기 실적 / 하반기 계획')는 띄어 써도 됨
            after = line[m.end():].split()
            if m.group(1).endswith(tuple("며고다는대서면니")) or (
                    after and re.match(r"[가-힣]", after[0]) and not m.group(2).endswith(SLASH_JOSA)):
                continue  # 서술형 앞말(행 구분 표시), 뒤로 어절이 이어지는 대비('기간 연장 / 계약 해지')
            add(i, "확인", "빗금 띄어쓰기", m.group(0), f"{m.group(1)}/{m.group(2)}", "문장 부호 7. 붙임 — 한 어절씩 대비하면 앞뒤를 붙여 씀", m.start(), spans)

        # 9) 직접 인용 뒤 '고'
        for m in re.finditer(r'(["”’\'])고(?=\s|[가-힣])', line):
            if m.group(1) in "'’" and not re.search(r"[‘']", line[: m.start()]):
                continue
            add(i, "확인", "직접 인용 뒤 조사", m.group(0), m.group(1) + "라고", "직접 인용에는 조사 '라고', 간접 인용에는 '고'", m.end() - 1, spans)

        # 10) 낫표 종류
        for m in re.finditer(r"「([^」\n]*(?:사전|신문|일보|일간|경제|저널|사례집|백서|총서|연감|잡지|매거진|소설|시집))」", line):
            add(i, "확인", "책·신문 이름에 홑낫표", m.group(0), f"『{m.group(1)}』", "문장 부호 13. — 책·신문 이름은 겹낫표·겹화살괄호", m.start(), spans)
        # 책 이름으로 쓰인 홑낫표: 앞에 '책·저서', 뒤에 '읽다·펴내다' 같은 말이 올 때
        for m in re.finditer(r"「([^」\n]+)」(?=\s?(?:을|를|은|는|이|가|의|에서|에는)?\s*(?:읽|펴내|펴낸|출간|번역|구입|빌려|베스트셀러))"
                             r"|(?<![가-힣])(?:책|저서|도서|단행본) (「([^」\n]+)」)", line):
            title = m.group(1) or m.group(3)
            piece = m.group(2) or m.group(0)
            if re.search(LAW_END, title) or any(piece == f.found and f.line == i for f in out):
                continue  # 법령·규정 이름은 홑낫표가 맞음, 위에서 이미 알린 것은 건너뜀
            add(i, "확인", "책·신문 이름에 홑낫표", piece, f"『{title}』", "문장 부호 13. — 책·신문 이름은 겹낫표·겹화살괄호", m.start(), spans)
        for m in re.finditer(r"『([^』\n]*(?:법|법률|령|규칙|규정|지침|조례|고시|훈령|예규|협약))』", line):
            add(i, "확인", "법령·규정 이름에 겹낫표", m.group(0), f"「{m.group(1)}」", "문장 부호 14. — 법률·규정 이름은 홑낫표·홑화살괄호", m.start(), spans)

        # 11) 자주 틀리는 낱말
        taken: list[tuple[int, int]] = []  # 이미 낱말 목록으로 잡은 자리(일반 규칙과 겹치지 않게)
        for pat, good, basis in WORDS:
            for m in re.finditer(pat, line):
                add(i, "높음", "자주 틀리는 표기", m.group(0), good, basis, m.start(), spans)
                taken.append(m.span())

        # 11-0) 사이시옷: 낱말 목록(높음)과 '값'·'빛' 일반 규칙(확인)
        for pat, good in SAISIOS:
            for m in re.finditer(pat, line):
                add(i, "높음", "사이시옷", m.group(0), good, SAI_BASIS, m.start(), spans)
                taken.append(m.span())
        for m in SAI_GENERAL.finditer(line):
            head, tail_word = m.group(1), m.group(2)
            if any(a < m.end() and m.start() < b for a, b in taken):
                continue
            if jong(head[-1]) != 0 or head in SAI_SKIP_HEAD or head.endswith("의"):
                continue
            if head in LOAN_WORDS or any(ch in LOAN_SYLLABLES for ch in head):
                continue  # 외래어 앞말(데이터값, 커피값, 핑크빛)은 사이시옷을 쓰지 않음
            good = head[:-1] + chr(ord(head[-1]) + 19) + tail_word  # 받침 ㅅ(19)을 더함
            add(i, "확인", "사이시옷(일반 규칙)", m.group(0), good,
                SAI_BASIS + "(앞말이 외래어면 해당 없음. 사전 확인 권장)", m.start(), spans)

        # 11-1) -ㄹ게, -ㄹ걸: 된소리로 적지 않음
        for m in re.finditer(r"([가-힣])(께|껄)(?=요|\s|[.,!?]|$)", line):
            if jong(m.group(1)) == RIEUL:
                good = m.group(1) + ("게" if m.group(2) == "께" else "걸")
                add(i, "높음", "자주 틀리는 표기", m.group(0), good, "한글 맞춤법 제53항 — -(으)ㄹ게, -(으)ㄹ걸", m.start(), spans)

        # 11-1a) '안되-': 부정('안 되다')이면 띄우고, '안되다'(불쌍하다·잘 풀리지 않다)면 붙임
        for m in re.finditer(r"(?<![가-힣])(?<!잘 )안되(?=면|고|어|었|지만|므로|니|기|는|ㄴ|던|겠|야)", line):
            add(i, "확인", "안 되다/안되다", m.group(0), "안 되",
                "부사 '안'은 띄어 씀. 단, '안되다'(불쌍하다, 일이 잘 풀리지 않다)는 한 단어", m.start(), spans)

        # 11-1a-2) '안돼', '안됐', '안됨': 부정이면 '안 돼'처럼 띄움('안되다'(불쌍하다)의 활용이면 붙임)
        for m in re.finditer(r"(?<![가-힣])(?<!잘 )(?<!참 )(?<!정말 )(?<!너무 )안(돼|됐|됨)", line):
            add(i, "확인", "안 되다/안되다", m.group(0), "안 " + m.group(1),
                "부사 '안'은 띄어 씀. 단, '안되다'(불쌍하다, 일이 잘 풀리지 않다)는 한 단어", m.start(), spans)

        # 11-1a-3) 한 단어로 굳은 '지난-': 지난겨울, 지난해 등
        for m in re.finditer(r"(?<![가-힣])지난 (봄|여름|가을|겨울|해)(?=[에는도의까부엔]|\s|[.,!?]|$)", line):
            add(i, "확인", "한 단어(지난-)", m.group(0), "지난" + m.group(1),
                "『표준국어대사전』 — '지난" + m.group(1) + "'은 한 단어", m.start(), spans)

        # 11-1a-4) 고유어 수 + 단위 명사: '열건' → '열 건'(한글 맞춤법 제43항)
        for m in re.finditer(r"(?<![가-힣])(한|두|세|네|다섯|여섯|일곱|여덟|아홉|열|스무|몇)(건|개|명|살|권|장|벌|켤레|채|시간|군데|가지|번)(?=[이을를은는도만에의과와씩째]|\s|[.,!?)]|$)", line):
            num, unit = m.group(1), m.group(2)
            if num == "한" and unit in ("번", "가지"):
                continue  # '한번'(시도·기회), '한가지'(같음)는 한 단어로도 쓰임
            add(i, "확인", "단위 명사 띄어쓰기", m.group(0), f"{num} {unit}", "한글 맞춤법 제43항 — 단위를 나타내는 명사는 띄어 씀", m.start(), spans)

        # 11-1a-5) 아라비아 숫자 금액·수의 만 단위 띄어쓰기: '1만5천 원' → '1만 5천 원'
        for m in re.finditer(r"\d+(?:[조억만]\d+)+[천백]?", line):
            good = re.sub(r"([조억만])(?=\d)", r"\1 ", m.group(0))
            add(i, "높음", "수 띄어쓰기(만 단위)", m.group(0), good,
                "한글 맞춤법 제44항 — 수는 만 단위로 띄어 씀(증서·법령문의 금액을 붙여 쓰는 관례는 그 문서에 한함)", m.start(), spans)

        # 11-1a-6) 의존 명사 '중': '모집중' → '모집 중'
        for m in re.finditer(r"(?<![가-힣])(" + DURING + r")중(?=[이인입에의은도]|\s|[.,!?)]|$)", line):
            add(i, "확인", "의존 명사 띄어쓰기", m.group(0), m.group(1) + " 중", "한글 맞춤법 제42항 — 의존 명사 '중'은 띄어 씀", m.start(), spans)

        # 11-1a-7) 시간 경과의 '지': '만난지 오래' → '만난 지 오래'
        for m in re.finditer(r"(?<![가-힣])([가-힣]+)지(?=(?:가|도)?\s+(?:(?:\d+|한|두|세|네|다섯|여러|몇)\s?(?:년|달|개월|일|주일|주|시간|분|해|날)|며칠|오래|얼마|벌써|꽤|일주일|이틀|사흘|한참|반년))", line):
            word = m.group(1)
            if jong(word[-1]) == NIEUN and not word.endswith("인") and word not in ("어떤", "그런", "이런", "저런", "왠"):
                add(i, "확인", "의존 명사 띄어쓰기", m.group(0), f"{word} 지", "한글 맞춤법 제42항 — 시간 경과의 의존 명사 '지'는 띄어 씀", m.start(), spans)

        # 11-1a-8) 횟수/회수: 몇 번인지 세는 말이면 '횟수'
        for m in re.finditer(r"(접속|방문|사용|반복|출석|참여|참석|발생|실행|시도|이용|조회|호출|게시|응답|접근|로그인|위반|출동|운행|검사|교육|점검)\s?회수", line):
            add(i, "확인", "자주 틀리는 표기", m.group(0), m.group(0)[:-2] + "횟수", "한글 맞춤법 제30항 — 돌아오는 차례의 수는 '횟수'('회수'는 거두어들임)", m.start(), spans)

        # 11-1a-9) 괄호 안쪽 공백: '( 내용 )' → '(내용)'. 빈칸 서식 '( )'은 뺀다
        for m in re.finditer(r"\( ?([^()]*?) ?\)", line):
            inner = m.group(1)
            if m.group(0) == f"({inner})" or "  " in m.group(0) or len(inner) < 2 \
                    or not re.fullmatch(r"[가-힣A-Za-z0-9][^()\[\]_]*[가-힣A-Za-z0-9.]", inner) or re.search(r"[:：]$", inner):
                continue  # 빈칸 서식('(한자 :    )'), 연습 문제 표시('( ㅡ )'), 한 글자는 뺀다
            add(i, "확인", "괄호 띄어쓰기", m.group(0), f"({inner})", "문장 부호 12. — 여는 괄호는 뒷말에, 닫는 괄호는 앞말에 붙여 씀", m.start(), spans)

        # 11-1b) 서술격 조사 '이다'를 띄어 쓴 경우: '팀장 입니다' → '팀장입니다'
        for m in re.finditer(r"([가-힣]+)\s+(입니다|입니까|이었습니다|이었다|이에요|이므로|이지만|이라고|이라는|이라면)(?=[\s.,!?]|$)", line):
            add(i, "높음", "조사 띄어쓰기(이다)", m.group(0), m.group(1) + m.group(2),
                "한글 맞춤법 제41항 — 조사는 앞말에 붙여 씀(서술격 조사 '이다' 포함)", m.start(), spans)

        # 11-1c) 성명과 호칭·직함을 붙여 쓴 경우: '김민지팀장' → '김민지 팀장'
        for m in re.finditer(r"(?<![가-힣])([" + SURNAMES + r"][가-힣]{2})(씨|님|" + TITLES + r")(?=[\s,.이을를은는도만에가과와께의]|$)", line):
            add(i, "확인", "성명·호칭 띄어쓰기", m.group(0), f"{m.group(1)} {m.group(2)}",
                "한글 맞춤법 제48항 — 성명과 호칭·관직명은 띄어 씀(조직명+직함이면 해당 없음)", m.start(), spans)

        # 11-2) 붙여 쓸 수 없는 보조 용언: '-하다' 파생어·합성어 활용형이 3음절 이상
        for m in AUX_BAD_HA.finditer(line):
            add(i, "높음", "보조 용언 띄어쓰기(붙여 쓸 수 없음)", m.group(0), f"{m.group(1)} {m.group(2)}",
                "한글 맞춤법 제47항 해설 — 본용언이 파생어·합성어이고 활용형이 3음절 이상이면 붙여 쓸 수 없음(공부해 보아라)", m.start(), spans)
        for m in AUX_BAD_COMPOUND.finditer(line):
            add(i, "확인", "보조 용언 띄어쓰기(붙여 쓸 수 없음)", m.group(0), f"{m.group(1)} {m.group(2)}",
                "한글 맞춤법 제47항 해설 — 합성어 본용언(물어보다 등) 뒤 보조 용언은 띄어 씀", m.start(), spans)

        # 12) 율/률: 모음·ㄴ 받침 뒤 '율', 그 밖에는 '률'
        for m in re.finditer(r"([가-힣]*?)([가-힣])(율|률)", line):
            head, prev, cur = m.group(1), m.group(2), m.group(3)
            j = jong(prev)
            want = "율" if j in (0, NIEUN) else "률"
            if cur != want:
                add(i, "높음", "두음 법칙(율/률)", m.group(0), head + prev + want, "한글 맞춤법 제11항 붙임 1 — 모음·ㄴ 뒤 '율', 그 밖 '률'", m.start(), spans)

        # 13) 의존 명사 붙여 쓴 후보: 관형형 + 것/수/때/만큼/뿐/줄 알
        for m in re.finditer(r"([가-힣]*[가-힣])(것|수|때|만큼)(?=[\s,.이을를은는도만에가]|마다|부터|까지|$)", line):
            word, noun = m.group(1), m.group(2)
            last = word[-1]
            j = jong(last)
            if noun == "것" and (j in (NIEUN, RIEUL) or last in "는던"):
                pass
            elif noun in ("수", "때", "만큼") and j == RIEUL and word not in ("물", "불", "발", "글", "길", "말", "쌀", "술", "칼"):
                if noun == "수" and line[m.end():m.end() + 1] == "록":
                    continue
            else:
                continue
            if word + noun in NOT_DEP_NOUN:
                continue
            if len(word) < 1 or word in ("이", "그", "저", "아무", "무슨", "어느", "할", "그런", "이런", "저런"):
                if word not in ("할",):
                    continue
            add(i, "확인", "의존 명사 띄어쓰기", m.group(0), f"{word} {noun}", "한글 맞춤법 제42항 — 의존 명사는 띄어 씀", m.start(), spans)
        for m in re.finditer(r"([가-힣]*[는은ㄴ]|[가-힣]*[가-힣])(지)\s(?=\d|한|두|세|며칠|몇|오래|얼마|벌써)", line):
            pass  # 시간 경과 '지'는 문맥 판단이 필요해 후보로만 두지 않는다

        # 14) '-하다/-되다'를 띄어 쓴 후보: 명사 + 하다/되다 활용형(다음 어절 전체로 판단)
        for m in re.finditer(r"([가-힣]{2,})(?=\s([가-힣]+))", line):
            prev, nxt = m.group(1), m.group(2)
            end = m.end() + 1 + len(nxt)
            if not HADA.match(nxt.replace("됬", "됐")):  # '진행 됬다'처럼 다른 오류가 겹쳐도 잡는다
                continue
            if prev in ADVERBS or prev.endswith(JOSA_END) or prev.endswith(("하게", "있게", "없이")) \
                    or prev.endswith(AUX_HADA_END):  # '-도록 하다', '-긴 하다'의 '하다'는 보조 용언이라 띄어 씀
                continue
            if nxt in ("한", "할") and not re.match(r"\s*(것|수|때|예정|계획|필요|만큼|뿐|점|바)", line[end:]):
                continue  # '한/할'은 뒤에 명사가 올 때만 후보로 본다
            add(i, "확인", "-하다/-되다 띄어쓰기", f"{prev} {nxt}", prev + nxt.replace("됬", "됐"), "접미사 '-하다', '-되다', '-시키다'는 앞말에 붙여 씀", m.start(), spans)

    # 15) 보조 용언 붙여 쓰기/띄어 쓰기 혼용(문서 전체)
    spaced, joined = [], []
    for i, line in enumerate(lines, start=1):
        spans = quote_spans(line)
        for m in re.finditer(r"([가-힣]*(?:어|아|여|해|워|봐|려|줘|겨|러|쳐|져|켜|혀))(\s?)" + AUX + r"(?=[가-힣])", line):
            whole = m.group(1) + m.group(3)
            if any(whole.startswith(c) or c in whole for c in AUX_COMPOUNDS):
                continue
            if inside(m.start(), spans):
                continue
            if MUST_SPACE_MAIN.search(m.group(1)) or (not m.group(2) and (
                    AUX_BAD_HA.match(line, m.start()) or AUX_BAD_COMPOUND.match(line, m.start()))):
                continue  # 반드시 띄어 쓰는 경우는 허용 표기와의 혼용 계산에 넣지 않는다(붙여 쓴 것은 위에서 따로 알림)
            (spaced if m.group(2) else joined).append((i, m.group(0)))
    if spaced and joined:
        minority, majority, label = (joined, spaced, "붙여 씀") if len(joined) <= len(spaced) else (spaced, joined, "띄어 씀")
        target = "띄어 쓰기" if majority is spaced else "붙여 쓰기"
        for i, s in minority:
            out.append(Finding(i, "통일", "보조 용언 혼용", s, f"문서 다수({len(majority)}곳)가 {target}", "한글 맞춤법 제47항 — 띄어 씀 원칙, 붙여 씀 허용"))

    # 16) 같은 글머리표 목록 안에서 끝 마침표 혼용(기호 종류가 같은 연속 항목을 한 목록으로 본다)
    def marker(line: str):
        m = re.match(r"\s*([-*•·]|\d+[.)]|[가-하][.)]|\(\d+\)|\d+\))\s+", line)
        if not m:
            return None
        k = m.group(1)
        indent = len(line) - len(line.lstrip())
        if k in "-*•·":
            return (indent, "dash")
        if k[0].isdigit():
            return (indent, "num")
        if k[0] == "(":
            return (indent, "paren")
        return (indent, "hangul")

    def judge(block):
        items = []
        for i, ln in block:
            t = mask(ln).rstrip()
            if re.search(r"\d\.$", t) or re.search(r"\.\)$", t) or t.endswith(("_", "**", ":", "：")):
                continue  # 날짜·숫자·코드로 끝나거나 하위 목록의 제목인 항목은 판단하지 않음
            if not t.endswith(".") and re.search(r"(다|요|까|오|죠)[\"”'’)]?$", t) \
                    and not re.sub(r"[\"”'’)]$", "", t).endswith(NOUN_LIKE_END):
                out.append(Finding(i, "높음", "서술문 끝 마침표", tail(t), "마침표 찍기",
                                   "문장 부호 1.(1) — 서술어로 끝나는 문장에는 마침표를 찍음(생략 허용은 명사형으로 끝날 때만)"))
                continue  # 오류로 따로 알렸으므로 혼용 계산에서 뺀다
            items.append((i, t, t.endswith(".")))
        if len(items) < 2:
            return
        n_dot = sum(e for _, _, e in items)
        if 0 < n_dot < len(items):
            major_dot = n_dot >= len(items) - n_dot
            for i, t, e in items:
                if e != major_dot:
                    out.append(Finding(i, "통일", "목록 끝 마침표 혼용", tail(t), "같은 목록의 다른 항목과 맞춤(" + ("마침표 찍기" if major_dot else "마침표 빼기") + ")", "문장 부호 1.(1) 붙임 2 — 찍음 원칙, 생략 허용"))

    block, cur = [], None
    for i, line in enumerate(lines, start=1):
        k = marker(line)
        if k is not None and k == cur:
            block.append((i, line))
            continue
        judge(block)
        block, cur = ([(i, line)], k) if k is not None else ([], None)
    judge(block)

    # 17) 뜻에 따라 구별하는 말: 낱말마다 문서 안 첫 자리(인용문 밖 우선) 하나만 알린다
    for desc, members in PAIRS:
        for name, pat in members:
            hits = []  # (줄, 조각, 인용문 안인지)
            for i, raw in enumerate(lines, start=1):
                line = mask(raw)
                spans = quote_spans(line)
                hits += [(i, m.group(0), inside(m.start(), spans)) for m in re.finditer(pat, line)]
            if not hits:
                continue
            i, piece, q = next((h for h in hits if not h[2]), hits[0])
            more = f", 문서 안 {len(hits)}곳" if len(hits) > 1 else ""
            out.append(Finding(i, "확인", "뜻 구별어", piece, f"문맥 확인: {desc}{more}",
                               "『표준국어대사전』 — 뜻에 따라 구별해 씀", q))

    # 같은 위치에서 중복된 후보 정리
    seen, uniq = set(), []
    for f in out:
        key = (f.line, f.kind, f.found)
        if key not in seen:
            seen.add(key)
            uniq.append(f)
    return sorted(uniq, key=lambda f: (f.line, f.level))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", help="검사할 파일 경로(표준 입력은 -)")
    parser.add_argument("--json", action="store_true", help="JSON으로 출력")
    parser.add_argument("--split", action="store_true",
                        help="'#'으로 시작하는 제목 줄마다 별개 문서로 보고 통일 여부를 따로 판단(여러 문서를 한 파일에 모았을 때)")
    args = parser.parse_args()
    text = sys.stdin.read() if args.path == "-" else open(args.path, encoding="utf-8").read()
    if args.split:
        findings, offset, parts = [], 0, re.split(r"(?m)^(?=#{1,3} )", text)
        for part in parts:
            for f in check(part):
                f.line += offset
                findings.append(f)
            offset += part.count("\n")
    else:
        findings = check(text)
    if args.json:
        print(json.dumps([asdict(f) for f in findings], ensure_ascii=False, indent=1))
        return
    if not findings:
        print("후보 없음")
        return
    for f in findings:
        q = " [인용문 안: 고치지 않음]" if f.in_quote else ""
        print(f"{f.line}행 [{f.level}] {f.kind}: {f.found!r} → {f.suggest} ({f.basis}){q}")
    print(f"\n후보 {len(findings)}개 (높음 {sum(f.level == '높음' for f in findings)}, 확인 {sum(f.level == '확인' for f in findings)}, 통일 {sum(f.level == '통일' for f in findings)})")


if __name__ == "__main__":
    main()
