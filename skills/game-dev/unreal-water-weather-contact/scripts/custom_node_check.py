#!/usr/bin/env python3
"""Compiles the HLSL text of a material Custom node with dxc, outside the engine. Exit code 1 when it does not compile.
A mistake in such a text can stop the editor without a word, and every try costs a start of the engine.

    python custom_node_check.py node.hlsl --inputs "UV:float2, P:float3, T:float, Web:texture" --outputs "Rough:float, Nrm:float3" --returns float4

It finds wrong syntax, names and types. It does not know the engine's own functions: add a line for each one the text calls to a file and give it with --stub.
dxc comes with the Windows SDK; another place: --dxc <path> or the variable DXC."""
import argparse, glob, os, pathlib, subprocess, sys, tempfile

STUB = '''#define Texture2DSample(T, S, U) T.Sample(S, U)
#define Texture2DSampleLevel(T, S, U, L) T.SampleLevel(S, U, L)
#define Texture2DSampleGrad(T, S, U, X, Y) T.SampleGrad(S, U, X, Y)
struct FMaterialPixelParameters { float3 CameraVector; float3 WorldNormal; float4 SvPosition; float2 TexCoords[4]; };
struct FViewStub { float4x4 TranslatedWorldToView; float4x4 ViewToClip; float GameTime; float RealTime; uint StateFrameIndexMod8; };
static FViewStub View = (FViewStub)0; static FViewStub ResolvedView = (FViewStub)0;
'''


def pairs(text):
    out = []
    for item in filter(None, (q.strip() for q in text.split(','))):
        name, _, kind = item.partition(':')
        out.append((name.strip(), kind.strip() or 'float'))
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('text'); a.add_argument('--inputs', default=''); a.add_argument('--outputs', default=''); a.add_argument('--returns', default='float3'); a.add_argument('--stub'); a.add_argument('--dxc', default=os.environ.get('DXC', ''))
    o = a.parse_args()
    dxc = o.dxc or next(iter(sorted(glob.glob('C:/Program Files (x86)/Windows Kits/10/bin/*/x64/dxc.exe'), reverse=True)), '')
    if not dxc:
        sys.exit('dxc not found: give --dxc')
    code = pathlib.Path(o.text).read_text(encoding='utf-8')
    top, signature, call, values = STUB, ['FMaterialPixelParameters Parameters'], ['(FMaterialPixelParameters)0'], []
    if o.stub:
        top += pathlib.Path(o.stub).read_text(encoding='utf-8') + '\n'
    for name, kind in pairs(o.inputs):
        if kind.lower() in ('texture', 'texture2d'):
            top += f'Texture2D {name}; SamplerState {name}Sampler;\n'
        else:
            values.append(f'{kind} In_{name};'); signature.append(f'{kind} {name}'); call.append(f'In_{name}')
    outs = pairs(o.outputs)
    signature += [f'inout {kind} {name}' for name, kind in outs]; call += [f'Out_{name}' for name, _ in outs]
    top += 'cbuffer Values { ' + ' '.join(values or ['float In_Unused;']) + ' };\n'
    lines = top.count('\n') + 2
    body = f'{o.returns} Node({", ".join(signature)}) {{\n{code}\n}}\n'
    body += 'float4 main(float4 Pos : SV_Position) : SV_Target { ' + ' '.join(f'{kind} Out_{name} = ({kind})0;' for name, kind in outs)
    body += f' {o.returns} R = Node({", ".join(call)}); float Sum = dot((float4)0 + length(R), 1);' + ''.join(f' Sum += length(Out_{name});' for name, _ in outs) + ' return Sum; }\n'
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / 'node_check.hlsl'; f.write_text(top + '\n' + body, encoding='utf-8')
        r = subprocess.run([dxc, '-T', 'ps_6_0', '-E', 'main', '-HV', '2021', '-Fo', str(f) + '.bin', str(f)], capture_output=True, text=True)
    print(f'lines of the report start at {lines + 1}: subtract {lines}')
    print('ok' if r.returncode == 0 else 'FAILED\n' + '\n'.join(q[:240] for q in r.stderr.splitlines() if 'error' in q or 'warning' in q))
    sys.exit(1 if r.returncode else 0)


if __name__ == '__main__':
    main()
