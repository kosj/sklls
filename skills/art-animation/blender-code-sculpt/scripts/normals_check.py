"""뒤집힌 부품 찾기: 축을 둘러싼 껍데기(갑옷, 띠, 통)가 안쪽을 보고 있으면 실패한다.
가슴의 문장처럼 한쪽에 붙은 납작한 부품은 이 방법으로 잴 수 없다.

사용: blender -b -P normals_check.py -- model.blend cuirass,band [--min 0.6] [--center 0,0]
      python3 normals_check.py model.glb cuirass        (pip bpy)
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sculpt_kit as K  # noqa: E402


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    path, names, low = a[0], a[1].split(","), float(opt("--min", "0.6"))
    center = tuple(float(v) for v in opt("--center", "0,0").split(","))
    if path.endswith(".blend"):
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    bad = 0
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None:
            print(f"{n}: 물체가 없다")
            bad += 1
            continue
        r = K.outward_ratio(o, center)
        bad += r < low
        print(f"{n}: 바깥을 보는 비율 {r:.2f}{'  ← 뒤집힘' if r < low else ''}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
