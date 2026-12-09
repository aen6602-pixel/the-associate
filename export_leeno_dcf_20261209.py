"""리노공업(058470) DCF Valuation — 2026-12-09 기준 산출물 엑셀.

구성(한 파일, 시트 순서):
  1 WACC Build-up        Rf·β 3경로·ERP·Ke·Kd·세율·D/(D+E)·WACC 를 수식으로 펼침
  2 가정 Build-up         FY2021~FY2025 실적 드라이버 + 증권사 추정치 + 채택 경로
  3 시나리오·역산진단     Bear/Base/Bull + 현재가/목표가 역산 진단
  4~ P&L and FCF / Debt Schedule / Depreciation Schedule / DCF Valuation /
     Assumption Summary / 출처   (excel.exporters.dcf_full_workbook 생성분)

파란 글씨 = 입력(셀 주석에 출처), 검정 글씨 = 수식. 가정을 바꾸면 수식이 따라 움직인다.
"""
from __future__ import annotations

import os
from io import BytesIO

from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill, Border, Side

from excel import exporters

OUT_DIR = os.path.join(os.path.dirname(__file__), "output")
os.makedirs(OUT_DIR, exist_ok=True)

BLUE = Font(color="0000CC")
BLACK = Font(color="000000")
BOLD = Font(bold=True)
TITLE = Font(bold=True, size=14)
SUB = Font(italic=True, color="C00000")
NOTE = Font(italic=True, size=9, color="808080")
SECT = PatternFill("solid", fgColor="D9E1F2")
HDR_FILL = PatternFill("solid", fgColor="1F3864")
HDR_FONT = Font(bold=True, color="FFFFFF")
_T = Side(style="thin", color="BFBFBF")
BORDER = Border(left=_T, right=_T, top=_T, bottom=_T)

# ── 밸류에이션 기준일 ─────────────────────────────────────────────
VAL_DATE = "2026-12-09"

# ── DCF 기본안 가정(본문 답변과 동일) ─────────────────────────────
WACC = 8.49
NET_DEBT = -85_089_436_387
GROWTH = [12.7, 18.0, 10.0, 6.0, 4.0]
MARGIN = [48.3, 48.0, 46.5, 45.5, 45.0]
DA_PCT = 4.5
CAPEX_PCT = 8.0
NWC_PCT = 16.24
G_TERM = 2.0
YEARS = 5


def _cm(source, tier, as_of, url, note=None):
    lines = [f"출처: {source}", f"등급: {tier}"]
    if as_of:
        lines.append(f"기준: {as_of}")
    if url:
        lines.append(f"URL: {url}")
    if note:
        lines.append(f"비고: {note}")
    c = Comment("\n".join(lines), "SKSQ Valuation Agent")
    c.width, c.height = 360, 180
    return c


def inp(ws, row, col, value, fmt="#,##0.0000", comment=None):
    c = ws.cell(row, col, value)
    c.font = BLUE
    c.number_format = fmt
    c.border = BORDER
    if comment is not None:
        c.comment = comment
    return c


def frm(ws, row, col, formula, fmt="0.00%", bold=False):
    c = ws.cell(row, col, formula)
    c.font = BOLD if bold else BLACK
    c.number_format = fmt
    c.border = BORDER
    return c


def lab(ws, row, text, col=1, bold=False):
    c = ws.cell(row, col, text)
    if bold:
        c.font = BOLD
    return c


def section(ws, row, text):
    ws.cell(row, 1, text).font = BOLD
    for col in range(1, 7):
        ws.cell(row, col).fill = SECT


def note(ws, row, text):
    ws.cell(row, 1, text).font = NOTE


# ══════════════════════════════════════════════════════════════════
def build() -> str:
    raw, fname = exporters.dcf_full_workbook(
        "리노공업", wacc_pct=WACC, net_debt=NET_DEBT,
        revenue_growth_pct=GROWTH, ebit_margin_pct=MARGIN,
        da_pct=DA_PCT, capex_pct=CAPEX_PCT, nwc_pct=NWC_PCT,
        terminal_growth_pct=G_TERM, forecast_years=YEARS)
    wb = load_workbook(BytesIO(raw))

    # ── 시트 1: WACC Build-up ────────────────────────────────────
    ws = wb.create_sheet("WACC Build-up", 0)
    for col, w in {"A": 36, "B": 16, "C": 14, "D": 46, "E": 20, "F": 16}.items():
        ws.column_dimensions[col].width = w
    ws.cell(1, 1, "리노공업(058470) WACC Build-up").font = TITLE
    ws.cell(2, 1, f"Valuation Date {VAL_DATE} · 파란 글씨=입력(셀 주석에 출처) / 검정=수식").font = SUB

    for i, h in enumerate(["항목", "값", "단위", "산출 근거 / 출처", "기준일", "등급"], 1):
        c = ws.cell(4, i, h)
        c.fill, c.font = HDR_FILL, HDR_FONT

    section(ws, 5, "① 무위험수익률 · 시장 프리미엄")
    lab(ws, 6, "무위험수익률 Rf (국고채 10Y)")
    inp(ws, 6, 2, 3.843 / 100, "0.000%",
        _cm("한국은행 ECOS (817Y002/010210000)", "공식(정부·중앙은행)", "2026-12-08",
            "https://ecos.bok.or.kr/"))
    ws.cell(6, 3, "%")
    ws.cell(6, 4, "ECOS 국고채 10년 유통수익률")
    ws.cell(6, 5, "2026-12-08")
    ws.cell(6, 6, "authoritative")

    lab(ws, 7, "주식위험프리미엄 ERP (Korea)")
    inp(ws, 7, 2, 4.8691 / 100, "0.000%",
        _cm("Damodaran ctryprem.xlsx", "참조(업계표준 데이터셋)", "2026-01-01",
            "https://pages.stern.nyu.edu/~adamodar/pc/datasets/ctryprem.xlsx",
            "Moody's rating Aa2"))
    ws.cell(7, 3, "%")
    ws.cell(7, 4, "Damodaran Regional breakdown · Korea")
    ws.cell(7, 5, "2026-01")
    ws.cell(7, 6, "reference")

    section(ws, 9, "② 베타 — 세 경로를 모두 산출하고 하나를 채택")
    for i, h in enumerate(["경로", "βL", "", "산출 내역", "기준일", "채택"], 1):
        c = ws.cell(10, i, h)
        c.fill, c.font = HDR_FILL, HDR_FONT
    lab(ws, 11, "(a) 회귀베타 — 리노공업 주가")
    inp(ws, 11, 2, 0.9544, "0.0000",
        _cm("계산엔진(engines.beta) · 네이버 금융(KRX 시세)", "계산(엔진)", "2026-12-01",
            "https://m.stock.naver.com/domestic/stock/058470/total",
            "KOSPI 대비 월봉 5년 OLS, n=60, R² 0.305, t 5.04. raw β 0.9316 → Blume 조정 0.9544"))
    ws.cell(11, 4, "KOSPI 월봉 5년 OLS(n=60), R² 0.305, t 5.04, raw 0.9316 → Blume 0.9544")
    ws.cell(11, 5, "2026-12-01")
    ws.cell(11, 6, "★ 채택").font = BOLD

    lab(ws, 12, "(b) Peer bottom-up — 4개사 βU 중앙값")
    inp(ws, 12, 2, 0.9993, "0.0000",
        _cm("계산엔진(engines.beta · peer bottom-up)", "계산(엔진)", "2026-12-01",
            "(computed: Peer 회귀베타 → Hamada 무차입화 → 대상 D/E 재레버리지)",
            "티에스이 βU 1.044 / 샘씨엔에스 0.954 / 한미반도체 1.259 / 넥스틴 0.812 "
            "→ 중앙값 0.9993, 대상 D/E 0.0 로 재레버리지. R²<0.3 인 7개사 제외"))
    ws.cell(12, 4, "티에스이·샘씨엔에스·한미반도체·넥스틴 (R²<0.3 인 7개사 제외)")
    ws.cell(12, 5, "2026-12-01")
    ws.cell(12, 6, "교차검증")

    lab(ws, 13, "(c) Damodaran 산업베타 (Semiconductor Equip, emerging)")
    inp(ws, 13, 2, 1.9686, "0.0000",
        _cm("Damodaran betaemerg.xls", "참조(업계표준 데이터셋)", "2026-01-05",
            "https://pages.stern.nyu.edu/~adamodar/pc/datasets/betaemerg.xls",
            "βU 1.9686, 표본 300개사. 리노공업 D/E≈0 이므로 재레버리지해도 βL=βU"))
    ws.cell(13, 4, "βU 1.9686 (표본 300개사) · D/E≈0 → βL=βU. 회귀·Peer 대비 2배로 괴리")
    ws.cell(13, 5, "2026-01-05")
    ws.cell(13, 6, "미채택")
    note(ws, 14, "회귀 0.95 / Peer 1.00 두 경로가 수렴 → 회귀베타 채택. 산업베타(1.97)는 글로벌 장비주 "
                 "표본이라 캡티브성 소모품(프로브) 사업모델과 어긋나 미채택.")

    section(ws, 16, "③ 타인자본비용 · 자본구조")
    lab(ws, 17, "세전 Kd — 시장(신규 조달금리)")
    inp(ws, 17, 2, 4.355 / 100, "0.000%",
        _cm("한국은행 ECOS 회사채(3년, AA-) 유통수익률", "공식(중앙은행)", "2026-12-08",
            "https://ecos.bok.or.kr/",
            "이자보상배율 27,254배 → AA- 구간. 국고채3Y 3.682% 대비 스프레드 +0.67%p"))
    ws.cell(17, 4, "ECOS 회사채(3Y, AA-). 이자보상배율 27,254배 → AA- 구간")
    ws.cell(17, 5, "2026-12-08")
    ws.cell(17, 6, "authoritative")

    lab(ws, 18, "세전 Kd — 실효(교차검증용, WACC 미투입)")
    inp(ws, 18, 2, 5.73 / 100, "0.000%",
        _cm("계산엔진(engines.dcf_inputs) · DART", "계산(엔진)", "FY2025",
            "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260318000182",
            "이자비용 6,494,324 ÷ IBD 113,376,022 = 5.73%. 리스부채뿐이라 모수가 극히 작다"))
    ws.cell(18, 4, "이자비용 6,494,324원 ÷ IBD 113,376,022원. 모수가 리스부채뿐이라 참고치")
    ws.cell(18, 5, "FY2025")
    ws.cell(18, 6, "computed")

    lab(ws, 19, "법정 한계세율 (계속가치용)")
    inp(ws, 19, 2, 26.4 / 100, "0.00%",
        _cm("Damodaran ctryprem.xlsx (Korea)", "참조", "2026-01-01",
            "https://pages.stern.nyu.edu/~adamodar/pc/datasets/ctryprem.xlsx",
            "법인세 + 지방소득세"))
    ws.cell(19, 4, "법인세+지방소득세. Kd 세후환산·계속가치에 사용")
    ws.cell(19, 5, "2026-01")
    ws.cell(19, 6, "reference")

    lab(ws, 20, "유효세율 (예측기간용)")
    inp(ws, 20, 2, 22.41 / 100, "0.00%",
        _cm("계산엔진(engines.dcf_inputs) · DART", "계산(엔진)", "FY2025",
            "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260318000182",
            "3개년 중앙값. 2025 22.41% / 2024 22.70% / 2023 22.02%"))
    ws.cell(20, 4, "법인세비용 ÷ 세전이익 3개년 중앙값 (2025 22.41 / 2024 22.70 / 2023 22.02)")
    ws.cell(20, 5, "FY2025")
    ws.cell(20, 6, "computed")

    lab(ws, 21, "이자발생부채 IBD (리스부채 전액)")
    inp(ws, 21, 2, 113_376_022, "#,##0",
        _cm("DART 사업보고서 FY2025 주석 12 리스", "공식(금융감독원)", "FY2025",
            "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260318000182",
            "단기차입금 0 + 장기차입금·사채 0 + 리스부채 113,376,022"))
    ws.cell(21, 4, "단기차입금 0 + 장기차입금·사채 0 + 리스부채 113,376,022 (무차입 기업)")
    ws.cell(21, 5, "FY2025")
    ws.cell(21, 6, "authoritative")

    lab(ws, 22, "시가총액 E")
    inp(ws, 22, 2, 3_978_300_000_000, "#,##0",
        _cm("네이버 금융(KRX 시세)", "공식(거래소)", VAL_DATE,
            "https://m.stock.naver.com/domestic/stock/058470/total",
            "종가 52,200원 × 유통보통주 76,212,644주"))
    ws.cell(22, 4, "종가 52,200원 × 유통보통주 76,212,644주 (KRX 시총 ÷ 종가로 역산)")
    ws.cell(22, 5, VAL_DATE)
    ws.cell(22, 6, "authoritative")

    lab(ws, 23, "D/(D+E) — spot (채택)")
    frm(ws, 23, 2, "=B21/(B21+B22)", "0.0000%", bold=True)
    ws.cell(23, 4, "IBD ÷ (IBD + 시가총액). 리노공업은 사실상 무차입 → 0.003%")
    ws.cell(23, 6, "★ 채택").font = BOLD
    lab(ws, 24, "D/(D+E) — Damodaran 산업 median (참고)")
    inp(ws, 24, 2, 0.1246, "0.00%",
        _cm("Damodaran waccemerg.xls (Semiconductor Equip, emerging)", "참조", "2026-01-05",
            "https://pages.stern.nyu.edu/~adamodar/pc/datasets/waccemerg.xls",
            "표본 300개사 시장가치 기준. 이 구조를 쓰면 WACC 7.83%"))
    ws.cell(24, 4, "산업 target 12.46% 적용 시 WACC 7.83% (주당가치는 올라감) — 미채택")
    ws.cell(24, 6, "미채택")
    note(ws, 25, "리노공업은 차입금 0·리스부채 1.1억뿐인 무차입 순현금 기업이다. 레버리지를 올릴 계획이 "
                 "공시된 바 없어 산업 target 을 쓰면 실재하지 않는 세금방패를 반영하게 된다 → spot 채택(보수적).")

    section(ws, 27, "④ WACC 조립")
    lab(ws, 28, "자기자본비용 Ke = Rf + β × ERP")
    frm(ws, 28, 2, "=B6+B11*B7", "0.000%", bold=True)
    ws.cell(28, 4, "=Rf 3.843% + β 0.9544 × ERP 4.8691%")
    lab(ws, 29, "세후 Kd = Kd × (1 − 한계세율)")
    frm(ws, 29, 2, "=B17*(1-B19)", "0.000%")
    ws.cell(29, 4, "=4.355% × (1 − 26.4%)")
    lab(ws, 30, "자기자본 비중 E/(D+E)")
    frm(ws, 30, 2, "=1-B23", "0.0000%")
    lab(ws, 31, "WACC = E/(D+E)×Ke + D/(D+E)×Kd(세후)", bold=True)
    frm(ws, 31, 2, "=B30*B28+B23*B29", "0.000%", bold=True)
    ws.cell(31, 4, "DCF 할인율로 투입한 값 (8.49%)").font = BOLD

    section(ws, 33, "⑤ 영구성장률 g")
    lab(ws, 34, "채택 g")
    inp(ws, 34, 2, 2.0 / 100, "0.00%",
        _cm("계산엔진(engines.dcf_inputs) 권장값", "계산(엔진)", "2026-12-08", None,
            "장기 물가+실질성장 수준. 상한(국고채10Y 3.843%)을 g 로 쓰지 않는다"))
    ws.cell(34, 4, "권장값. 상한은 국고채10Y 3.843% 이나 상한을 g 로 쓰지 않음")
    lab(ws, 35, "WACC − g 스프레드")
    frm(ws, 35, 2, "=B31-B34", "0.000%")
    ws.cell(35, 4, "6.49%p — TV 가 EV 를 지배하지 않을 만큼의 여유")

    note(ws, 37, "외부 데이터(바꾸면 안 되는 값): Rf · ERP · 세율 · 회사채수익률 · 시가총액 · IBD")
    note(ws, 38, "선택의 결과(바꿔볼 수 있는 값): β 경로(B11/B12/B13 중 택1) · 자본구조(B23/B24) · g(B34)")

    # ── 시트 2: 가정 Build-up ────────────────────────────────────
    ws = wb.create_sheet("가정 Build-up", 1)
    for col, w in {"A": 34, "B": 15, "C": 15, "D": 15, "E": 15, "F": 15,
                   "G": 15, "H": 15, "I": 15, "J": 15, "K": 15}.items():
        ws.column_dimensions[col].width = w
    ws.cell(1, 1, "리노공업 DCF 가정 Build-up").font = TITLE
    ws.cell(2, 1, "파란 글씨=공시/시장 실적치 및 증권사 추정 / 검정=채택 경로").font = SUB

    hist_years = ["FY2021", "FY2022", "FY2023", "FY2024", "FY2025"]
    rev = [280_166_833_067, 322_422_803_089, 255_573_034_656,
           278_186_189_427, 372_534_084_608]
    gr = [None, 15.08, -20.73, 8.85, 33.92]
    mg = [41.80, 42.38, 44.75, 44.65, 47.51]
    capex = [16.18, 5.70, 27.01, 4.32, 16.17]
    nwc = [15.1, 14.8, 16.2, 21.4, 16.8]

    section(ws, 4, "Ⅰ. 과거 실적 드라이버 (DART 사업보고서, 접수 2026-03-18)")
    for i, y in enumerate(hist_years):
        c = ws.cell(5, 2 + i, y)
        c.fill, c.font = HDR_FILL, HDR_FONT
    ws.cell(5, 7, "5개년 평균/중앙값").fill = HDR_FILL
    ws.cell(5, 7).font = HDR_FONT

    dart_cm = _cm("DART (금융감독원) 사업보고서", "공식(금융감독원)", "FY2025",
                  "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260318000182",
                  "접수일 2026-03-18 · corp_code 00369657")
    lab(ws, 6, "매출액 (원)")
    for i, v in enumerate(rev):
        inp(ws, 6, 2 + i, v, "#,##0", dart_cm if i == 4 else None)
    lab(ws, 7, "매출성장률 YoY")
    for i, v in enumerate(gr):
        if v is not None:
            inp(ws, 7, 2 + i, v / 100, "0.0%")
    frm(ws, 7, 7, "=AVERAGE(C7:F7)", "0.0%")
    ws.cell(7, 8, "← YoY 산술평균 9.28% · CAGR(21→25) 7.38%").font = NOTE
    lab(ws, 8, "영업이익률")
    for i, v in enumerate(mg):
        inp(ws, 8, 2 + i, v / 100, "0.0%")
    frm(ws, 8, 7, "=AVERAGE(B8:F8)", "0.0%")
    lab(ws, 9, "CAPEX / 매출")
    for i, v in enumerate(capex):
        inp(ws, 9, 2 + i, v / 100, "0.0%")
    frm(ws, 9, 7, "=AVERAGE(B9:F9)", "0.0%")
    ws.cell(9, 8, "← 13.88%. FY2023·FY2025 는 부산 신공장 토지·건설중인자산").font = NOTE
    lab(ws, 10, "NWC 수준 / 매출")
    for i, v in enumerate(nwc):
        inp(ws, 10, 2 + i, v / 100, "0.0%")
    frm(ws, 10, 7, "=MEDIAN(B10:F10)", "0.0%")
    lab(ws, 11, "D&A (원)")
    inp(ws, 11, 5, 13_393_553_340, "#,##0",
        _cm("DART 사업보고서 FY2025 주석 '비용의 성격별 분류'", "공시원문(직접 읽음)", "FY2024",
            "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260318000182",
            "'감가상각비, 무형자산상각비 및 손상차손 13,393,553,340'(전기)"))
    inp(ws, 11, 6, 13_213_218_446, "#,##0",
        _cm("DART 사업보고서 FY2025 주석 '비용의 성격별 분류'", "공시원문(직접 읽음)", "FY2025",
            "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260318000182",
            "'감가상각비, 무형자산상각비 및 손상차손 13,213,218,446'(당기). "
            "XBRL 자동추출 실패 → 공시원문에서 직접 인용(parsed_authoritative)"))
    lab(ws, 12, "D&A / 매출")
    frm(ws, 12, 5, "=E11/E6", "0.0%")
    frm(ws, 12, 6, "=F11/F6", "0.0%")
    note(ws, 13, "D&A 는 현금흐름표·XBRL 에서 자동 추출되지 않아 사업보고서 주석 '비용의 성격별 분류' 에서 "
                 "직접 읽었다(문서ID 20260318000182). 추정치가 아니라 공시원문 값이다.")

    section(ws, 15, "Ⅱ. 증권사 추정치 (2026-12-09 기준 공개 리포트)")
    for i, h in enumerate(["증권사 / 발행일", "FY2026E 매출(억원)", "FY2026E 영업이익(억원)",
                           "FY2027E 매출(억원)", "FY2027E 영업이익(억원)", "FY2027E EPS(원)",
                           "목표주가(원)"], 1):
        c = ws.cell(16, i, h)
        c.fill, c.font = HDR_FILL, HDR_FONT
    brokers = [
        ("LS증권 (2026-11)", 4199, 2030, None, None, None, None),
        ("신한투자증권 (2026-11-25)", None, None, None, None, None, 78_000),
        ("DS투자증권 (2026-10)", None, None, None, 2443, 2773, 100_000),
        ("삼성증권 (2026-05)", None, None, None, None, 3013, 150_000),
        ("하나증권 (2026-04-06)", None, None, 5149, 2549, 2867, 170_000),
        ("메리츠증권 (2026-02-11)", None, None, 4961, 2384, 2689, None),
    ]
    for r, row in enumerate(brokers, 17):
        ws.cell(r, 1, row[0])
        for i, v in enumerate(row[1:], 2):
            if v is not None:
                inp(ws, r, i, v, "#,##0")
    note(ws, 24, "출처: 각 증권사 리포트 PDF / 네이트뉴스 리포트 브리핑 (2026-02 ~ 2026-11). "
                 "FnGuide 공식 컨센서스 평균은 확보하지 못했다 — 위는 개별 리포트 값이다.")
    note(ws, 25, "⚠️ 목표주가는 모두 Target P/E 36~43배 방식이다. 본 DCF 와 평가방법이 다르므로 "
                 "직접 비교하지 말고, 아래 '역산 진단' 으로 그 가격이 요구하는 가정을 본다.")

    section(ws, 27, "Ⅲ. DCF 채택 경로 (compute_dcf 투입값)")
    for i, h in enumerate(["항목", "Y1 FY2026E", "Y2 FY2027E", "Y3 FY2028E",
                           "Y4 FY2029E", "Y5 FY2030E", "근거"], 1):
        c = ws.cell(28, i, h)
        c.fill, c.font = HDR_FILL, HDR_FONT
    lab(ws, 29, "매출성장률")
    for i, v in enumerate(GROWTH):
        inp(ws, 29, 2 + i, v / 100, "0.0%")
    ws.cell(29, 7, "Y1=LS증권 FY2026E 4,199억(+12.7%), Y2=컨센 4,961~5,149억(+18%), "
                   "Y3~Y5 는 명목GDP(3.5%) 쪽으로 수렴")
    lab(ws, 30, "영업이익률")
    for i, v in enumerate(MARGIN):
        inp(ws, 30, 2 + i, v / 100, "0.0%")
    ws.cell(30, 7, "Y1=LS 2,030/4,199=48.3%, Y2=컨센 48%, 이후 5개년 평균 44.2% 쪽으로 하향")
    lab(ws, 31, "D&A / 매출")
    for i in range(5):
        inp(ws, 31, 2 + i, DA_PCT / 100, "0.0%")
    ws.cell(31, 7, "FY2025 실적 3.55% → 부산 신공장(건설중인자산 1,295억) 가동 시 상승 반영해 4.5%")
    lab(ws, 32, "CAPEX / 매출")
    for i in range(5):
        inp(ws, 32, 2 + i, CAPEX_PCT / 100, "0.0%")
    ws.cell(32, 7, "5개년 평균 13.9% 는 토지·신공장 일회성 포함. 유지보수 수준 4~6% 와 "
                   "잔여 증설분의 중간값으로 8.0%")
    lab(ws, 33, "ΔNWC = Δ매출 × (NWC/매출)")
    for i in range(5):
        inp(ws, 33, 2 + i, NWC_PCT / 100, "0.0%")
    ws.cell(33, 7, "5개년 중앙값 16.24% (회전율 유지 전제)")
    lab(ws, 34, "예측기간 세율")
    for i in range(5):
        inp(ws, 34, 2 + i, 22.41 / 100, "0.00%")
    ws.cell(34, 7, "유효세율 3개년 중앙값. 계속가치는 한계세율 26.4%")

    note(ws, 36, "⚠️ 엔진 가정 정합성 경고: 성장률 평균 10.1% 와 영업이익률 평균 46.7% 를 둘 다 과거 "
                 "상위 구간으로 잡았다 — 성장과 수익성이 동시에 최선인 국면을 5년 가정하는 셈이다. "
                 "Y1·Y2 는 증권사 추정치, Y3~Y5 는 수렴 경로로 깔아 완화했으나 여전히 낙관 쪽이다.")

    # ── 시트 3: 시나리오·역산진단 ───────────────────────────────
    ws = wb.create_sheet("시나리오·역산진단", 2)
    for col, w in {"A": 32, "B": 20, "C": 20, "D": 20, "E": 60}.items():
        ws.column_dimensions[col].width = w
    ws.cell(1, 1, "리노공업 DCF — 시나리오 범위 및 역산 진단").font = TITLE
    ws.cell(2, 1, f"Valuation Date {VAL_DATE} · 현재가 52,200원 (KRX 종가)").font = SUB

    section(ws, 4, "Ⅰ. 시나리오 3종 (성장·마진 델타만 변경)")
    for i, h in enumerate(["구분", "Bear", "Base", "Bull"], 1):
        c = ws.cell(5, i, h)
        c.fill, c.font = HDR_FILL, HDR_FONT
    rows = [
        ("성장률 델타", "-4.0%p", "기준", "+3.0%p"),
        ("마진 델타", "-3.0%p", "기준", "+2.0%p"),
    ]
    for r, row in enumerate(rows, 6):
        for i, v in enumerate(row, 1):
            ws.cell(r, i, v)
    lab(ws, 8, "Enterprise Value (원)")
    for i, v in enumerate([1_996_010_650_765, 2_488_783_085_733, 2_907_867_140_789], 2):
        inp(ws, 8, i, v, "#,##0")
    lab(ws, 9, "Equity Value (원)")
    for i, v in enumerate([2_081_100_087_152, 2_573_872_522_120, 2_992_956_577_176], 2):
        inp(ws, 9, i, v, "#,##0")
    lab(ws, 10, "주당가치 (원)", bold=True)
    for i, v in enumerate([27_421, 33_913, 39_435], 2):
        c = inp(ws, 10, i, v, "#,##0")
        c.font = Font(color="0000CC", bold=True)
    lab(ws, 11, "현재가 52,200원 대비")
    for i in range(2, 5):
        frm(ws, 11, i, f"={chr(64+i)}10/52200-1", "0.0%")
    note(ws, 12, "범위 27,421 ~ 39,435원/주 (Bull/Bear +44%). 확률가중 33,671원(25/50/25)은 참고용 — "
                 "세 시나리오를 다시 하나의 점으로 뭉개는 값이라 결론은 범위로 본다.")

    section(ws, 14, "Ⅱ. 기본안 검증 블록 (engines.reality_check 자동 산출)")
    for i, h in enumerate(["지표", "값", "해석"], 1):
        c = ws.cell(15, i, h)
        c.fill, c.font = HDR_FILL, HDR_FONT
    checks = [
        ("시가 대비 프리미엄", "-35.2%", "기본안이 현재가보다 35% 낮다"),
        ("내재 진입 EV/EBITDA", "11.2x", "DCF 가 함축하는 현재 배수"),
        ("시장 EV/EBITDA (동일 분모)", "17.6x", "시장이 실제로 매기는 배수 — 괴리의 실체"),
        ("내재 청산 EV/EBITDA", "9.2x", "Gordon TV 가 함축하는 종료시점 배수"),
        ("EV 중 TV 비중", "73.2%", "임계치 이내"),
        ("증분 ROIC", "49.0%", "WACC 8.49% 를 크게 상회 — 성장이 가치를 만든다"),
        ("증분 ROIC − WACC", "+40.5%p", "정상"),
    ]
    for r, row in enumerate(checks, 16):
        for i, v in enumerate(row, 1):
            ws.cell(r, i, v)

    section(ws, 24, "Ⅲ. 역산 진단 (reverse DCF) — TARGET-FITTED · NOT A BASE CASE")
    for i, h in enumerate(["목표가", "기본안 대비", "필요 매출성장률(5년)", "과거 실적 밴드", "판정"], 1):
        c = ws.cell(25, i, h)
        c.fill, c.font = HDR_FILL, HDR_FONT
    rd = [
        ("현재가 52,200원", "+54%", "23.9%", "-20.7 ~ +33.9% (평균 9.3%)", "과거 범위 안 — 방어 가능"),
        ("신한 TP 78,000원", "+130%", "36.6%", "-20.7 ~ +33.9% (평균 9.3%, ±1σ 19.6%)",
         "과거 밴드 밖 — 별도 근거 필요"),
    ]
    for r, row in enumerate(rd, 26):
        for i, v in enumerate(row, 1):
            ws.cell(r, i, v)
    note(ws, 28, "⚠️ TARGET-FITTED · NOT A BASE CASE — 목표가에 맞춰 역산한 진단이며 기본안이 아니다. "
                 "이 수치를 밸류에이션 결론으로 인용하지 말 것.")
    note(ws, 29, "두 목표가 모두 '영업이익률만으로는 어떤 값을 넣어도 도달 불가' 로 나왔다 — "
                 "마진이 아니라 성장률이 그 가격을 지탱하는 유일한 레버라는 뜻이다.")

    section(ws, 31, "Ⅳ. 순현금 처리 민감도")
    for i, h in enumerate(["구분", "현금 전액 잉여", "운영현금 매출 2% 제외"], 1):
        c = ws.cell(32, i, h)
        c.fill, c.font = HDR_FILL, HDR_FONT
    lab(ws, 33, "순부채 (원)")
    inp(ws, 33, 2, -85_089_436_387, "#,##0")
    inp(ws, 33, 3, -77_638_754_695, "#,##0")
    lab(ws, 34, "주당가치 영향")
    ws.cell(34, 2, "기본안 33,913원")
    ws.cell(34, 3, "약 -98원 (33,815원)")
    note(ws, 35, "현금 852억 전액을 잉여현금으로 보고 EV 에서 차감했다. 매출의 2%(74.5억)를 운영현금으로 "
                 "묶으면 주당 약 98원 감소 — 결론을 바꾸지 않는다.")

    section(ws, 37, "Ⅴ. 두 엔진 대조 — 헤드라인 vs 엑셀 전체모델")
    for i, h in enumerate(["구분", "compute_dcf (헤드라인)", "엑셀 전체모델 시트", "차이"], 1):
        c = ws.cell(38, i, h)
        c.fill, c.font = HDR_FILL, HDR_FONT
    recon = [
        ("주당가치 (원)", "33,913", "34,052", "+0.4%"),
        ("Enterprise Value (원)", "2,488,783,085,733", "2,509,940,503,842", "+0.8%"),
        ("D&A 처리", "매출의 4.5% 고정", "감가상각 스케줄(182→345억, 4.3%→5.7%)", "스케줄이 더 정밀"),
        ("주식수", "75,895,600 (자기주식 제외)", "76,211,850 (발행주식)", "자기주식 처리 차이"),
        ("순부채 (원)", "-85,089,436,387 (현금−리스부채)", "-85,202,812,409 (현금만)", "리스부채 1.1억"),
        ("TV 비중", "73.2%", "75.7% ⚠️ 경고구간(>75%)", "D&A 경로 차이"),
    ]
    for r, row in enumerate(recon, 39):
        for i, v in enumerate(row, 1):
            ws.cell(r, i, v)
    note(ws, 46, "두 엔진은 독립적으로 조립되며 0.4% 안에서 수렴한다 — 교차검증 통과. 헤드라인은 "
                 "검증블록(reality_check)이 붙는 compute_dcf 값을 쓴다.")
    note(ws, 47, "⚠️ 전체모델 기준 TV 비중 75.7% 로 경고구간(>75%)이다. 5년 예측기간이 짧아 가치의 "
                 "3/4 이 계속가치에서 나온다 — g(2.0%)와 WACC(8.49%)에 결론이 민감하다. "
                 "'DCF Valuation' 시트의 WACC×g 민감도표를 함께 볼 것.")

    # 시트 순서 정리: WACC → 가정 → 시나리오 → 모델 시트 → 출처
    path = os.path.join(OUT_DIR, "리노공업_DCF_Valuation_20261209.xlsx")
    wb.save(path)
    return path


if __name__ == "__main__":
    print("saved:", build())
