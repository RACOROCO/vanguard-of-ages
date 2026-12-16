# 개발 대시보드 생성: CHANGELOG.md + git 기록 + 음원·게임 수치 + 스크린샷 → dashboard/ 안의 HTML 파일 하나
# 사용: python tools/build_dashboard.py   (패치할 때마다 CHANGELOG.md 를 먼저 고치고 실행)
import base64, datetime, html, io, json, os, re, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'dashboard')
GAME = os.path.join(ROOT, '선봉장_시대를가르다.html')
PAGES = 'https://racoroco.github.io/vanguard-of-ages/'
REPO = 'https://github.com/RACOROCO/vanguard-of-ages'

def rd(p): return io.open(os.path.join(ROOT, p), encoding='utf-8').read()
E = html.escape

# ---------- 데이터 ----------
game = io.open(GAME, encoding='utf-8').read()
ver = re.search(r"GAME_VER='([^']+)'", game).group(1)
rg = dict(re.findall(r'(\w+):([\d.]+)', re.search(r"BASE_REGEN=\{([^}]*)\}", game).group(1)))
regen = f"{float(rg['delay']):g}초 동안 안 맞으면 초당 {float(rg['idle'])*100:g}% · {float(rg['fade'])/60:g}분에 걸쳐 0으로 감소"
hero = re.search(r"const HERO=\{first:(\d+),spd:(\d+),recallCd:(\d+),baseMul:([\d.]+)", game).groups()

patches = []
for blk in re.split(r'\n## ', rd('CHANGELOG.md'))[1:]:
    head, *lines = blk.strip().split('\n')
    m = re.match(r'v([\d.]+)\s*—\s*(\S+)', head)
    patches.append({'v': m.group(1), 'd': m.group(2), 'items': [l[2:] for l in lines if l.startswith('- ')]})

try:
    log = subprocess.run(['git', 'log', '--format=%h|%ad|%s', '--date=format:%Y-%m-%d %H:%M'], cwd=ROOT,
                         capture_output=True, text=True, encoding='utf-8').stdout.strip().split('\n')
    commits = [l.split('|', 2) for l in log if l]
except Exception:
    commits = []

snd = rd('사운드_음원목록.md')
sfx_n = re.search(r'효과음 \((\d+)종 · (\d+)파일', snd)
bgm = re.findall(r'^\| ([^|]+?) \| `(\w+)\.mp3` \(([\d:]+)[^|]*\| ([^|]+?) — \*\*([^*]+)\*\*', snd, re.M)

def shot(n):
    p = os.path.join(OUT, 'shots', n + '.jpg')
    return 'data:image/jpeg;base64,' + base64.b64encode(open(p, 'rb').read()).decode() if os.path.exists(p) else ''

ERAS = [  # GDD 3-2 시대별 맵 디자인 + 게임 BGM
    ('원시', 'PRIMAL', '#F6B26B', '#FFE599', '#B45F06', '노을, 화산 연기, 매머드 뼈, 모닥불', '따뜻한 주황 · 아지랑이'),
    ('중세', 'MEDIEVAL', '#6FA8DC', '#CFE2F3', '#6AA84F', '성곽·산맥, 침엽수 숲, 풍차, 깃발', '밝은 정오 · 흐르는 구름'),
    ('르네상스', 'GUNPOWDER', '#E06666', '#F9CB9C', '#999999', '돔 성당, 포대 진지, 화약통, 신기전 화차 잔해', '붉은 석양 · 화약 연기'),
    ('현대', 'MODERN', '#666666', '#B7B7B7', '#434343', '공장 굴뚝·빌딩, 철조망, 모래주머니', '회색 톤 · 번개 섬광 · 비'),
    ('미래', 'FUTURE', '#20124D', '#674EA7', '#00FFFF', '떠 있는 도시, 네온 송전탑, 홀로그램', '네온 시안 · 발광 입자'),
]
FEATURES = [
    ('전투', '5시대 × 유닛 4역할 순환 상성, 시대당 포탑 3종(사양 · 사거리 표시), 특수 공격(15초 · 맵 전체 · 위력 2배 · 그림 2배)', 'done'),
    ('성장 속도', '시대 진화 경험치 1.3배 · 선봉장 Lv3~10 경험치 증가 · 레벨업 체력 증가폭 절반', 'done'),
    ('선봉장', '레벨업·스킬·궁극기 · 복귀/재진격 · 60초 재소환 · 치명타(Lv1 3%→Lv15 20%, 피해 2배, EXTREME부터 적도) · 우하단 체력바(30% 미만 경고)', 'done'),
    ('경제', '보급창 단계, 포탑 자리 구매, 판매 선택창(네온 테두리)', 'done'),
    ('기지', f'시대별 최대 체력 · 자동 회복 ({regen})', 'done'),
    ('난이도', 'EASY · HARD · EXTREME · IMPOSSIBLE, 별과 해금, 난이도별 랭킹 TOP 10(기기 저장) · EASY 보정(적 공격력 1.3배 · 골드·체력 HARD 수준, v0.7.0)', 'done'),
    ('사운드', f'CC0 BGM {len(bgm)}곡(썸네일 카드로 배경음 5가지 선택) · 효과음 {sfx_n.group(1)}종 {sfx_n.group(2)}파일 · 카메라 위치 기준 음량/좌우 · 동시 18개 제한', 'done'),
    ('UI', '일시정지 설정창, 유닛 특성창, 미니맵, 특수 공격 아이콘+쿨타임, 큰 다음 시대 미리보기, 버튼에 붙는 설명창, 아래 줄을 꽉 채우는 선봉장 체력·공격력 칸 (v0.8.0)', 'done'),
    ('단축키', '모든 기능 키보드 조작 — G 보급창 · Q 포탑창(Z·X·C 설치 · V 층 증축 · S 판매→1~4) · Tab 속도 · I 특성창 · B 배경음 · 일시정지/메뉴/결과 창 키 (v0.8.0)', 'done'),
    ('유닛 그림', '보병·원거리·대장갑 15종 디자인 신작: 역할별 체형 · 머리 모양 · 무기 (v0.8.0)', 'done'),
    ('브랜드', '영어 이름 AGESPLIT · 앱 아이콘은 글씨 없이 청(아군) 대 적(진홍) 두 장수 격돌 그림 (v0.7.0)', 'done'),
    ('플랫폼', 'PC 브라우저 · 휴대폰 꽉 찬 화면(비율 맞춤 · 노치 피함 · 전체화면 버튼 · 큰 버튼·글씨, v0.8.0) · 앱 설치(PWA) · 단일 파일 빌드 · GitHub Pages', 'done'),
    ('온라인 랭킹', '지금은 기기마다 따로 저장. 서버 랭킹은 아직 없음', 'todo'),
]
ISSUES = [
    ('info', '모바일', '휴대폰에는 마우스 올리기가 없어 유닛·특수 공격 설명창은 PC에서만 보임 (모바일은 유닛 특성창 사용)'),
    ('info', '모바일', '전체화면 실제 전환은 휴대폰에서 확인 필요 (헤드리스 크롬은 전체화면을 막음). 아이폰 사파리는 홈 화면에 추가해야 전체화면'),
    ('info', '검증', '휴대폰 실제 기기에서 포탑 누르기 사거리 표시·판매 선택창·랭킹 창 터치 크기 확인 필요'),
    ('info', '랭킹', '랭킹은 기기(브라우저)별 저장. 앱을 지우거나 브라우저 데이터를 지우면 사라짐'),
]

# ---------- HTML ----------
now = datetime.datetime.now()
title = f'Dashboard_시대를 가르다_(ver {ver}_{now:%y.%m.%d})'
kpi = [('VERSION', 'v' + ver, f'패치 {len(patches)}회'), ('COMMITS', str(len(commits)), 'GitHub main'),
       ('ERAS', '5', '유닛 20 · 포탑 15'), ('BGM', str(len(bgm)), '시대별 + 위기 북'),
       ('SFX', sfx_n.group(1), sfx_n.group(2) + '파일 · CC0'), ('HERO', f'{hero[2]}s', f'재소환 · 공격 배율 {hero[3]}')]

def esc_md(s):  # `코드`, **굵게** 만 처리
    s = E(s); s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s); return re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', s)

tl = ''.join(f'''<div class="pt{' cur' if i == 0 else ''}"><div class="pv"><b>v{E(p['v'])}</b><span>{E(p['d'])}</span></div>
<ul>{''.join('<li>' + esc_md(x) + '</li>' for x in p['items'])}</ul></div>''' for i, p in enumerate(patches))
cm = ''.join(f'<tr><td class="mono">{E(h)}</td><td class="mono">{E(d)}</td><td>{E(s)}</td></tr>' for h, d, s in commits) or '<tr><td colspan=3>기록 없음</td></tr>'
eras = ''.join(f'''<div class="era"><div class="sky" style="background:linear-gradient(180deg,{a},{b})"><span>{en}</span><div class="gr" style="background:{g}"></div></div>
<div class="eb"><h4>{ko}</h4><div class="sw">{''.join(f'<i style="background:{c}" title="{c}"></i><code>{c}</code>' for c in (a, b, g))}</div>
<p>{E(props)}</p><p class="mood">{E(mood)}</p><p class="bg">♪ {E(bgm[k + 1][3]) + ' — ' + E(bgm[k + 1][4]) if len(bgm) > k + 1 else ''}</p></div></div>'''
               for k, (ko, en, a, b, g, props, mood) in enumerate(ERAS))
feats = ''.join(f'<tr><td><span class="st {s}">{dict(done="완료", todo="예정", warn="조정 중")[s]}</span></td><td><b>{E(n)}</b></td><td>{E(d)}</td></tr>' for n, d, s in FEATURES)
iss = ''.join(f'<div class="is {lv}"><span>{E(k)}</span>{E(t)}</div>' for lv, k, t in ISSUES)
# 미결리스트.md 의 미결·진행 항목 → '다음 업데이트 예정' 카드 (제목 · 지시 · 처리 방향 첫 안)
todo = []; excl = []
if os.path.exists(os.path.join(ROOT, '미결리스트.md')):
    for blk in re.split(r'\n## ', rd('미결리스트.md'))[1:]:
        head, *ls = blk.strip().split('\n')
        x = re.match(r'\[제외\s*·\s*(\S+)\]\s*(M-\d+)\s*(.+)', head)
        if x: excl.append((x.group(2), re.sub(r'\s*\(등록[^)]*\)', '', x.group(3)))); continue
        m = re.match(r'\[(미결|진행)\s*·\s*(\S+)\]\s*(M-\d+)\s*(.+)', head)
        if not m: continue
        st, pri, mid, ttl = m.groups()  # (title 이름은 대시보드 파일명 변수라 쓰지 않음)
        sub = re.search(r'\(등록 ([^)]*)\)', ttl); ttl = re.sub(r'\s*\(등록[^)]*\)', '', ttl)
        ask = next((l.split(':', 1)[1].strip() for l in ls if l.startswith('- 지시:')), '')
        plan = [l.strip()[3:] for l in ls if re.match(r'\s+1\. ', l)][:1]
        todo.append((st, pri, mid, ttl, sub.group(1) if sub else '', ask, plan[0] if plan else ''))
todo_html = ''.join(f'<div class="is todo{" hi" if p == "상" else ""}"><span>{E(mid)} · {E(st)} · 우선 {E(p)}</span><b>{E(t)}</b><br><small>{E(when)}</small><br>{E(ask)}{"<br><i>처리 안: " + esc_md(plan) + "</i>" if plan else ""}</div>' for st, p, mid, t, when, ask, plan in todo)
iss = (f'<h3 class="sub">다음 업데이트 예정 · 미결리스트 {len(todo)}건</h3>' + todo_html + '<h3 class="sub">기타 미결</h3>' if todo else '') + iss
if excl:  # 운영자가 뺀 항목: 제목만 (미결리스트.md 에서 상태를 '미결'로 되돌리면 다시 위 칸으로 올라감)
    iss += f'<h3 class="sub">제외 관리 · {len(excl)}건 (운영자 지시로 작업 대상에서 뺌)</h3>' + ''.join(f'<div class="is info"><span>{E(mid)} · 제외</span>{E(t)}</div>' for mid, t in excl)
shots = ''.join(f'<figure><img src="{shot(n)}" alt="{E(c)}"><figcaption>{E(c)}</figcaption></figure>' for n, c in
                [('units', '보병·원거리·대장갑 15종 새 디자인 (v0.8.0)'), ('mobile', '휴대폰 가로 화면: 큰 버튼·글씨 (v0.8.0)'), ('icon', '앱 아이콘 (v0.7.0 · 글씨 없는 격돌 장면)'), ('menu', '시작 화면'), ('hero', '아군(시안) vs 적(진홍) 선봉장 · 아래 줄 가득 찬 선봉장 칸'), ('sell', '포탑 판매 선택창'), ('rank', '클리어 랭킹 TOP 10')] if shot(n))
# ---------- 일일 아카이브 (dashboard/archive/YYYY-MM-DD.md · /대시보드최신화 스킬이 씀) ----------
def arc_html(md):
    def inl(x):
        x = E(x); x = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', x); x = re.sub(r'`(.+?)`', r'<code>\1</code>', x)
        return re.sub(r'\[(완료|진행 중|막힘)\]', lambda m: '<span class="st %s">%s</span>' % ({'완료': 'done', '진행 중': 'warn', '막힘': 'todo'}[m.group(1)], m.group(1)), x)
    out, depth = [], 0
    for ln in md.split('\n'):
        d = 2 if ln.startswith('  - ') else 1 if ln.startswith('- ') else 0
        while depth < d: out.append('<ul>'); depth += 1
        while depth > d: out.append('</ul>'); depth -= 1
        if d: out.append('<li>' + inl(ln.split('- ', 1)[1]) + '</li>'); continue
        m = re.match(r'(#{1,3}) (.*)', ln)
        if m: out.append('<h%d>%s</h%d>' % (len(m.group(1)) + 2, inl(m.group(2)), len(m.group(1)) + 2))
        elif ln.startswith('> '): out.append('<p class="q">' + inl(ln[2:]) + '</p>')
        elif ln.strip(): out.append('<p>' + inl(ln) + '</p>')
    return ''.join(out) + '</ul>' * depth
ARC = os.path.join(OUT, 'archive')
arc_days = sorted([f[:-3] for f in os.listdir(ARC) if re.match(r'\d{4}-\d{2}-\d{2}\.md$', f)], reverse=True) if os.path.isdir(ARC) else []
arc = ''.join(f'<details class="arc"{" open" if i == 0 else ""}><summary>{d}</summary>{arc_html(io.open(os.path.join(ARC, d + ".md"), encoding="utf-8").read())}</details>' for i, d in enumerate(arc_days)) or '<p>아직 아카이브 없음 — /대시보드최신화 실행 시 생성</p>'
kp = ''.join(f'<div class="kp"><small>{k}</small><b>{v}</b><span>{s}</span></div>' for k, v, s in kpi)

doc = f'''<!DOCTYPE html>
<html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<style>
:root{{--bg:#02060e;--panel:rgba(6,18,36,.78);--line:rgba(111,168,255,.16);--line2:rgba(127,227,255,.38);--grid:rgba(111,168,255,.06);
--mag:#7fe3ff;--vio:#2f7bff;--cyan:#b5fff1;--text:#e6f6ff;--text2:#9dbbd3;--text3:#5c7a94;--ok:#5cf2c0;--warn:#ffe066;--crit:#ff5c7a;
--ally:#3fe6ff;--foe:#ff3d5a;--mono:'Cascadia Code','Consolas','D2Coding',ui-monospace,monospace;--sans:'Pretendard','Malgun Gothic','Apple SD Gothic Neo','Segoe UI',system-ui,sans-serif}}
*{{box-sizing:border-box}}html{{color-scheme:dark}}
body{{margin:0;background:var(--bg);color:var(--text);font:14px/1.55 var(--sans);overflow-x:hidden}}
body::before{{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;background:
radial-gradient(900px 520px at 85% -10%,rgba(54,197,255,.20),transparent 60%),radial-gradient(760px 520px at -5% 30%,rgba(47,123,255,.18),transparent 60%),
repeating-linear-gradient(0deg,var(--grid) 0 1px,transparent 1px 44px),repeating-linear-gradient(90deg,var(--grid) 0 1px,transparent 1px 44px)}}
.scan{{position:fixed;left:0;right:0;height:120px;top:-120px;z-index:1;pointer-events:none;background:linear-gradient(180deg,transparent,rgba(127,227,255,.05),transparent);animation:scan 9s linear infinite}}
@keyframes scan{{to{{top:110vh}}}}@media (prefers-reduced-motion:reduce){{.scan{{display:none}}}}
.arc{{border:1px solid var(--line2);border-radius:12px;padding:4px 14px;margin-bottom:10px}}.arc summary{{cursor:pointer;font:700 14px var(--mono);color:var(--cyan);padding:6px 0}}.arc h3{{display:none}}.arc h4{{font-size:14px;margin:12px 0 4px;color:var(--mag)}}.arc h5{{font-size:13px;margin:10px 0 2px;color:var(--warn)}}.arc ul{{margin:2px 0;padding-left:18px}}.arc li{{margin:2px 0;font-weight:400}}.arc li b{{font-weight:700}}.arc .q{{border-left:3px solid var(--mag);padding:3px 10px;margin:6px 0}}
a{{color:var(--cyan)}}code,.mono{{font-family:var(--mono);font-size:.92em}}
.top{{position:sticky;top:0;z-index:50;display:flex;flex-wrap:wrap;align-items:center;gap:14px;padding:12px 22px;background:linear-gradient(180deg,rgba(2,8,18,.96),rgba(2,8,18,.84));backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}}
.top::after{{content:"";position:absolute;left:0;right:0;bottom:-1px;height:1px;background:linear-gradient(90deg,transparent,var(--mag),var(--vio),var(--cyan),transparent);opacity:.7}}
.logo{{width:42px;height:42px;border:1px solid var(--line2);border-radius:10px;display:grid;place-items:center;font:900 18px var(--sans);color:#fff;text-shadow:0 0 10px var(--mag);box-shadow:0 0 14px rgba(127,227,255,.25) inset}}
.ttl small{{font:600 10px/1 var(--mono);letter-spacing:.28em;color:var(--mag)}}.ttl h1{{margin:4px 0 0;font:700 17px/1.2 var(--sans)}}.ttl h1 .v{{color:var(--cyan);font-family:var(--mono)}}
.sp{{flex:1}}.pill{{display:inline-flex;align-items:center;gap:6px;padding:5px 11px;border:1px solid var(--line);border-radius:999px;font:500 11px/1 var(--mono);color:var(--text2);text-decoration:none;white-space:nowrap}}
.pill b{{color:var(--text)}}a.pill:hover{{border-color:var(--line2);color:#fff}}.dot{{width:7px;height:7px;border-radius:50%;background:var(--ok);box-shadow:0 0 8px var(--ok);animation:pulse 1.8s infinite}}@keyframes pulse{{50%{{opacity:.35}}}}
main{{position:relative;z-index:2;max-width:1280px;margin:0 auto;padding:22px 22px 60px}}
.kpis{{display:grid;grid-template-columns:repeat(6,1fr);gap:10px;margin-bottom:18px}}@media(max-width:900px){{.kpis{{grid-template-columns:repeat(3,1fr)}}}}
.kp{{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px;position:relative;overflow:hidden}}
.kp::before{{content:"";position:absolute;left:0;top:0;width:100%;height:2px;background:linear-gradient(90deg,var(--mag),transparent)}}
.kp small{{display:block;font:600 9.5px/1 var(--mono);letter-spacing:.22em;color:var(--text3)}}.kp b{{display:block;font:700 24px/1.3 var(--mono);color:#fff;text-shadow:0 0 12px rgba(127,227,255,.45);margin-top:6px}}.kp span{{font-size:11.5px;color:var(--text2)}}
section{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:18px 20px;margin-bottom:16px}}
h2{{margin:0 0 14px;font:700 15px/1 var(--sans);display:flex;align-items:center;gap:10px}}h2 small{{font:600 10px/1 var(--mono);letter-spacing:.24em;color:var(--mag)}}
.grid2{{display:grid;grid-template-columns:1.25fr 1fr;gap:16px}}@media(max-width:1000px){{.grid2{{grid-template-columns:1fr}}}}
.eras{{display:grid;grid-template-columns:repeat(5,1fr);gap:10px}}@media(max-width:1000px){{.eras{{grid-template-columns:repeat(2,1fr)}}}}
.era{{border:1px solid var(--line);border-radius:10px;overflow:hidden;background:rgba(2,8,18,.5)}}
.sky{{height:78px;position:relative}}.sky span{{position:absolute;left:10px;top:8px;font:700 10px/1 var(--mono);letter-spacing:.2em;color:rgba(0,0,0,.55)}}.era:last-child .sky span{{color:rgba(255,255,255,.7)}}
.gr{{position:absolute;left:0;right:0;bottom:0;height:16px}}.eb{{padding:10px 12px}}.eb h4{{margin:0 0 6px;font-size:14px}}
.sw{{display:grid;grid-template-columns:14px 1fr;gap:3px 6px;align-items:center;margin-bottom:6px}}.sw i{{width:14px;height:14px;border-radius:3px;border:1px solid rgba(255,255,255,.2)}}.sw code{{color:var(--text2);font-size:11px}}
.eb p{{margin:3px 0;font-size:12px;color:var(--text2)}}.eb .mood{{color:var(--cyan)}}.eb .bg{{color:var(--text3);font-size:11.5px}}
.ui{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:12px}}@media(max-width:900px){{.ui{{grid-template-columns:repeat(2,1fr)}}}}
.ui div{{border:1px solid var(--line);border-radius:10px;padding:10px 12px;font-size:12.5px;color:var(--text2)}}.ui b{{display:block;color:var(--text);margin-bottom:4px}}
.chip{{display:inline-block;width:12px;height:12px;border-radius:50%;vertical-align:-1px;margin-right:5px}}
.tl{{position:relative;padding-left:18px}}.tl::before{{content:"";position:absolute;left:5px;top:6px;bottom:6px;width:2px;background:linear-gradient(180deg,var(--mag),rgba(127,227,255,.08))}}
.pt{{position:relative;margin-bottom:16px}}.pt::before{{content:"";position:absolute;left:-18px;top:5px;width:12px;height:12px;border-radius:50%;background:var(--bg);border:2px solid var(--mag)}}
.pt.cur::before{{background:var(--mag);box-shadow:0 0 12px var(--mag)}}.pv{{display:flex;gap:10px;align-items:baseline}}.pv b{{font:700 15px var(--mono);color:#fff}}.pv span{{font:500 11px var(--mono);color:var(--text3)}}
.pt.cur .pv b::after{{content:"LATEST";margin-left:8px;font:700 9px/1 var(--mono);letter-spacing:.18em;padding:3px 6px;border-radius:4px;color:#02060e;background:var(--mag);vertical-align:2px}}
.pt ul{{margin:6px 0 0;padding-left:18px;color:var(--text2);font-size:13px}}.pt li{{margin:2px 0}}
table{{width:100%;border-collapse:collapse;font-size:12.5px}}td,th{{padding:7px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}th{{font:600 10px var(--mono);letter-spacing:.16em;color:var(--text3)}}
td.mono{{color:var(--mag);white-space:nowrap}}
.st{{font:700 10px/1 var(--mono);padding:4px 7px;border-radius:4px;white-space:nowrap}}.st.done{{color:#02060e;background:var(--ok)}}.st.todo{{color:var(--text2);border:1px solid var(--line2)}}.st.warn{{color:#02060e;background:var(--warn)}}
.is{{border-left:3px solid var(--text3);padding:8px 12px;margin-bottom:8px;background:rgba(255,255,255,.02);border-radius:0 8px 8px 0;font-size:13px}}.is.warn{{border-color:var(--warn)}}.is.info{{border-color:var(--mag)}}.is.todo{{border-color:#7fe3ff;background:rgba(127,227,255,.05)}}.is.todo.hi{{border-color:var(--warn)}}.is small{{color:var(--text2)}}.is i{{color:var(--text2);font-style:normal}}h3.sub{{font:700 12px var(--mono);letter-spacing:.12em;color:var(--mag);margin:4px 0 8px}}
.is span{{font:700 10px var(--mono);letter-spacing:.12em;color:var(--text3);margin-right:8px}}
.shots{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}}@media(max-width:900px){{.shots{{grid-template-columns:repeat(2,1fr)}}}}
figure{{margin:0;border:1px solid var(--line);border-radius:10px;overflow:hidden}}figure img{{width:100%;display:block}}figcaption{{padding:6px 10px;font-size:12px;color:var(--text2)}}
footer{{color:var(--text3);font:500 11px/1.7 var(--mono);text-align:center;margin-top:20px}}
</style></head><body><div class="scan"></div>
<div class="top"><div class="logo">先</div><div class="ttl"><small>VANGUARD OF AGES · DEV DASHBOARD</small><h1>선봉장: 시대를 가르다 <span class="v">v{E(ver)}</span></h1></div><div class="sp"></div>
<span class="pill"><span class="dot"></span>BUILD <b>{now:%Y-%m-%d %H:%M}</b></span>
<a class="pill" href="{PAGES}" target="_blank">▶ <b>웹·앱에서 플레이</b></a><a class="pill" href="{REPO}" target="_blank">⌥ <b>GitHub</b></a></div>
<main>
<div class="kpis">{kp}</div>
<section><h2><small>01</small>톤앤매너 · 시대별 팔레트</h2>
<div class="eras">{eras}</div>
<div class="ui">
<div><b>UI 기본 톤</b>짙은 남색 바탕 <code>#05070d</code> + 하늘색 네온 <code>#7fe3ff</code>, 골드 강조 <code>#ffd84a</code>. 글꼴 맑은 고딕, 숫자는 굵게.</div>
<div><b>진영 색</b><span class="chip" style="background:var(--ally);box-shadow:0 0 8px var(--ally)"></span>아군 선봉장 시안 ★<br><span class="chip" style="background:var(--foe);box-shadow:0 0 8px var(--foe)"></span>적 선봉장 진홍 ☠ · 유닛 파랑/빨강 깃발</div>
<div><b>선택·경고</b>판매 선택 네온 마젠타 <code>#ff4df0</code>, 실패 시 'deny' 음, 대규모 진격 경고 음성</div>
<div><b>사운드 톤</b>시대별 BGM 교차 재생 · 기지 체력 30% 미만이면 전쟁 북 추가 · 화면 밖 전투는 작게</div>
</div></section>
<div class="grid2">
<section><h2><small>02</small>패치 진행 이력</h2><div class="tl">{tl}</div></section>
<div>
<section><h2><small>03</small>기능 현황</h2><table>{feats}</table></section>
<section><h2><small>04</small>미결 · 다음 할 일</h2>{iss}</section>
</div></div>
<section><h2><small>05</small>화면</h2><div class="shots">{shots}</div></section>
<section><h2><small>06</small>일일 아카이브 <a href="archive/index.html" style="font-size:11px;font-weight:400">전체 보기 ↗</a></h2>{arc}</section>
<section><h2><small>07</small>커밋 기록 (GitHub main)</h2><table><tr><th>COMMIT</th><th>TIME</th><th>MESSAGE</th></tr>{cm}</table></section>
<footer>생성: tools/build_dashboard.py · 출처: CHANGELOG.md, git log, 사운드_음원목록.md, 게임 파일 수치 · 음원 전부 CC0</footer>
</main></body></html>'''

for f in os.listdir(OUT):  # 이전 버전 대시보드 파일만 지움 (이 스크립트가 만든 것)
    if f.startswith('Dashboard_시대를 가르다_') and f.endswith('.html'): os.remove(os.path.join(OUT, f))
fn = title + '.html'
io.open(os.path.join(OUT, fn), 'w', encoding='utf-8').write(doc)
io.open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(doc)  # 웹 주소 /dashboard/ 용
print('wrote', fn, len(doc) // 1024, 'KB', '| archive', len(arc_days), 'days', '| patches', len(patches), '| commits', len(commits), '| bgm', len(bgm))
