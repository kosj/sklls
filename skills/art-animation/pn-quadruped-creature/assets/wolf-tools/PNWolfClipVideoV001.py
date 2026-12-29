# Puts two views of each clip side by side with a caption: game speed first, then half speed. System Python (Pillow).
#   PNWolfClipVideoV001.py <frames dir> <out dir> [first | rest | hand]      first = the three clips the user chose on 12-28, rest = the other nine, hand = made without VARCO
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
src, out = Path(sys.argv[1]), Path(sys.argv[2]); which = sys.argv[3] if len(sys.argv) > 3 else 'first'; out.mkdir(parents=True, exist_ok=True); [p.unlink() for p in out.glob('v_*.png')]
big, small = ImageFont.truetype('malgunbd.ttf', 26), ImageFont.truetype('malgun.ttf', 19); k = 0
# views, caption, expected frames of the longer one, times at game speed, times at half speed, frames the last picture stays (one-shots only)
SETS = {'first': ((('Walk_Side', 'Walk_Q'), '걷기  초속 100cm', 30, 3, 1, 0), (('Run_Side', 'Run_Q'), '달리기  초속 380cm', 30, 3, 1, 0), (('StrafeL_Q', 'StrafeR_Q'), '왼쪽, 오른쪽 옆걸음  초속 48cm', 34, 3, 1, 0)),
        'rest': ((('Gallop_Side', 'Gallop_QW'), '1. 전력 질주  초속 600cm', 24, 4, 1, 0), (('TrotL_Q', 'TrotR_Q'), '2. 빠른 옆걸음, 왼쪽과 오른쪽  초속 79cm', 26, 3, 1, 0), (('SpinL_QW', 'SpinR_QW'), '3. 제자리 돌기, 왼쪽과 오른쪽  초당 60도', 76, 1, 0, 0),
                 (('HitFront_Side', 'HitBack_Side'), '4. 맞기, 앞에서(왼쪽 화면) 뒤에서(오른쪽 화면)', 40, 2, 1, 10), (('HitLeft_FrontW', 'HitRight_FrontW'), '5. 맞기, 늑대의 왼쪽과 오른쪽에서', 36, 2, 1, 10),
                 (('DeathL_Side', 'DeathL_Down'), '6. 죽기, 원래 길이 2.13초', 65, 1, 1, 15), (('DeathGame_Side', 'DeathGame_Down'), '7. 죽기, 지금 게임 칸에 맞춘 0.8초', 25, 2, 1, 15), (('Rise_Side', 'Rise_QW'), '8. 일어나기  2.83초', 86, 1, 0, 15)),
        'hand': ((('Idle_Side', 'Idle_Face'), '1. 서 있기  6초', 180, 1, 0, 0), (('IdleGame_Side', 'IdleGame_Face'), '2. 서 있기, 지금 게임 칸에 맞춘 1초', 30, 4, 0, 0), (('Bite_Wide', 'Bite_Face'), '3. 물기  2초, 0.5초에 문다', 60, 2, 1, 12),
                 (('Leap_Wide', 'Leap_WideQ'), '4. 도약  2.3초, 0.98초에 문다', 69, 2, 1, 12), (('Howl_Tall', 'Howl_TallQ'), '5. 해를 보고 울기  7초', 210, 1, 0, 15))}
for shots, title, want, full, half, stay in SETS[which]:
    fr = [[Image.open(p).convert('RGB') for p in sorted(src.glob(f'{v}_*.png'))] for v in shots]; n = max(len(f) for f in fr); assert n == want and (stay or len({len(f) for f in fr}) == 1), (shots, [len(f) for f in fr]); w, h = fr[0][0].size
    for rep, hold, note in ((full, 1, '게임 속도'), (half, 2, '절반 속도')):
        for i in range(rep * (n * hold + stay)):
            q = i % (n * hold + stay) // hold; im = Image.new('RGB', (w * 2, h + 44), (18, 20, 24)); [im.paste(f[min(q, len(f) - 1)], (j * w, 44)) for j, f in enumerate(fr)]; d = ImageDraw.Draw(im); d.text((14, 4), title, font=big, fill=(240, 240, 240)); d.text((w * 2 - 110, 9), note, font=small, fill=(255, 200, 110)); im.save(out / f'v_{k:04d}.png', compress_level=1); k += 1
print(k, 'frames', im.size, round(k / 30, 1), 's')
