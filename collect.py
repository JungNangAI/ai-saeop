# 보조금24(대한민국 공공서비스 정보)에서 AI 관련 사업만 골라 ai_saeop.json 으로 저장합니다.
# 글을 새로 지어내지 않고, 기관이 등록한 내용을 그대로 옮깁니다.
import json, os, re, sys, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta

KEY = os.environ.get("GOV24_KEY", "").strip()
BASE = os.environ.get("GOV24_BASE", "https://api.odcloud.kr/api")
# 사업 이름과 목적 요약에서 찾는 낱말. 국가 사업은 이 두 칸만 보고, 서울시·중랑구 사업은 지원 내용 칸까지 봅니다.
WORDS = re.compile(r"인공지능|(?<![A-Za-z])AI(?![A-Za-z])|챗봇|생성형|디지털배움터|디지털 역량|디지털 전환|스마트상점|정보화교육|정보화 교육")
SKIP = re.compile(r"방역|가축|양계|돼지|축산|조류|시료채취")   # 조류인플루엔자(AI), 인공수정(AI) 같은 것 거르기
KEEP = ["서비스명", "서비스목적요약", "지원대상", "지원내용", "신청기한", "신청방법",
        "전화문의", "소관기관명", "부서명", "상세조회URL", "수정일시"]

def region(row):
    """국가 / 서울시 / 중랑구 중 어디 사업인지. 다른 지역이면 None."""
    name = (row.get("소관기관명") or "").strip()
    kind = (row.get("소관기관유형") or "").strip()
    if "중랑구" in name:
        return "중랑구"
    if name.startswith("서울특별시") and not name.endswith("구"):
        return "서울시"
    if kind in ("중앙행정기관", "공공기관"):
        return "국가"
    return None

def fetch(page, per=500):
    q = urllib.parse.urlencode({"page": page, "perPage": per, "returnType": "JSON", "serviceKey": KEY})
    with urllib.request.urlopen(f"{BASE}/gov24/v3/serviceList?{q}", timeout=60) as r:
        return json.load(r)

def main():
    if not KEY:
        sys.exit("열쇠가 없습니다. GOV24_KEY 를 먼저 넣어 주세요.")
    rows, page = [], 1
    while True:
        d = fetch(page)
        got = d.get("data") or []
        rows += got
        print(f"{page}쪽: {len(got)}건 (전체 {d.get('totalCount')}건 중 {len(rows)}건 읽음)")
        if not got or len(rows) >= int(d.get("totalCount") or 0):
            break
        page += 1
    items = []
    for row in rows:
        where = region(row)
        fields = ("서비스명", "서비스목적요약") if where == "국가" else ("서비스명", "서비스목적요약", "지원내용")
        text = " ".join(str(row.get(k) or "") for k in fields)
        if where and WORDS.search(text) and not SKIP.search(text):
            item = {"기관구분": where}
            item.update({k: (row.get(k) or "") for k in KEEP})
            items.append(item)
    items.sort(key=lambda x: (["중랑구", "서울시", "국가"].index(x["기관구분"]), x["서비스명"]))
    now = datetime.now(timezone(timedelta(hours=9))).strftime("%Y. %m. %d. %H:%M")
    out = {"확인한때": now, "출처": "행정안전부 대한민국 공공서비스(혜택) 정보", "읽은건수": len(rows), "사업": items}
    with open("ai_saeop.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"끝. 전체 {len(rows)}건 중 AI 관련 {len(items)}건을 ai_saeop.json 에 담았습니다.")
    for w in ("중랑구", "서울시", "국가"):
        print(f"  {w}: {sum(1 for i in items if i['기관구분'] == w)}건")

if __name__ == "__main__":
    main()
