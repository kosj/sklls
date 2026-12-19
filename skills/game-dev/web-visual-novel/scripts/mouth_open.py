#!/usr/bin/env python3
"""립싱크용 입 벌린 그림 만들기: 표정 편집본(입 닫힘)과 그것을 한 번 더 편집한 입 벌린 그림에서 입만 떼어
게임 스탠딩(<set>_<표정>.webp)에 붙여 <set>_<표정>_o.webp 를 만들고, 세트마다 입 상자(stage_meta.<set>.mouth)를 구한다.

  python3 mouth_open.py jobs.json            # 결과 파일을 쓰고 stage_meta 에 넣을 mouth 를 JSON으로 출력
  python3 mouth_open.py jobs.json --dry-run  # 파일은 쓰지 않고 상자만

jobs.json 예:
  {"ch_dir": "images/ch",
   "sets": {"sh": {"face": [461, 233, 667, 451],
                   "items": [{"ex": "s", "closed": "raw/ex_sh_s.png", "open": "raw/o_sh_s.png"}]}}}
  face   = 원본(편집본) 픽셀 좌표의 얼굴 상자 x0,y0,x1,y1. 입은 이 상자의 아래쪽 가운데에서만 찾는다.
  closed = 스탠딩의 그 표정 얼굴을 만든 편집본(입 닫힘). open = closed 를 '입만 벌려' 다시 편집한 그림.

하는 일
  1. closed 와 open 의 차이를 흐려 얼굴 아래쪽 가운데(코 아래~턱 위)만 본다.
  2. 차이 덩어리 중 '차이의 합'이 가장 큰 것을 입으로 고른다. 면적이 가장 큰 것을 고르면
     편집하며 조금 밀린 턱선이 잡혀 입은 그대로인 그림이 나온다(무명검에서 겪음).
  3. 그 덩어리를 넓혀(15px) 부드럽게 한 뒤 스탠딩에 open 을 그 부분만 덮는다(알파는 스탠딩 것).
  4. 세트의 모든 입 덩어리를 덮는 상자를 2.5배로 넓혀 mouth 로 낸다. 엔진 셰이더는 상자 가장자리 30%를 흐리게 섞으므로
     가운데 40%가 입 덩어리를 다 덮어야 한다.
  5. _o 그림은 입 상자 밖을 비운다(투명). 엔진은 상자 안만 쓰므로 그림 한 장이 100KB → 8KB 안팎이 된다.
  편집본 바깥 영역 평균 차이(off)가 8을 넘으면 편집이 그림을 밀었다는 뜻이니 그 장은 다시 만든다.
"""
import json, os, sys
import numpy as np, cv2
from PIL import Image

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    job = json.load(open(sys.argv[1])); dry = '--dry-run' in sys.argv
    base = os.path.dirname(os.path.abspath(sys.argv[1])); P = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    ch = P(job.get('ch_dir', 'images/ch')); out = {}; bad = []
    for st, cfg in job['sets'].items():
        x0, y0, x1, y1 = cfg['face']; ub = [1e9, 1e9, -1, -1]; made = []
        for it in cfg['items']:
            ed = np.asarray(Image.open(P(it['closed'])).convert('RGB'), np.float32); H, W = ed.shape[:2]
            op = np.asarray(Image.open(P(it['open'])).convert('RGB').resize((W, H), Image.LANCZOS), np.float32)
            cx, cy, rx, ry = (x0+x1)/2, (y0+y1)/2, (x1-x0)/2*1.12, (y1-y0)/2*1.18
            yy, xx = np.mgrid[0:H, 0:W]; ell = ((xx-cx)/rx)**2 + ((yy-cy)/ry)**2
            region = (ell < 1.0) & (yy > cy + ry*0.2) & (yy < cy + ry*0.95) & (np.abs(xx - cx) < rx*0.5)
            d = cv2.GaussianBlur(np.abs(ed-op).mean(2), (0, 0), 2) * region
            n, lab, _, _ = cv2.connectedComponentsWithStats((d > 16).astype(np.uint8))
            off = float(np.abs(ed-op).mean(2)[ell > 2.2].mean())
            if n <= 1:
                bad.append((st, it['ex'], '입 차이를 찾지 못함')); continue
            k = 1 + int(np.argmax([float(d[lab == i].sum()) for i in range(1, n)]))
            m = cv2.dilate((lab == k).astype(np.float32), np.ones((15, 15), np.uint8))
            ys, xs = np.where(m > 0)
            ub = [min(ub[0], xs.min()/W), min(ub[1], ys.min()/H), max(ub[2], xs.max()/W), max(ub[3], ys.max()/H)]
            if off > 8: bad.append((st, it['ex'], 'off=%.1f (편집이 그림을 밀었음)' % off))
            if dry: continue
            spr = Image.open(os.path.join(ch, '%s_%s.webp' % (st, it['ex']))).convert('RGBA'); sw, sh = spr.size
            s = np.asarray(spr, np.float32)
            o = np.asarray(Image.fromarray(op.astype(np.uint8)).resize((sw, sh), Image.LANCZOS), np.float32)
            mm = cv2.resize(cv2.GaussianBlur(m, (0, 0), 5), (sw, sh), interpolation=cv2.INTER_AREA)[..., None]
            rgb = s[..., :3]*(1-mm) + o*mm
            made.append(('%s_%s_o.webp' % (st, it['ex']), np.dstack([rgb.clip(0, 255), s[..., 3]]).astype(np.uint8)))
        if ub[2] < 0: continue
        w, h = ub[2]-ub[0], ub[3]-ub[1]; mx, my = (ub[0]+ub[2])/2, (ub[1]+ub[3])/2
        box = [round(mx-w*1.25, 4), round(my-h*1.25, 4), round(w*2.5, 4), round(h*2.5, 4)]; out[st] = box
        for name, im in made:
            H, W = im.shape[:2]; keep = np.zeros((H, W), bool)
            keep[max(0, int(box[1]*H)-2):int((box[1]+box[3])*H)+3, max(0, int(box[0]*W)-2):int((box[0]+box[2])*W)+3] = True
            im[~keep] = 0
            Image.fromarray(im, 'RGBA').save(os.path.join(ch, name), quality=90, method=6)
    print(json.dumps({'mouth': out, 'problems': bad}, ensure_ascii=False, indent=1))
    sys.exit(1 if bad else 0)

if __name__ == '__main__':
    main()
