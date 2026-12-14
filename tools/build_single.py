# -*- coding: utf-8 -*-
"""휴대폰·배포용 단일 HTML 만들기 — 소리 파일을 HTML 안에 넣는다

    python tools/build_single.py            # 효과음 + BGM 전부 포함 (약 15MB)
    python tools/build_single.py --no-bgm   # 효과음만 포함 (약 0.8MB, BGM 없음)

결과: dist/선봉장_시대를가르다_단일.html
(구글 드라이브 앱처럼 옆 폴더 파일을 못 읽는 환경에서도 소리가 난다)
"""
import base64, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, '선봉장_시대를가르다.html')
OUT = os.path.join(ROOT, 'dist', '선봉장_시대를가르다_단일.html')
TAG = '<script src="audio/sfx_data.js"></script>'


def main():
    html = open(SRC, encoding='utf-8').read()
    if html.count(TAG) != 1: sys.exit('HTML에서 효과음 스크립트 줄을 찾지 못했습니다: ' + TAG)
    sfx = open(os.path.join(ROOT, 'audio', 'sfx_data.js'), encoding='utf-8').read()
    inline = '<script>\n' + sfx + '</script>'
    if '--no-bgm' not in sys.argv:
        bgm_dir = os.path.join(ROOT, 'audio', 'bgm')
        data = {}
        for f in sorted(os.listdir(bgm_dir)):
            if f.endswith('.mp3'):
                with open(os.path.join(bgm_dir, f), 'rb') as fp:
                    data[f[:-4]] = 'data:audio/mpeg;base64,' + base64.b64encode(fp.read()).decode()
        inline += '\n<script>window.VOA_BGM=' + json.dumps(data, separators=(',', ':')) + ';</script>'
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='') as f: f.write(html.replace(TAG, inline))
    print('만듦: %s (%.1fMB)' % (os.path.relpath(OUT, ROOT), os.path.getsize(OUT) / 1048576))


if __name__ == '__main__':
    main()
