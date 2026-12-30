# -*- coding: utf-8 -*-
import sys, os, re, json, datetime, calendar
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lunardate import LunarDate
from data_health import HEALTH
from data_env import ENV
from data_un_cn import UN, CN, CULTURE
from data_more_env import MORE_ENV
from data_more_other import MORE_UN, MORE_CN, MORE_CULTURE, MORE_HEALTH, MORE_THEMES

GITHUB_USER = "yelina123"

YEAR = 2027
CN_NUM = {"一":1,"二":2,"三":3,"四":4,"五":5,"六":6,"日":7,"天":7}
CN_ORD = {"一":1,"二":2,"三":3,"四":4,"五":5,"1":1,"2":2,"3":3,"4":4,"5":5}

def nth_weekday(year, month, nth, wd):
    # wd: 0=Mon..6=Sun
    first = datetime.date(year, month, 1)
    offset = (wd - first.weekday()) % 7
    d = first + datetime.timedelta(days=offset + 7*(nth-1))
    return d if d.month == month else None

def last_weekday(year, month, wd):
    last = datetime.date(year, month, calendar.monthrange(year, month)[1])
    offset = (last.weekday() - wd) % 7
    return last - datetime.timedelta(days=offset)

def solar_from_lunar(year, lmonth, lday):
    d = datetime.date(year, 1, 1)
    end = datetime.date(year, 12, 31)
    while d <= end:
        l = LunarDate.from_solar_date(d.year, d.month, d.day)
        if l.month == lmonth and l.day == lday:
            return d
        d += datetime.timedelta(days=1)
    return None

def resolve(spec):
    """returns (list_of_dates, span_end_or_None, is_theme_only)"""
    spec = spec.strip()
    # 整月主题
    if re.fullmatch(r'\d{1,2}月', spec):
        return [], None, True
    if spec in ('6月下旬', '3月最后一周', '5月最后一周', '9月最后一周'):
        return [], None, True
    # 农历
    m = re.fullmatch(r'(\d{1,2})月(\d{1,2})日（农历）', spec)
    if m:
        d = solar_from_lunar(YEAR, int(m.group(1)), int(m.group(2)))
        return ([d] if d else []), None, False
    # 2027 显式日期（复活节等）
    m = re.fullmatch(r'(\d{1,2})月(\d{1,2})日（2027年）', spec)
    if m:
        return [datetime.date(YEAR, int(m.group(1)), int(m.group(2)))], None, False
    m = re.fullmatch(r'(\d{1,2})月(\d{1,2})日（秋分）', spec)
    if m:
        return [datetime.date(YEAR, int(m.group(1)), int(m.group(2)))], None, False
    # 区间：M月D日-M月D日 或 M月D日-D日
    m = re.fullmatch(r'(\d{1,2})月(\d{1,2})日-(\d{1,2})月(\d{1,2})日', spec)
    if m:
        s = datetime.date(YEAR, int(m.group(1)), int(m.group(2)))
        e = datetime.date(YEAR, int(m.group(3)), int(m.group(4)))
        return [s], e, False
    m = re.fullmatch(r'(\d{1,2})月(\d{1,2})日-(\d{1,2})日', spec)
    if m:
        s = datetime.date(YEAR, int(m.group(1)), int(m.group(2)))
        e = datetime.date(YEAR, int(m.group(1)), int(m.group(3)))
        return [s], e, False
    # 固定 MM-DD
    m = re.fullmatch(r'(\d{2})-(\d{2})', spec)
    if m:
        return [datetime.date(YEAR, int(m.group(1)), int(m.group(2)))], None, False
    # X月第N个周末 -> [周六, 周日]，起始日为主，span 为周日
    m = re.fullmatch(r'(\d{1,2})月第([一二三四五1-5])个周末', spec)
    if m:
        sat = nth_weekday(YEAR, int(m.group(1)), CN_ORD[m.group(2)], 5)
        return ([sat] if sat else []), (sat + datetime.timedelta(days=1) if sat else None), False
    # X月最后一个星期Y
    m = re.fullmatch(r'(\d{1,2})月最后一个星期([一二三四五六日天])', spec)
    if m:
        return [last_weekday(YEAR, int(m.group(1)), CN_NUM[m.group(2)]-1)], None, False
    # X月最后一个自然日
    m = re.fullmatch(r'(\d{1,2})月最后一个自然日', spec)
    if m:
        mo = int(m.group(1))
        return [datetime.date(YEAR, mo, calendar.monthrange(YEAR, mo)[1])], None, False
    # X月第N个星期Y / X月第N个周Y
    m = re.fullmatch(r'(\d{1,2})月第([一二三四五1-5])个周([一二三四五六日天])', spec)
    if m:
        d = nth_weekday(YEAR, int(m.group(1)), CN_ORD[m.group(2)], CN_NUM[m.group(3)]-1)
        return ([d] if d else []), None, False
    # X月第N周 -> 该周周一
    m = re.fullmatch(r'(\d{1,2})月第([一二三四五1-5])周', spec)
    if m:
        d = nth_weekday(YEAR, int(m.group(1)), CN_ORD[m.group(2)], 0)
        return ([d] if d else []), None, False
    # X月最后一周周Y
    m = re.fullmatch(r'(\d{1,2})月最后一周周([一二三四五六日天])', spec)
    if m:
        return [last_weekday(YEAR, int(m.group(1)), CN_NUM[m.group(2)]-1)], None, False
    # X月最后一个周Y
    m = re.fullmatch(r'(\d{1,2})月最后一个周([一二三四五六日天])', spec)
    if m:
        return [last_weekday(YEAR, int(m.group(1)), CN_NUM[m.group(2)]-1)], None, False
    # X月第N个公休日（按周六计，如全国科普日）
    m = re.fullmatch(r'(\d{1,2})月第([一二三四五1-5])个公休日', spec)
    if m:
        d = nth_weekday(YEAR, int(m.group(1)), CN_ORD[m.group(2)], 5)
        return ([d] if d else []), None, False
    # 其他未识别
    return [], None, True

# 清洗重复与不准确的辅助设定
DROP_NAMES = {
    "世界防治麻风病日（国际）",
    "世界骑行日（9月20日说）",
    "世界海龟日（6月16日说）",
    "世界可持续交通日（交通）",
    "国际与世界人民和平共处日",
    "联合国糖尿病日",
    "国际慈善日",
}

RENAME = {
    "世界护林员日": "世界巡护员日（护林员日）",
    "世界巡护员日": "世界巡护员日（护林员日）",
    "世界糖尿病日": "世界糖尿病日（联合国糖尿病日）",
    "世界海事日": "世界海事日",
}
# 世界免疫周 2027 实际日期
PATCH_DATE = {
    "世界免疫周": "4月26日-5月2日",
}
# 分类代码
CATS = {
    "H": {"name": "法定放假", "color": "#e11d48", "bg": "#fff1f2", "border": "#fecdd3"},
    "E": {"name": "环保生态", "color": "#15803d", "bg": "#f0fdf4", "border": "#bbf7d0"},
    "M": {"name": "卫生健康", "color": "#0369a1", "bg": "#f0f9ff", "border": "#bae6fd"},
    "U": {"name": "联合国·国际", "color": "#6d28d9", "bg": "#f5f3ff", "border": "#ddd6fe"},
    "C": {"name": "中国主题日", "color": "#c2410c", "bg": "#fff7ed", "border": "#fed7aa"},
    "F": {"name": "民俗文化", "color": "#a16207", "bg": "#fefce8", "border": "#fef08a"},
}

# 2027 国务院放假安排：国办发明电〔2026〕10号
HOLIDAY_BLOCKS = [
    ("元旦", "01-01", "01-03", 3),
    ("春节", "02-05", "02-13", 9),
    ("清明节", "04-03", "04-05", 3),
    ("劳动节", "05-01", "05-05", 5),
    ("端午节", "06-09", "06-09", 1),
    ("中秋节", "09-15", "09-15", 1),
    ("国庆节", "10-01", "10-07", 7),
]
WORKDAYS = {"01-31", "02-14", "05-08", "09-26", "10-09"}
HOL_MAP = {}
for label, s, e, days in HOLIDAY_BLOCKS:
    sd = datetime.date(YEAR, int(s[:2]), int(s[3:]))
    ed = datetime.date(YEAR, int(e[:2]), int(e[3:]))
    d = sd
    while d <= ed:
        HOL_MAP[d.strftime("%m-%d")] = {"label": label, "days": days, "start": s, "end": e}
        d += datetime.timedelta(days=1)

# 法定假日核心条目（放假分类）
LEGAL_DAYS = [
    ("元旦（法定假日）", "01-01", "国务院", 1949, "1月1日为法定节假日，2027年1月1日-3日连休3天，不调休。", "New Year's Day"),
    ("除夕（法定假日）", "02-05", "国务院", 2024, "农历除夕自2024年起纳入法定假日；2027年2月5日-13日连休9天。", "Chinese New Year's Eve"),
    ("春节（法定假日）", "02-06", "国务院", 1949, "农历正月初一至初三为法定假日，与除夕及周末调休连休9天。", "Spring Festival"),
    ("清明节（法定假日）", "04-05", "国务院", 2008, "2027年4月5日清明，4月3日-5日连休3天，不调休。", "Tomb-Sweeping Day"),
    ("劳动节（法定假日）", "05-01", "国务院", 1949, "5月1日、2日为法定假日，2027年5月1日-5日放假调休共5天。", "Labour Day"),
    ("端午节（法定假日）", "06-09", "国务院", 2008, "农历五月初五，逢周三仅当日放假1天，不调休。", "Dragon Boat Festival"),
    ("中秋节（法定假日）", "09-15", "国务院", 2008, "农历八月十五，逢周三仅当日放假1天，不调休。", "Mid-Autumn Festival"),
    ("国庆节（法定假日）", "10-01", "国务院", 1949, "10月1日-3日为法定假日，2027年10月1日-7日放假调休共7天。", "National Day"),
]

def build_items():
    items = []
    themes = []
    seen = set()
    def add(name, spec, cat, org, year, desc, en):
        name = RENAME.get(name, name)
        if name in DROP_NAMES or not name or not spec:
            return
        spec = PATCH_DATE.get(name, spec)
        dates, span, theme_only = resolve(spec)
        if theme_only or not dates:
            themes.append({"n": name, "rule": spec, "c": cat, "org": org, "desc": desc})
            return
        d = dates[0]
        key = (d.strftime("%m-%d"), name)
        if key in seen:
            return
        seen.add(key)
        items.append({
            "n": name,
            "d": d.strftime("%m-%d"),
            "span": span.strftime("%m-%d") if span else None,
            "rule": spec,
            "c": cat,
            "org": org or "民间 / 行业组织倡议",
            "y": str(year or ""),
            "desc": desc,
            "en": en or "",
            "hol": False,
        })
    for cat, src in [
        ("H", LEGAL_DAYS), ("M", HEALTH), ("E", ENV), ("U", UN), ("C", CN), ("F", CULTURE),
        ("E", MORE_ENV), ("U", MORE_UN), ("C", MORE_CN), ("F", MORE_CULTURE), ("M", MORE_HEALTH),
    ]:
        for row in src:
            add(row[0], row[1], cat, *row[2:])
    # 补充主题月/周
    for n, rule, cat, org, desc in MORE_THEMES:
        if n not in {t["n"] for t in themes}:
            themes.append({"n": n, "rule": rule, "c": cat, "org": org, "desc": desc})
    # 合并同名同日（不同分类时优先非 U、H）
    by_key = {}
    for it in items:
        k = (it["d"], it["n"].replace("（", "(").split("(")[0].strip())
        if k in by_key:
            old = by_key[k]
            # 保留描述更丰富的
            if len(it["desc"]) > len(old["desc"]):
                old["desc"] = it["desc"]
            if not old["org"] or old["org"].startswith("民间"):
                old["org"] = it["org"]
            if it["en"] and not old["en"]:
                old["en"] = it["en"]
            continue
        by_key[k] = it
    final = sorted(by_key.values(), key=lambda x: (x["d"], "HMEUCF".index(x["c"]), x["n"]))
    return final, themes

items, themes = build_items()
print("总条目:", len(items), "主题月/周:", len(themes))
from collections import Counter
print("分类:", Counter(x["c"] for x in items))
print("有节日的天数:", len(set(x["d"] for x in items)))

# 农历映射
lunar_map = {}
d = datetime.date(YEAR, 1, 1)
LUNAR_DAYS = ["初一","初二","初三","初四","初五","初六","初七","初八","初九","初十","十一","十二","十三","十四","十五","十六","十七","十八","十九","二十","廿一","廿二","廿三","廿四","廿五","廿六","廿七","廿八","廿九","三十"]
LUNAR_MONTHS = ["正","二","三","四","五","六","七","八","九","十","冬","腊"]
while d <= datetime.date(YEAR, 12, 31):
    l = LunarDate.from_solar_date(d.year, d.month, d.day)
    lunar_map[d.strftime("%m-%d")] = (LUNAR_MONTHS[l.month-1] + "月" + LUNAR_DAYS[l.day-1], l.day == 1)
    d += datetime.timedelta(days=1)

# 生成 HTML
DATA_JSON = json.dumps({
    "year": YEAR,
    "items": items,
    "themes": themes,
    "lunar": lunar_map,
    "cats": CATS,
    "holidays": HOL_MAP,
    "workdays": sorted(WORKDAYS),
    "blocks": [{"label": a, "start": b, "end": c, "days": e} for a,b,c,e in HOLIDAY_BLOCKS],
}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

HTML = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>2027 全年放假日历 · 节日纪念日大全</title>
<style>
:root{
  --bg:#f4f7f3; --bg2:#eaf1e8; --card:#ffffff; --ink:#17241d; --ink2:#4b5c52;
  --muted:#7b8b82; --line:#e2e9e2; --shadow:0 4px 18px rgba(24,60,38,.06);
  --primary:#1f7a4c; --primary-d:#155c38;
}
*{box-sizing:border-box}
body{margin:0;background:linear-gradient(180deg,var(--bg2) 0%,var(--bg) 260px);color:var(--ink);
 font-family:"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans CJK SC",system-ui,-apple-system,sans-serif;
 line-height:1.5;-webkit-font-smoothing:antialiased}
button,input{font-family:inherit}
.wrap{max-width:1480px;margin:0 auto;padding:0 20px 60px}

/* Hero */
.hero{padding:38px 0 22px;display:flex;flex-wrap:wrap;gap:24px;align-items:flex-end;justify-content:space-between}
.hero h1{margin:0;font-size:clamp(26px,3.4vw,40px);letter-spacing:-.02em;font-weight:800;line-height:1.2}
.hero h1 .yr{color:var(--primary)}
.hero p{margin:10px 0 0;color:var(--ink2);font-size:14px;max-width:720px}
.hero .badges{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}
.badge{background:#fff;border:1px solid var(--line);border-radius:999px;padding:5px 13px;font-size:12px;color:var(--ink2);box-shadow:0 1px 3px rgba(0,0,0,.03)}
.badge b{color:var(--primary);font-size:14px;margin-right:3px}
.hero-actions{display:flex;gap:8px;flex-wrap:wrap}
.btn{border:1px solid var(--line);background:#fff;color:var(--ink2);border-radius:10px;padding:9px 14px;font-size:13px;cursor:pointer;display:inline-flex;align-items:center;gap:6px;transition:.15s}
.btn:hover{border-color:#9dc4ac;color:var(--primary);transform:translateY(-1px)}
.btn.primary{background:var(--primary);border-color:var(--primary);color:#fff}
.btn.primary:hover{background:var(--primary-d);color:#fff}

/* Control bar */
.toolbar{position:sticky;top:0;z-index:30;background:rgba(244,247,243,.92);backdrop-filter:blur(12px);
 border-bottom:1px solid var(--line);padding:12px 0;margin-bottom:20px}
.tb-row{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}
.search{position:relative;flex:1;min-width:220px;max-width:420px}
.search input{width:100%;border:1px solid var(--line);background:#fff;border-radius:10px;padding:9px 12px 9px 34px;font-size:13px;outline:none;color:var(--ink)}
.search input:focus{border-color:var(--primary);box-shadow:0 0 0 3px rgba(31,122,76,.1)}
.search svg{position:absolute;left:11px;top:50%;transform:translateY(-50%);color:var(--muted)}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{border:1px solid var(--line);background:#fff;border-radius:999px;padding:6px 12px;font-size:12px;cursor:pointer;color:var(--ink2);display:inline-flex;align-items:center;gap:6px;transition:.15s;user-select:none}
.chip .dot{width:8px;height:8px;border-radius:50%;display:inline-block}
.chip.active{background:var(--cc,var(--ink));color:#fff;border-color:transparent;font-weight:600}
.chip.active .dot{background:#fff !important}
.chip[data-cat="all"].active{background:var(--ink)}
.tabs{display:flex;gap:4px;background:#e7eee6;padding:3px;border-radius:10px}
.tab{border:0;background:transparent;padding:6px 13px;border-radius:8px;font-size:12px;color:var(--ink2);cursor:pointer}
.tab.active{background:#fff;color:var(--primary);font-weight:700;box-shadow:0 1px 4px rgba(0,0,0,.06)}
.hint{font-size:11px;color:var(--muted);margin-top:8px;display:flex;flex-wrap:wrap;gap:14px}
.hint span{display:inline-flex;align-items:center;gap:5px}
.sw{width:10px;height:10px;border-radius:3px;display:inline-block}

/* Month grid: full year */
.months{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}
@media(max-width:1120px){.months{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:720px){.months{grid-template-columns:1fr}}
.month-card{background:var(--card);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow);overflow:hidden}
.month-head{padding:13px 16px;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--line);background:linear-gradient(90deg,#fbfdfa,#fff)}
.month-head h2{margin:0;font-size:17px;font-weight:800;letter-spacing:.02em}
.month-head h2 small{font-size:11px;color:var(--muted);font-weight:500;margin-left:6px}
.month-meta{display:flex;gap:6px;font-size:11px}
.mm{padding:3px 8px;border-radius:999px;background:#f1f5f0;color:var(--ink2)}
.mm.hol{background:#ffe4e6;color:#be123c;font-weight:600}
.wk{display:grid;grid-template-columns:repeat(7,1fr);background:#f8faf7;border-bottom:1px solid var(--line)}
.wk div{text-align:center;font-size:11px;color:var(--muted);padding:6px 0;font-weight:600}
.wk div.wend{color:#c2410c}
.cal{display:grid;grid-template-columns:repeat(7,1fr)}
.cell{min-height:74px;border-right:1px solid var(--line);border-bottom:1px solid var(--line);padding:4px 4px 5px;cursor:pointer;position:relative;transition:background .12s;overflow:hidden}
.cell:nth-child(7n){border-right:0}
.cell.empty{background:#fafcf9;cursor:default}
.cell:hover:not(.empty){background:#f0f8f2}
.cell.weekend{background:#fbfbf9}
.cell.holiday{background:#fff3f4}
.cell.holiday:hover{background:#ffe8eb}
.cell .top{display:flex;align-items:baseline;gap:4px;padding:0 2px}
.cell .num{font-size:13px;font-weight:700;color:var(--ink);line-height:1.2}
.cell.holiday .num{color:#be123c}
.cell .lun{font-size:9px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cell .flag{position:absolute;right:4px;top:4px;font-size:9px;font-weight:800;padding:0 4px;border-radius:4px;line-height:15px}
.flag.off{background:#e11d48;color:#fff}
.flag.work{background:#f59e0b;color:#fff}
.pills{margin-top:3px;display:flex;flex-direction:column;gap:2px}
.pill{font-size:10px;line-height:1.35;padding:1px 4px;border-radius:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-weight:600;border-left:2px solid currentColor}
.more{font-size:9px;color:var(--muted);padding-left:3px}

/* single month view */
.single .months{grid-template-columns:1fr;max-width:1080px;margin:0 auto}
.single .cell{min-height:118px;padding:7px}
.single .cell .num{font-size:16px}
.single .pill{font-size:11px;padding:2px 6px}
.single .month-head{padding:18px 20px}
.single .month-head h2{font-size:22px}
.month-list{margin-top:14px;background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 18px}
.month-list h3{margin:0 0 10px;font-size:14px}
.ml-items{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:6px 16px}
.ml-item{display:flex;gap:8px;align-items:baseline;font-size:12px;padding:4px 0;border-bottom:1px dashed #eef2ed;cursor:pointer}
.ml-item:hover{color:var(--primary)}
.ml-date{font-variant-numeric:tabular-nums;color:var(--muted);min-width:42px;font-size:11px}

/* list view */
.list-view{background:#fff;border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow);overflow:hidden}
.lv-group{padding:16px 20px;border-bottom:1px solid var(--line)}
.lv-group:last-child{border-bottom:0}
.lv-group h3{margin:0 0 10px;font-size:15px;color:var(--primary);display:flex;align-items:center;gap:8px}
.lv-group h3 span{font-size:11px;color:var(--muted);font-weight:400}
.lv-row{display:grid;grid-template-columns:92px 230px 96px 1fr;gap:12px;align-items:start;padding:8px 0;border-bottom:1px dashed #edf1ec;font-size:12px}
.lv-row:last-child{border-bottom:0}
.lv-date{font-variant-numeric:tabular-nums;font-weight:700;color:var(--ink)}
.lv-date small{display:block;color:var(--muted);font-weight:400;font-size:10px}
.lv-name{font-weight:700;cursor:pointer}
.lv-name:hover{color:var(--primary);text-decoration:underline}
.lv-tag{display:inline-block;font-size:10px;padding:2px 7px;border-radius:999px;font-weight:600;white-space:nowrap}
.lv-desc{color:var(--ink2)}
.lv-desc .org{color:var(--muted);font-size:11px;display:block;margin-top:2px}
@media(max-width:800px){.lv-row{grid-template-columns:70px 1fr;gap:4px 10px}.lv-tag{grid-column:2}.lv-desc{grid-column:2}}

/* appendix */
.appendix{margin-top:24px;display:grid;grid-template-columns:1.3fr 1fr;gap:16px}
@media(max-width:900px){.appendix{grid-template-columns:1fr}}
.panel{background:#fff;border:1px solid var(--line);border-radius:16px;padding:18px 20px;box-shadow:var(--shadow)}
.panel h3{margin:0 0 4px;font-size:15px}
.panel .sub{color:var(--muted);font-size:12px;margin:0 0 12px}
.theme-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(215px,1fr));gap:8px}
.theme{padding:8px 10px;border:1px solid var(--line);border-radius:10px;font-size:12px;background:#fcfdfb}
.theme b{display:block;font-weight:700}
.theme span{color:var(--muted);font-size:11px}
.block-list{display:flex;flex-direction:column;gap:8px}
.block{display:flex;justify-content:space-between;align-items:center;padding:9px 12px;border-radius:10px;background:#fff5f6;border:1px solid #fecdd3;font-size:12px}
.block b{color:#be123c}
.block small{color:var(--muted)}
.workdays{margin-top:12px;padding:10px 12px;background:#fffbeb;border:1px solid #fde68a;border-radius:10px;font-size:12px;color:#92400e}
.workdays b{color:#b45309}
.sources{margin-top:22px;font-size:11px;color:var(--muted);line-height:1.8;padding:0 4px}
.sources b{color:var(--ink2)}
.about{margin-top:20px;background:#fff;border:1px solid var(--line);border-radius:16px;padding:18px 22px;box-shadow:var(--shadow)}
.about h3{margin:0 0 8px;font-size:15px}
.about p{margin:0 0 8px;font-size:12.5px;color:var(--ink2);line-height:1.8}
.about a{color:#15803d;font-weight:600;text-decoration:none}
.about a:hover{text-decoration:underline}
.about .meta{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.about .meta span{font-size:11px;color:var(--muted);background:var(--bg2);border-radius:99px;padding:4px 10px}

/* drawer */
.mask{position:fixed;inset:0;background:rgba(15,30,20,.32);z-index:80;opacity:0;pointer-events:none;transition:.2s}
.mask.show{opacity:1;pointer-events:auto}
.drawer{position:fixed;top:0;right:0;bottom:0;width:min(460px,100vw);background:#fff;z-index:90;
 transform:translateX(100%);transition:transform .24s cubic-bezier(.2,.7,.2,1);box-shadow:-8px 0 32px rgba(0,0,0,.12);display:flex;flex-direction:column}
.drawer.show{transform:translateX(0)}
.dr-head{padding:20px 22px 16px;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;align-items:flex-start;gap:12px}
.dr-date{font-size:24px;font-weight:800}
.dr-sub{font-size:12px;color:var(--muted);margin-top:3px}
.dr-close{border:0;background:#f1f5f0;border-radius:8px;width:30px;height:30px;cursor:pointer;font-size:18px;color:var(--ink2);flex-shrink:0}
.dr-body{padding:16px 22px 30px;overflow:auto;flex:1}
.dr-status{padding:10px 12px;border-radius:10px;font-size:12px;margin-bottom:14px}
.dr-status.hol{background:#fff1f2;color:#be123c;border:1px solid #fecdd3}
.dr-status.work{background:#fffbeb;color:#92400e;border:1px solid #fde68a}
.dr-status.normal{background:#f6f9f5;color:var(--ink2);border:1px solid var(--line)}
.ev{border:1px solid var(--line);border-left:4px solid;border-radius:12px;padding:12px 14px;margin-bottom:10px;background:#fff}
.ev h4{margin:0 0 4px;font-size:15px;display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.ev .en{font-size:11px;color:var(--muted);font-weight:400}
.ev .tag{font-size:10px;padding:1px 7px;border-radius:999px;color:#fff;font-weight:600}
.ev p{margin:6px 0 0;font-size:12px;color:var(--ink2)}
.ev .meta{font-size:11px;color:var(--muted);margin-top:6px;display:flex;flex-wrap:wrap;gap:10px}
.empty-state{text-align:center;padding:60px 20px;color:var(--muted)}
@media print{
 .toolbar,.hero-actions,.mask,.drawer{display:none !important}
 body{background:#fff}
 .month-card{break-inside:avoid;box-shadow:none}
}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div>
      <h1><span class="yr">2027</span> 全年放假日历 · 节日纪念日大全</h1>
      <p>汇总中国法定节假日与调休安排、联合国官方国际日、世界卫生组织疾病防治日、各国环保与动物保护组织设立的纪念日，以及中国主题日与传统民俗节日。</p>
      <div class="badges" id="badges"></div>
    </div>
    <div class="hero-actions">
      <button class="btn" id="btnIcs">导出日历 (.ics)</button>
      <button class="btn" id="btnPrint">打印 / 存为 PDF</button>
    </div>
  </header>

  <div class="toolbar">
    <div class="tb-row">
      <div class="search">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4-4"/></svg>
        <input id="q" type="search" placeholder="搜索节日、机构或关键词，如：清洁、结核、湿地、地球…">
      </div>
      <div class="tabs">
        <button class="tab active" data-view="year">全年总览</button>
        <button class="tab" data-view="month">单月放大</button>
        <button class="tab" data-view="list">完整清单</button>
      </div>
    </div>
    <div class="tb-row" style="margin-top:10px">
      <div class="chips" id="chips"></div>
    </div>
    <div class="hint">
      <span><i class="sw" style="background:#e11d48"></i>红色底色 = 法定放假（共29天）</span>
      <span><i class="sw" style="background:#f59e0b"></i>“班” = 调休上班日</span>
      <span>点击下方任意日期查看当天全部节日与设立机构</span>
    </div>
  </div>

  <main id="main"></main>

  <section class="appendix">
    <div class="panel">
      <h3>主题月 / 主题周（日期以当年通知为准）</h3>
      <p class="sub">以下宣传周期由主管机构每年发文确定起止日期，不固定到某一天</p>
      <div class="theme-list" id="themes"></div>
    </div>
    <div class="panel">
      <h3>2027 年法定放假与调休安排</h3>
      <p class="sub">依据《国务院办公厅关于2027年部分节假日安排的通知》（国办发明电〔2026〕10号）</p>
      <div class="block-list" id="blocks"></div>
      <div class="workdays" id="workdays"></div>
    </div>
  </section>

  <div class="sources">
    <b>资料来源：</b>联合国官方国际日和国际周列表（un.org/en/observances/list-days-weeks）、世界卫生组织全球卫生纪念日（who.int/campaigns）、国家卫生健康委员会卫生健康节日纪念日、广东省精准医学应用学会《全年152个健康节日》、国务院办公厅《关于2027年部分节假日安排的通知》、联合国环境规划署 / WWF / Let's Do It World / Clean Up the World / 国际抗癌联盟 / 国际糖尿病联盟等组织公开信息、生态环境部门环保日历与国家法定纪念日规定。<br>
    <b>说明：</b>除法定节假日及部分公民放假节日（妇女节、青年节、儿童节、建军节）外，各类“世界日 / 国际日 / 纪念日”均为宣传与纪念性质，<b>不放假</b>；浮动规则的节日已按 2027 年换算为具体日期，个别由机构每年另行通知的活动以当年官方发布为准。
  </div>

  <section class="about" id="about">
    <h3>关于这个小项目</h3>
    <p>这是一份用朴素方式整理的「全年放假日历」：把国务院法定节假日、联合国和国际组织设立的各类世界日、卫生机构的疾病防治日、环保与动物保护组织的纪念日，以及中国主题日与民俗节日汇总到同一张日历里，按 2027 年逐一换算浮动与农历日期，方便随时检索、筛选和导入手机日历。</p>
    <p>页面为单文件离线 HTML，无需联网即可使用；数据来源与更新脚本一并托管在 GitHub，欢迎随时补充遗漏的纪念日或修正日期。</p>
    <p>作者 GitHub：<a href="https://github.com/yelina123" target="_blank" rel="noopener">@yelina123</a></p>
    <div class="meta">
      <span>开源项目 · 单文件 HTML</span>
      <span>2027 年版</span>
      <span>支持 .ics 导出 / 打印</span>
      <span>GitHub: yelina123</span>
    </div>
  </section>
</div>

<div class="mask" id="mask"></div>
<aside class="drawer" id="drawer">
  <div class="dr-head">
    <div>
      <div class="dr-date" id="drDate"></div>
      <div class="dr-sub" id="drSub"></div>
    </div>
    <button class="dr-close" id="drClose" aria-label="关闭">×</button>
  </div>
  <div class="dr-body" id="drBody"></div>
</aside>

<script>
const DATA = __DATA__;
const WEEK = ["周一","周二","周三","周四","周五","周六","周日"];
const MONTHS = ["一月","二月","三月","四月","五月","六月","七月","八月","九月","十月","十一月","十二月"];
let activeCats = new Set(Object.keys(DATA.cats));
let query = "";
let view = "year";
let focusMonth = new Date().getMonth(); // 0-11, 默认当前月（12月），可通过点击月份切换

// 按日期建索引
const byDate = {};
DATA.items.forEach(it => { (byDate[it.d] ||= []).push(it); });

function esc(s){ return String(s||"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c])); }
function match(it){
  if(!activeCats.has(it.c)) return false;
  if(!query) return true;
  const q = query.toLowerCase();
  return (it.n + " " + it.en + " " + it.org + " " + it.desc + " " + it.rule).toLowerCase().includes(q);
}
function filteredFor(dstr){ return (byDate[dstr]||[]).filter(match); }

function initBadges(){
  const total = DATA.items.length;
  const holDays = Object.keys(DATA.holidays).length;
  const covered = Object.keys(byDate).length;
  document.getElementById("badges").innerHTML =
    `<span class="badge"><b>${total}</b>个节日与纪念日</span>` +
    `<span class="badge"><b>${holDays}</b>天法定调休放假</span>` +
    `<span class="badge"><b>${covered}</b>天有纪念主题</span>` +
    `<span class="badge"><b>6</b>大分类</span>`;
}

function initChips(){
  const box = document.getElementById("chips");
  let html = `<button class="chip active" data-cat="all" style="--cc:#17241d"><span class="dot" style="background:#17241d"></span>全部类别</button>`;
  Object.entries(DATA.cats).forEach(([k,v])=>{
    html += `<button class="chip active" data-cat="${k}" style="--cc:${v.color}"><span class="dot" style="background:${v.color}"></span>${v.name}</button>`;
  });
  box.innerHTML = html;
  box.addEventListener("click", e=>{
    const btn = e.target.closest(".chip");
    if(!btn) return;
    const c = btn.dataset.cat;
    const allCats = Object.keys(DATA.cats);
    if(c==="all"){
      activeCats = new Set(allCats);
    } else if(activeCats.size === allCats.length){
      activeCats = new Set([c]);
    } else if(activeCats.has(c)){
      activeCats.delete(c);
      if(!activeCats.size) activeCats = new Set(allCats);
    } else {
      activeCats.add(c);
    }
    syncChips(); render();
  });
}
function syncChips(){
  const all = Object.keys(DATA.cats).length;
  document.querySelectorAll(".chip").forEach(b=>{
    const c = b.dataset.cat;
    b.classList.toggle("active", c==="all" ? activeCats.size===all : activeCats.has(c));
  });
}

function cellHtml(m, day, dstr, single){
  const yy = DATA.year;
  const dt = new Date(yy, m, day);
  const wd = (dt.getDay()+6)%7;
  const lun = DATA.lunar[dstr] ? DATA.lunar[dstr][0] : "";
  const hol = DATA.holidays[dstr];
  const isWork = DATA.workdays.includes(dstr);
  const list = filteredFor(dstr);
  const classes = ["cell"];
  if(wd>=5) classes.push("weekend");
  if(hol) classes.push("holiday");
  const max = single ? 6 : 2;
  let pills = list.slice(0,max).map(it=>{
    const v = DATA.cats[it.c];
    return `<div class="pill" style="color:${v.color};background:${v.bg}" title="${esc(it.n)}">${esc(it.n)}</div>`;
  }).join("");
  if(list.length>max) pills += `<div class="more">+${list.length-max} 项</div>`;
  let flags = "";
  if(isWork) flags = `<span class="flag work">班</span>`;
  else if(hol) flags = `<span class="flag off">休</span>`;
  return `<div class="${classes.join(" ")}" data-date="${dstr}">
    <div class="top"><span class="num">${day}</span><span class="lun">${lun}</span></div>
    ${flags}<div class="pills">${pills}</div>
  </div>`;
}

function monthCard(m, single){
  const first = new Date(DATA.year, m, 1);
  const offset = (first.getDay()+6)%7;
  const days = new Date(DATA.year, m+1, 0).getDate();
  let html = `<div class="month-card" data-month="${m}">
    <div class="month-head" data-jump="${m}">
      <h2>${MONTHS[m]} <small>${m+1}月</small></h2>
      <div class="month-meta">`;
  let cnt=0, holcnt=0;
  for(let d=1;d<=days;d++){
    const ds = `${String(m+1).padStart(2,"0")}-${String(d).padStart(2,"0")}`;
    cnt += filteredFor(ds).length;
    if(DATA.holidays[ds]) holcnt++;
  }
  if(holcnt) html += `<span class="mm hol">放假 ${holcnt} 天</span>`;
  html += `<span class="mm">${cnt} 项纪念日</span></div></div>
    <div class="wk">${WEEK.map((w,i)=>`<div class="${i>=5?'wend':''}">${w}</div>`).join("")}</div>
    <div class="cal">`;
  for(let i=0;i<offset;i++) html += `<div class="cell empty"></div>`;
  for(let d=1;d<=days;d++){
    const ds = `${String(m+1).padStart(2,"0")}-${String(d).padStart(2,"0")}`;
    html += cellHtml(m,d,ds,single);
  }
  html += `</div></div>`;
  if(single){
    let all = [];
    for(let d=1;d<=days;d++){
      const ds = `${String(m+1).padStart(2,"0")}-${String(d).padStart(2,"0")}`;
      filteredFor(ds).forEach(it=>all.push({ds,it}));
    }
    html += `<div class="month-list"><h3>${m+1}月全部节日 · ${all.length} 项</h3><div class="ml-items">`;
    html += all.map(({ds,it})=>`<div class="ml-item" data-date="${ds}"><span class="ml-date">${ds}</span><span style="color:${DATA.cats[it.c].color}">●</span><span>${esc(it.n)}</span></div>`).join("");
    html += `</div></div>`;
  }
  return html;
}

function listView(){
  let html = `<div class="list-view">`;
  let total = 0;
  for(let m=0;m<12;m++){
    let rows = [];
    for(let d=1;d<=new Date(DATA.year,m+1,0).getDate();d++){
      const ds = `${String(m+1).padStart(2,"0")}-${String(d).padStart(2,"0")}`;
      filteredFor(ds).forEach(it=>rows.push({ds,it}));
    }
    if(!rows.length) continue;
    total += rows.length;
    html += `<div class="lv-group"><h3>${MONTHS[m]} · ${m+1}月 <span>${rows.length} 项</span></h3>`;
    rows.forEach(({ds,it})=>{
      const v = DATA.cats[it.c];
      const span = it.span ? ` – ${it.span}` : "";
      html += `<div class="lv-row">
        <div class="lv-date">${ds}${span}<small>${DATA.lunar[ds]?DATA.lunar[ds][0]:""} · ${WEEK[(new Date(DATA.year,m,parseInt(ds.slice(3))).getDay()+6)%7]}</small></div>
        <div class="lv-name" data-date="${ds}" style="color:${v.color}">${esc(it.n)}</div>
        <div><span class="lv-tag" style="background:${v.bg};color:${v.color}">${v.name}</span></div>
        <div class="lv-desc">${esc(it.desc)}${it.rule && it.rule!==ds ? `<span class="org">日期规则：${esc(it.rule)}</span>`:""}<span class="org">设立 / 发起：${esc(it.org)}${it.y?"（"+esc(it.y)+"）":""}${it.en?" · "+esc(it.en):""}</span></div>
      </div>`;
    });
    html += `</div>`;
  }
  if(!total) html += `<div class="empty-state">没有找到匹配的节日，试试更换关键词或分类。</div>`;
  html += `</div>`;
  return html;
}

function render(){
  const main = document.getElementById("main");
  if(view==="year"){
    let html = `<div class="months">`;
    for(let m=0;m<12;m++) html += monthCard(m,false);
    html += `</div>`;
    main.innerHTML = html;
  } else if(view==="month"){
    main.innerHTML = `<div class="single"><div class="chips" id="monthSelect" style="margin-bottom:14px">` +
      MONTHS.map((nm,i)=>`<button class="chip ${i===focusMonth?'active':''}" data-m="${i}" style="${i===focusMonth?'background:var(--primary);border-color:var(--primary);color:#fff':''}">${i+1}月</button>`).join("") +
      `</div>` + monthCard(focusMonth,true) + `</div>`;
    document.getElementById("monthSelect").addEventListener("click",e=>{
      const b=e.target.closest("[data-m]"); if(!b) return;
      focusMonth = +b.dataset.m; render();
    });
  } else {
    main.innerHTML = listView();
  }
  document.getElementById("themes").innerHTML = DATA.themes.map(t=>{
    const v = DATA.cats[t.c];
    return `<div class="theme"><b style="color:${v.color}">${esc(t.n)}</b><span>${esc(t.rule)} · ${esc(t.org||"")}</span></div>`;
  }).join("");
}

function initBlocks(){
  document.getElementById("blocks").innerHTML = DATA.blocks.map(b=>
    `<div class="block"><b>${esc(b.label)}</b><span>${b.start.slice(0,2)}月${parseInt(b.start.slice(3))}日${b.start===b.end?"":` – ${b.end.slice(0,2)}月${parseInt(b.end.slice(3))}日`} <small>共${b.days}天</small></span></div>`
  ).join("");
  document.getElementById("workdays").innerHTML = `<b>调休上班日：</b>` +
    DATA.workdays.map(d=>`${parseInt(d.slice(0,2))}月${parseInt(d.slice(3))}日`).join("、");
}

function openDay(dstr){
  const dt = new Date(DATA.year, +dstr.slice(0,2)-1, +dstr.slice(3));
  const lun = DATA.lunar[dstr] ? DATA.lunar[dstr][0] : "";
  const hol = DATA.holidays[dstr];
  const isWork = DATA.workdays.includes(dstr);
  document.getElementById("drDate").textContent = `${DATA.year}年${+dstr.slice(0,2)}月${+dstr.slice(3)}日`;
  document.getElementById("drSub").textContent = `${WEEK[(dt.getDay()+6)%7]} · 农历${lun}`;
  let status = "";
  if(hol) status = `<div class="dr-status hol">🎉 ${esc(hol.label)}假期 · 放假中（该假期共 ${hol.days} 天）</div>`;
  else if(isWork) status = `<div class="dr-status work">⚠️ 调休上班日（周末需上班）</div>`;
  else status = `<div class="dr-status normal">普通工作日 / 周末 · 以下各类纪念日均不放假</div>`;
  const list = byDate[dstr] || [];
  let body = status;
  if(!list.length){
    body += `<p style="color:var(--muted);font-size:13px">这一天没有收录的节日或纪念日。</p>`;
  } else {
    list.forEach(it=>{
      const v = DATA.cats[it.c];
      body += `<div class="ev" style="border-left-color:${v.color}">
        <h4>${esc(it.n)} <span class="tag" style="background:${v.color}">${v.name}</span></h4>
        ${it.en?`<div class="en">${esc(it.en)}</div>`:""}
        <p>${esc(it.desc)}</p>
        <div class="meta"><span>设立 / 发起：${esc(it.org)}${it.y?" · "+esc(it.y)+"年":""}</span><span>日期规则：${esc(it.rule)}${it.span?" – "+esc(it.span):""}</span></div>
      </div>`;
    });
  }
  document.getElementById("drBody").innerHTML = body;
  document.getElementById("mask").classList.add("show");
  document.getElementById("drawer").classList.add("show");
}
function closeDay(){
  document.getElementById("mask").classList.remove("show");
  document.getElementById("drawer").classList.remove("show");
}

function exportIcs(){
  const lines = ["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//WorkBuddy//2027 Holiday Calendar//CN","CALSCALE:GREGORIAN","X-WR-CALNAME:2027 全年节日与放假日历"];
  DATA.items.forEach(it=>{
    const v = DATA.cats[it.c];
    const ymd = DATA.year + it.d.replace("-","");
    const start = ymd;
    let endYmd = ymd;
    if(it.span){ endYmd = DATA.year + it.span.replace("-",""); const dd = new Date(DATA.year, +it.span.slice(0,2)-1, +it.span.slice(3)); dd.setDate(dd.getDate()+1); endYmd = `${dd.getFullYear()}${String(dd.getMonth()+1).padStart(2,"0")}${String(dd.getDate()).padStart(2,"0")}`; }
    else { const dd = new Date(DATA.year, +it.d.slice(0,2)-1, +it.d.slice(3)); dd.setDate(dd.getDate()+1); endYmd = `${dd.getFullYear()}${String(dd.getMonth()+1).padStart(2,"0")}${String(dd.getDate()).padStart(2,"0")}`; }
    lines.push("BEGIN:VEVENT");
    lines.push("UID:"+it.d+"-"+encodeURIComponent(it.n)+"@workbuddy.calendar");
    lines.push("DTSTART;VALUE=DATE:"+start);
    lines.push("DTEND;VALUE=DATE:"+endYmd);
    lines.push("SUMMARY:["+v.name+"] "+it.n);
    lines.push("DESCRIPTION:"+((it.desc||"")+"\\n设立/发起："+it.org+"\\n日期："+it.rule).replace(/\n/g,"\\n"));
    lines.push("BEGIN:VALARM","TRIGGER:-P1D","ACTION:DISPLAY","DESCRIPTION:"+it.n,"END:VALARM");
    lines.push("END:VEVENT");
  });
  lines.push("END:VCALENDAR");
  const blob = new Blob([lines.join("\r\n")],{type:"text/calendar;charset=utf-8"});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "2027全年节日放假日历.ics";
  a.click();
  URL.revokeObjectURL(a.href);
}

document.addEventListener("click",e=>{
  const cell = e.target.closest(".cell[data-date]");
  if(cell){ openDay(cell.dataset.date); return; }
  const jump = e.target.closest(".month-head[data-jump]");
  if(jump && view==="year"){ focusMonth=+jump.dataset.jump; view="month"; syncTabs(); render(); return; }
  const ml = e.target.closest(".ml-item[data-date],.lv-name[data-date]");
  if(ml){ openDay(ml.dataset.date); return; }
});
function syncTabs(){ document.querySelectorAll(".tab").forEach(t=>t.classList.toggle("active",t.dataset.view===view)); }
document.querySelectorAll(".tab").forEach(t=>t.addEventListener("click",()=>{ view=t.dataset.view; syncTabs(); render(); }));
document.getElementById("q").addEventListener("input",e=>{ query=e.target.value.trim(); render(); });
document.getElementById("mask").addEventListener("click",closeDay);
document.getElementById("drClose").addEventListener("click",closeDay);
document.addEventListener("keydown",e=>{ if(e.key==="Escape") closeDay(); });
document.getElementById("btnIcs").addEventListener("click",exportIcs);
document.getElementById("btnPrint").addEventListener("click",()=>window.print());

initBadges(); initChips(); initBlocks(); render();
</script>
</body>
</html>
'''.replace("__DATA__", DATA_JSON)

OUT = "/workspace/2027全年放假日历.html"
with open(OUT, "w", encoding="utf-8") as f:
    f.write(HTML)
print("已生成:", OUT, "大小:", os.path.getsize(OUT), "bytes")
