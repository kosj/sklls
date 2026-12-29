"""Compile every custom-node (HLSL) code of pnbk_fx_materials.py with dxc of the Windows SDK: seconds instead of an engine turn. No engine, writes nothing.

    python pnbk_fx_hlsl_check.py        prints "<node> ok / FAIL <error>" and "failed n of m"
Another character: point the file name below at its material script; it must build its nodes through a function custom(mat, code, inputs, ...) of the library it loads.
"""
import sys, subprocess, tempfile, os, glob, re
from unittest.mock import MagicMock
U = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, U)
sys.dont_write_bytecode = True
sys.modules['unreal'] = MagicMock()
from pathlib import Path
codes = []
def fake_custom(mat, code, inputs, out_type, x=-300, y=0, desc='PN'):
    codes.append((desc, code, [i[0] for i in inputs], str(out_type))); return MagicMock()
def hook(lib):
    """The material script loads its own copy of the library: patch that copy. Nothing may be written (a fake run once replaced the real receipt)."""
    lib.custom = fake_custom
    lib.write_receipt = lambda *a, **k: None
    lib.OUT = Path(tempfile.mkdtemp())
    lib.problem = lambda t: None      # with a mocked engine its own checks mean nothing
f = Path(U) / 'pnbk_fx_materials.py'
text = f.read_text(encoding='utf-8')
assert text.count('_spec.loader.exec_module(lib)\n') == 1
sys.argv = ['x']
exec(compile(text.replace('_spec.loader.exec_module(lib)\n', '_spec.loader.exec_module(lib)\nhook(lib)\n'), str(f), 'exec'), {'__file__': str(f), '__name__': 'check', 'hook': hook})
assert codes, 'no code captured'
F3 = {'PC', 'NRM', 'VNRM', 'CAM', 'WP', 'PP', 'CP', 'Stone'}
def typ(n, code):
    """Type of an input: by its name, else by the widest swizzle the code uses on it."""
    if n.endswith('Tex') or n in ('Data', 'Motion', 'Tex'): return 'tex'
    if n == 'UV': return 'float2'
    if n in F3 or (n.startswith('Col') and n != 'Cols') or n.endswith('Tint'): return 'float3'
    used = [max('xyzwrgba'.index(c) % 4 for c in w) for w in re.findall(r'\b%s\.([xyzw]+|[rgba]+)\b' % n, code)]
    return 'float%d' % (max(used) + 1) if used and max(used) else 'float'
# what the engine puts round a node, as far as our nodes use it
ENGINE = 'struct PNView { uint StateFrameIndexMod8; }; static PNView View = (PNView)0;\nstruct PNParameters { float4 SvPosition; }; static PNParameters Parameters = (PNParameters)0;\n'
dxc = sorted(glob.glob(r'C:\Program Files (x86)\Windows Kits\10\bin\*\x64\dxc.exe'))[-1]
bad = 0
seen = set()
for desc, code, names, out in codes:
    if (desc, code) in seen: continue
    seen.add((desc, code))
    ret = 'float' + (re.search(r'FLOAT([234])', out) or [0, ''])[1]
    args, call, decl = [], [], ''
    for i, n in enumerate(names):
        t = typ(n, code)
        if t == 'tex':
            args.append('Texture2D %s, SamplerState %sSampler' % (n, n)); decl += 'Texture2D g%d; SamplerState s%d;\n' % (i, i); call.append('g%d, s%d' % (i, i))
        else:
            args.append('%s %s' % (t, n)); decl += 'cbuffer c%d { %s v%d; };\n' % (i, t, i)
            call.append({'float': 'v%d*u.x', 'float2': 'u*v%d', 'float3': 'v%d*u.xyx', 'float4': 'v%d*u.xyxy'}[t] % i)
    src = ('#define Texture2DSample(T,S,uv) T.Sample(S,uv)\n#define Texture2DSampleLevel(T,S,uv,l) T.SampleLevel(S,uv,l)\n#define Texture2DSampleGrad(T,S,uv,x,y) T.SampleGrad(S,uv,x,y)\n' + ENGINE + decl +
           '%s f(%s)\n{\n#line 1 "%s"\n%s\n}\nfloat4 main(float2 u:TEXCOORD0):SV_Target{ return f(%s)%s; }\n' % (ret, ', '.join(args), desc.replace(' ', '_'), code, ', '.join(call), {'float4': '', 'float3': '.xyzx', 'float2': '.xyxy', 'float': '.xxxx'}[ret]))
    with tempfile.NamedTemporaryFile('w', suffix='.hlsl', delete=False, encoding='utf-8') as h: h.write(src)
    p = subprocess.run([dxc, '-T', 'ps_6_0', '-E', 'main', h.name, '-Fo', os.devnull], capture_output=True, text=True)
    err = [l for l in (p.stderr + p.stdout).splitlines() if 'error' in l]
    print('%-18s %s' % (desc, 'ok' if p.returncode == 0 else 'FAIL ' + ' | '.join(err[:4]))); bad += p.returncode != 0
    os.unlink(h.name)
print('failed', bad, 'of', len(seen))
