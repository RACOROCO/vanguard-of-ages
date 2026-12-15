# -*- coding: utf-8 -*-
"""선봉장: 시대를 가르다 — 음원 받기 · 다듬기 · 게임용 파일 만들기

    python tools/make_audio.py              # 받기(캐시에 없을 때만) + 변환
    python tools/make_audio.py --cache D:/voa_cache --ffmpeg C:/ffmpeg/bin/ffmpeg.exe
    python tools/make_audio.py --sfx-only   # 효과음만 (빠름)

결과
    audio/sfx/<이름>_<번호>.mp3   효과음 (모노 · 앞뒤 정리 · 최대 음량 -1 dB 맞춤)
    audio/bgm/<이름>.mp3          BGM (스테레오 · 음량 평준화 -19 LUFS)
    audio/sfx_data.js             효과음을 base64로 담은 파일 (file:// 더블클릭 실행에서도 Web Audio로 재생하려고)

음원은 전부 CC0 (출처 표기 의무 없음). 목록과 원본 링크: 사운드_음원목록.md
ffmpeg가 없으면: pip install imageio-ffmpeg  (이 스크립트가 자동으로 찾아 씀)
"""
import argparse, base64, http.cookiejar, json, os, re, shutil, subprocess, sys, tempfile, urllib.request, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {'User-Agent': 'Mozilla/5.0'}

# ── 원본 ───────────────────────────────────────────────
KENNEY = ['impact-sounds', 'rpg-audio', 'sci-fi-sounds', 'interface-sounds', 'music-jingles', 'voiceover-pack', 'digital-audio']
OGA = {  # 캐시 파일 이름: 원본 주소 (전부 opengameart.org CC0)
    'battle_sound_effects.zip': 'https://opengameart.org/sites/default/files/battle_sound_effects_0.zip',
    'sword_starninjas.zip': 'https://opengameart.org/sites/default/files/sword_-_starninjas_1.zip',
    'sword_clash_starninjas.zip': 'https://opengameart.org/sites/default/files/sword_clash_-_starninjas_0.zip',
    'gunshot_tabasco.zip': 'https://opengameart.org/sites/default/files/sounds.zip',
    'cannon_fire.ogg': 'https://opengameart.org/sites/default/files/cannon_fire_0.ogg',
    '25-CC0-bang-sfx.zip': 'https://opengameart.org/sites/default/files/25-CC0-bang-sfx.zip',
    '100-CC0-SFX.zip': 'https://opengameart.org/sites/default/files/100-CC0-SFX_0.zip',
    'bgm_menu.mp3': 'https://opengameart.org/sites/default/files/FantasyOrchestralTheme_1.mp3',
    'bgm_primal.mp3': 'https://opengameart.org/sites/default/files/Of%20Far%20Different%20Nature%20-%20Tribal%20%28CC0%29.mp3',
    'bgm_medieval.mp3': 'https://opengameart.org/sites/default/files/battle_8.mp3',
    'bgm_gunpowder.ogg': 'https://opengameart.org/sites/default/files/march2_0.ogg',
    'bgm_modern.ogg': 'https://opengameart.org/sites/default/files/KOHLE%20UND%20STAHL%20KEMISCHER%20KRIEGSPRODUKTION_0.ogg',
    'bgm_future.ogg': 'https://opengameart.org/sites/default/files/space_city_bpm115_0.ogg',
    'bgm_pursuit.wav': 'https://opengameart.org/sites/default/files/determined_pursuit_loop.wav',   # Determined Pursuit — Emma_MA (CC0)
    'bgm_rock.mp3': 'https://opengameart.org/sites/default/files/jrpg_battle_loop.mp3',              # JRPG Epic Rock Battle Theme #1 — HydroGene (CC0)
    'war_drums.wav': 'https://opengameart.org/sites/default/files/horde_war_drums_by_william_hector.wav',
}

def K(pack, f, **o): return dict(src=('k', pack, 'Audio/' + f), **o)
def Z(zipname, inner, **o): return dict(src=('z', zipname, inner), **o)
def F(name, **o): return dict(src=('f', name, None), **o)
def KR(n, pack, stem, **o): return [K(pack, '%s_%03d.ogg' % (stem, i), **o) for i in range(n)]

# ── 효과음: 이름 → 변형 목록 (게임이 무작위로 하나 고름) ──
# 옵션: ss=시작(초) t=길이(초) fade=끝 페이드(초)
SFX = {
    # 근접 공격 — 시대별
    'melee0': KR(3, 'impact-sounds', 'impactWood_heavy'),                       # 원시: 몽둥이·뼈
    'melee1': [Z('sword_clash_starninjas.zip', 'sword_clash.%d.ogg' % i) for i in (1, 2, 3)],   # 중세: 칼 부딪침
    'melee2': [Z('sword_starninjas.zip', 'sword - StarNinjas/sword.%d.ogg' % i) for i in (1, 2, 3)],  # 르네상스: 레이피어
    'melee3': KR(3, 'impact-sounds', 'impactPunch_medium'),                     # 현대: 방패·개머리판
    'melee4': [K('digital-audio', 'phaserDown%d.ogg' % i) for i in (1, 2)],     # 미래: 광검
    'heavy':  KR(3, 'impact-sounds', 'impactPunch_heavy'),                      # 중장갑·선봉장 강타
    # 발사
    'whoosh': [Z('battle_sound_effects.zip', 'battle_sound_effects/swish_%d.wav' % i) for i in (2, 3, 4)],
    'bow':    [Z('battle_sound_effects.zip', 'battle_sound_effects/Bow.wav', t=0.32)],
    'musket': [Z('25-CC0-bang-sfx.zip', 'shot_01.ogg', t=0.32)],
    'rifle':  [Z('25-CC0-bang-sfx.zip', 'shot_02.ogg', t=0.32), Z('gunshot_tabasco.zip', 'sounds/mosin.wav', t=0.55, fade=0.25)],
    'mg':     [Z('25-CC0-bang-sfx.zip', 'shot_03.ogg', t=0.16, fade=0.06)],
    'cannon': [F('cannon_fire.ogg', t=1.3, fade=0.5)] + [Z('25-CC0-bang-sfx.zip', 'cannon_%02d.ogg' % i, t=0.8) for i in (1, 2, 3)],
    'rocket': [K('sci-fi-sounds', 'thrusterFire_000.ogg', t=0.6, fade=0.3), K('sci-fi-sounds', 'thrusterFire_001.ogg', t=0.6, fade=0.3)],
    'volley': [Z('25-CC0-bang-sfx.zip', 'fw_%02d.ogg' % i, t=1.0, fade=0.3) for i in (1, 2)],
    'laser':  KR(3, 'sci-fi-sounds', 'laserSmall'),
    'rail':   KR(2, 'sci-fi-sounds', 'laserLarge'),
    'zap':    [K('digital-audio', 'zap1.ogg'), K('digital-audio', 'zap2.ogg')],
    'ion':    [K('sci-fi-sounds', 'forceField_000.ogg', t=0.9, fade=0.3)],
    # 맞음 · 폭발
    'hit':      KR(3, 'impact-sounds', 'impactSoft_medium'),
    'arrowHit': KR(3, 'impact-sounds', 'impactWood_light'),
    'boomS':    [Z('25-CC0-bang-sfx.zip', 'bang_%02d.ogg' % i, t=0.7, fade=0.25) for i in (1, 2, 3)],
    'boomM':    [Z('100-CC0-SFX.zip', 'explosion.ogg')] + KR(2, 'sci-fi-sounds', 'explosionCrunch'),
    'boomL':    KR(2, 'sci-fi-sounds', 'lowFrequency_explosion'),
    'die':      KR(3, 'impact-sounds', 'impactSoft_heavy'),
    'dieMech':  KR(3, 'impact-sounds', 'impactMetal_heavy'),
    'baseHit':  KR(3, 'impact-sounds', 'impactMining'),
    # 조작 · 연출
    'click':   [K('interface-sounds', 'click_001.ogg')],
    'deny':    [K('interface-sounds', 'error_004.ogg')],
    'coin':    [K('rpg-audio', 'handleCoins.ogg'), K('rpg-audio', 'handleCoins2.ogg')],
    'build':   KR(2, 'impact-sounds', 'impactPlank_medium'),
    'gong':    [Z('100-CC0-SFX.zip', 'gong_01.ogg')],
    'powerUp': [K('digital-audio', 'powerUp1.ogg')],
    'levelUp': [K('digital-audio', 'powerUp2.ogg')],
    'heroCall': [K('rpg-audio', 'drawKnife1.ogg')],
    'heroReady': [K('digital-audio', 'zapThreeToneUp.ogg')],     # 선봉장 재소환 가능 알림
    'warDrum': [F('war_drums.wav', t=2.6, fade=0.8)],
    'recall':  [K('interface-sounds', 'back_001.ogg')],
    'advance': [K('interface-sounds', 'confirmation_002.ogg')],
    'ult':     [K('impact-sounds', 'impactBell_heavy_000.ogg')],
    'heroDown': [K('impact-sounds', 'impactPlate_heavy_000.ogg')],
    'castOld': [Z('25-CC0-bang-sfx.zip', 'fw_03.ogg', t=1.2, fade=0.4)],
    'castFut': [K('sci-fi-sounds', 'forceField_001.ogg', t=1.2, fade=0.4)],
    'win':     [K('music-jingles', 'Steel jingles/jingles_STEEL02.ogg')],
    'lose':    [K('music-jingles', 'Steel jingles/jingles_STEEL01.ogg')],
    'vWin':    [dict(src=('k', 'voiceover-pack', 'Male/you_win.ogg'))],
    'vLose':   [dict(src=('k', 'voiceover-pack', 'Male/you_lose.ogg'))],
    'lookOut': [dict(src=('k', 'voiceover-pack', 'Male/war_look_out.ogg'))],
}

# ── BGM ──
BGM = {
    'menu': F('bgm_menu.mp3'),
    'primal': F('bgm_primal.mp3'),
    'medieval': F('bgm_medieval.mp3'),
    'gunpowder': F('bgm_gunpowder.ogg'),
    'modern': F('bgm_modern.ogg'),
    'future': F('bgm_future.ogg'),
    'epic': F('bgm_epic.ogg'),      # 배경음 선택 2: Epic Combat — Chester01 (CC0). 캐시에 없으면 블레이드 워리어스 assets/audio/bgm/liberate.ogg 를 oga/bgm_epic.ogg 로 복사
    'battle': F('bgm_battle.mp3'),  # 배경음 선택 3: Battle Theme A — cynicmusic (CC0). 캐시에 없으면 블레이드 워리어스 assets/audio/bgm/boss.mp3 를 oga/bgm_battle.mp3 로 복사
    'pursuit': F('bgm_pursuit.wav', loop=True),  # 배경음 선택 4: 결전의 추격 (반복용 원곡이라 자르지 않음)
    'rock': F('bgm_rock.mp3', loop=True),        # 배경음 선택 5: 록 배틀 (반복 구간 원곡)
    'drums': F('war_drums.wav', loop=True),   # 기지 위기 때 겹쳐 트는 북 (원곡이 반복용이라 자르지 않음)
}


def find_ffmpeg(arg):
    if arg: return arg
    p = shutil.which('ffmpeg')
    if p: return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        sys.exit('ffmpeg를 찾지 못했습니다. pip install imageio-ffmpeg 후 다시 실행하거나 --ffmpeg 경로를 주세요.')


def download(cache):
    os.makedirs(os.path.join(cache, 'kenney'), exist_ok=True)
    os.makedirs(os.path.join(cache, 'oga'), exist_ok=True)
    for pack in KENNEY:
        dst = os.path.join(cache, 'kenney', pack + '.zip')
        if os.path.exists(dst): continue
        cj = http.cookiejar.CookieJar()
        op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
        page = op.open(urllib.request.Request('https://kenney.nl/assets/' + pack, headers=UA)).read().decode('utf-8', 'ignore')
        did = re.search(r"data-download-id='([0-9a-f]+)'", page).group(1)
        req = urllib.request.Request('https://kenney.nl/download-link/' + did, headers=dict(UA, Referer='https://kenney.nl/assets/' + pack))
        url = json.loads(op.open(req).read())['url']
        with open(dst, 'wb') as f: f.write(op.open(urllib.request.Request(url, headers=UA)).read())
        print('받음 Kenney', pack)
    for name, url in OGA.items():
        dst = os.path.join(cache, 'oga', name)
        if os.path.exists(dst): continue
        with open(dst, 'wb') as f: f.write(urllib.request.urlopen(urllib.request.Request(url, headers=UA)).read())
        print('받음 OGA', name)


def resolve(cache, tmp, src):
    kind, a, b = src
    if kind == 'f': return os.path.join(cache, 'oga', a)
    zp = os.path.join(cache, 'kenney', a + '.zip') if kind == 'k' else os.path.join(cache, 'oga', a)
    with zipfile.ZipFile(zp) as z:
        names = z.namelist()
        hit = [n for n in names if n.replace('\\', '/').endswith(b)]
        if not hit: raise FileNotFoundError('%s 안에 %s 없음' % (zp, b))
        out = os.path.join(tmp, re.sub(r'[^A-Za-z0-9_.-]', '_', a + '__' + b))
        with open(out, 'wb') as f: f.write(z.read(hit[0]))
        return out


def run(ff, args):
    r = subprocess.run([ff, '-hide_banner', '-y'] + args, capture_output=True, text=True, encoding='utf-8', errors='ignore')
    if r.returncode: raise RuntimeError(r.stderr[-800:])
    return r.stderr


def peak_db(ff, path):
    m = re.search(r'max_volume: (-?[0-9.]+) dB', run(ff, ['-i', path, '-af', 'volumedetect', '-f', 'null', '-']))
    return float(m.group(1)) if m else 0.0


def make_sfx(ff, inp, out, o):
    trim = ['-ss', str(o['ss'])] if o.get('ss') else []
    if o.get('t'): trim += ['-t', str(o['t'])]
    tmpw = out + '.tmp.wav'
    af = 'silenceremove=start_periods=1:start_threshold=-45dB'
    if o.get('t'):
        fd = o.get('fade', 0.08); af += ',afade=t=out:st=%.3f:d=%.3f' % (max(0, o['t'] - fd), fd)
    run(ff, trim + ['-i', inp, '-ac', '1', '-ar', '44100', '-af', af, tmpw])
    g = -1.0 - peak_db(ff, tmpw)
    run(ff, ['-i', tmpw, '-af', 'volume=%.2fdB' % g, '-c:a', 'libmp3lame', '-b:a', '64k', out])
    os.remove(tmpw)


def make_bgm(ff, inp, out, o):
    af = 'loudnorm=I=-19:TP=-1.5:LRA=11'
    if not o.get('loop'):
        af = 'silenceremove=start_periods=1:start_threshold=-55dB,areverse,silenceremove=start_periods=1:start_threshold=-55dB,areverse,' + af
    run(ff, ['-i', inp, '-af', af, '-ar', '44100', '-ac', '2', '-c:a', 'libmp3lame', '-b:a', '96k', out])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cache', default=os.path.join(tempfile.gettempdir(), 'voa_audio_cache'))
    ap.add_argument('--ffmpeg')
    ap.add_argument('--sfx-only', action='store_true', help='효과음만 다시 만들기 (BGM 변환 생략)')
    a = ap.parse_args()
    ff = find_ffmpeg(a.ffmpeg)
    download(a.cache)
    sfx_dir, bgm_dir = os.path.join(ROOT, 'audio', 'sfx'), os.path.join(ROOT, 'audio', 'bgm')
    dirs = (sfx_dir,) if a.sfx_only else (sfx_dir, bgm_dir)
    for d in dirs:   # 폴더째 지우면 OneDrive·구글 드라이브 동기화가 폴더를 잡고 있어 실패할 수 있어 파일만 지움
        os.makedirs(d, exist_ok=True)
        for x in os.listdir(d): os.remove(os.path.join(d, x))
    data = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name, vs in SFX.items():
            data[name] = []
            for i, v in enumerate(vs):
                out = os.path.join(sfx_dir, '%s_%d.mp3' % (name, i + 1))
                make_sfx(ff, resolve(a.cache, tmp, v['src']), out, v)
                with open(out, 'rb') as f: data[name].append(base64.b64encode(f.read()).decode())
        for name, v in ({} if a.sfx_only else BGM).items():
            make_bgm(ff, resolve(a.cache, tmp, v['src']), os.path.join(bgm_dir, name + '.mp3'), v)
    js = '// 자동 생성: tools/make_audio.py — 직접 고치지 마세요 (효과음 base64)\nwindow.VOA_SFX=' + json.dumps(data, separators=(',', ':')) + ';\n'
    with open(os.path.join(ROOT, 'audio', 'sfx_data.js'), 'w', encoding='utf-8') as f: f.write(js)
    sz = lambda d: sum(os.path.getsize(os.path.join(d, x)) for x in os.listdir(d))
    print('효과음 %d종 %d파일 %.0fKB · BGM %d곡 %.1fMB · sfx_data.js %.0fKB' % (
        len(SFX), sum(len(v) for v in SFX.values()), sz(sfx_dir) / 1024, len(BGM), sz(bgm_dir) / 1048576, len(js) / 1024))


if __name__ == '__main__':
    main()
