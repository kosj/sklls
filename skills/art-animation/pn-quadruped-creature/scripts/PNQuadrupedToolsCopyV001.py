# Copies the wolf's tools (MON_002) for another four-legged animal, so that they can never write over the wolf: file names, Blender objects, asset paths, receipts and
# source folders all get the new name. Writes PN<Name>ToolsTodo.md next to them: the known places that still hold the wolf's numbers. There may be more: judge every result by eye.
#   python PNQuadrupedToolsCopyV001.py --name Boar --folder MON_004_Boar [--height <cm, sole to top>] [--old-mesh </Game/...>] [--old-anims </Game/.../AS_PNBoar_>] [--out <folder>] [--force]
# Later, once the game mesh exists and its height is known (<game>_Check.json), only the size in the tools that were already copied (keeps every number you measured):
#   python PNQuadrupedToolsCopyV001.py --name Boar --folder MON_004_Boar --resize --mesh-height <scan units> --height <cm>
# System Python, no packages. Copies text only; runs in a second; never touches the wolf's files. Stops if a tool of the wolf changed so much that a number below is no longer found.
import argparse, re, sys
from pathlib import Path
ROOT = Path.cwd(); SRC = Path(__file__).resolve().parents[1] / 'assets/wolf-tools'      # public copy: run it in your project's root, the wolf's tools lie beside this script
ap = argparse.ArgumentParser(); [ap.add_argument(x, required=True) for x in ('--name', '--folder')]; [ap.add_argument(x) for x in ('--mesh-height', '--height', '--old-mesh', '--old-anims', '--out')]; [ap.add_argument(x, action='store_true') for x in ('--force', '--resize')]
a = ap.parse_args(); NAME = a.name; assert re.fullmatch(r'[A-Z][A-Za-z0-9]*', NAME) and 'wolf' not in NAME.lower(), 'a name like Boar, and not the wolf\'s own'; assert re.fullmatch(r'[A-Za-z0-9_]+', a.folder) and not a.folder.startswith('MON_002'), 'a folder like MON_004_Boar, not the wolf\'s'
OUT = Path(a.out).resolve() if a.out else ROOT / 'Docs/Characters' / a.folder / 'Tools'; assert OUT != SRC, 'this is the wolf itself'; H = float(a.height) if a.height else None; CM = H / float(a.mesh_height) if H and a.mesh_height else None
a.old_mesh, a.old_anims = (x and re.sub(r'^.*?(?=/Game/)', '', x) for x in (a.old_mesh, a.old_anims))      # Git Bash turns /Game/... into C:/Program Files/Git/Game/...
CM0, H0 = 113.6, 89.94      # the wolf: cm per scan unit, height in cm
num = lambda v: re.escape(f'{v:g}') + r'(?![\d.]*\d)'
def sized(t, cm0, h0, cm, h):      # only where the number is the size: "CM = 113.6", "* 113.6", "* 1136" (mm), "1 unit = 113.6 cm", "hi.z - 89.94"
    if cm: t = re.sub(r'([Cc][Mm] = |\* |1 unit = |1 unit becomes )' + num(cm0), lambda m: m[1] + f'{cm:g}', t); t = re.sub(r'(\* )' + num(cm0 * 10), lambda m: m[1] + f'{cm * 10:g}', t)
    return re.sub(r'(hi\.z - )' + num(h0), lambda m: m[1] + f'{h:g}', t) if h else t
if a.resize:
    assert CM, '--resize needs --mesh-height and --height'; todo = OUT / f'PN{NAME}ToolsTodo.md'; t = todo.read_text(encoding='utf-8'); m = re.search(r'<!-- size (\S+) (\S+) -->', t); cm0, h0 = float(m[1]), float(m[2]); new = float(f'{CM:.5g}'); n = 0
    for f in sorted(OUT.glob('PN*.*')):
        if f.suffix in ('.py', '.sh', '.ps1'): x = f.read_bytes().decode('utf-8'); y = sized(x, cm0, h0, new, H); n += x != y; x != y and f.write_bytes(y.encode('utf-8'))
    todo.write_text(re.sub(r'- Size: .*', f'- Size: set to {new:g} cm per scan unit, {H:g} cm high.', t.replace(m[0], f'<!-- size {new:g} {H:g} -->')), encoding='utf-8', newline='\n'); sys.exit(print(f'{cm0:g} -> {new:g} cm per scan unit, height {h0:g} -> {H:g} cm, in {n} tools') or 0)
OLD_MESH, OLD_ANIMS = '/Game/Characters/AnimalVarietyPack/Wolf/Meshes/SK_Wolf', '/Game/ACE/M01/Art/Wolf/AS_PNWolf_'      # today's wolf in the game, only used to compare with
SKIP = ('PNWolfBoss',)      # the pack leader is a recoloured wolf
SEAM = 'neck seam: must follow G0 and G1 of HeadRepair'; FRONT = 'the head end is taken to be the higher end of the body. For an animal that carries its head low, look at the first picture: if the tail is in front, turn the < into >'
# (tool, a text that must be in the wolf's version, what to do for the new animal). In the order of the work.
TODO = [
    ('PNMonsterMeshReviewV001.py', '# the head end is the higher one', FRONT),
    ('PNWolfHeadPlaneV001.py', '.max(): f = -f', FRONT),
    ('PNWolfHeadPlaneV001.py', '(Q[:, 1] > .3) & (Q[:, 1] < .92)', 'windows in scan units: trunk (y .3-.92, z over .45), head (y under .30, z over .5), the .08 between two ear tips. The first guess needs two ears that stand up; for hanging ears or horns put the two tips into t1 and t2 by hand'),
    ('PNWolfHeadRepairV001.py', '.max(): f = -f', FRONT),
    ('PNWolfHeadRepairV001.py', 'G0, G1 = .19, .25', 'same trunk window; g (skull to withers), G0 and G1 = where the neck is equally wide left and right (table printed by HeadPlane); which half of the head is the good one (the wolf: left)'),
    ('PNWolfHeadRepairV001.py', '[0, 113, 153, 204, 255]', 'brightness curve: 5, 50 and 95 % of the scan texture\'s brightness over the animal, set against the same three of the chosen picture (cut out the animal, not the background)'),
    ('PNWolfSculptV001.py', '[.048, .96, .49]', 'box around the torn strip at the wolf\'s tail root, a defect of that one scan. Put your own defect there, or cut nothing: then also give w no share around "spot", or the wolf\'s place is still smoothed'),
    ('PNWolfSculptV001.py', 'sm(g - .256, .006, .018)', SEAM + ' (the end of the seam, .256); the middle line under it'),
    ('PNWolfOpeningsV001.py', 'UP = [(-.075, .5362)', 'lip lines UP and LO, mouth pocket (wu, wl, roof, flo), eye outline LID and C0, eyeball R_EYE and EYE: read them off the pictures of HeadRuler'),
    ('PNWolfOpeningsV001.py', '(P[:, 1] < .026)', 'window in which the cut lip edge is rounded'),
    ('PNWolfReduceV001.py', '[0, -.012, .545]', 'places that keep more triangles: face, eyes, mouth, paws. Leave the factor near .01'),
    ('PNWolfUnwrapV001.py', 'lab[(g < .075)', 'the plane that cuts the head off'),
    ('PNWolfUnwrapV001.py', 'yb = P[:, 1] < .6', 'the line between front and hind legs'),
    ('PNWolfUnwrapV001.py', '(TAIL, tip(P[:, 2] > .1, P[:, 1]), .385)', 'length along the skin of tail, legs and ears; the ears start from the highest point left and right, which a hump, bristles or horns would win; the sole height .0105. Keep the twelve region numbers: skeleton, fur and textures use them'),
    ('PNWolfUnwrapV001.py', '(y > -.048) & (y < .0475)', 'where the mouth pocket begins and ends'),
    ('PNWolfUnwrapV001.py', 'np.interp(Y, [.12, .25, .4, .9, .97]', 'height of the belly line; three lines below the same for the chin: the slits run there'),
    ('PNWolfPartsV001.py', 'UPA = np.array(', 'teeth: arches UPA and LOA, canines, molars; tongue; eye colours. Tusks and horns are new parts'),
    ('PNWolfPartsV001.py', 'zl = lambda y', 'a second copy of the lower lip line LO'),
    ('PNWolfTexturesV001.py', '.185, .275)', SEAM),
    ('PNWolfTexturesV001.py', 'np.interp(L, [0, .12', 'colour grading towards the chosen picture'),
    ('PNWolfTexturesV001.py', 'U = ((X * sd - .036)', 'eye place, tear stains, lids, scar, nose, lip lines (one more copy of UP and LO), ribs: everything from here to the end of the block is drawn for the wolf'),
    ('PNWolfAssembleV001.py', 'near = (rho < .024)', 'how far the lids reach round the eye, in scan units'),
    ('PNWolfAssembleV001.py', 'base = close(close(P, 1, .33, .06)', 'how far the lids hang at rest (.33 upper, .06 lower) and when shut'),
    ('PNWolfPoseTestV001.py', 'HINGE = np.array([0, .078, .602])', 'jaw joint, corner of the mouth (.0212, .5662), the three jaw angles of the trial'),
    ('PNWolfRigFrameV001.py', 'k = Q[:, 1] > .45', 'the part behind the neck that never moved'),
    ('PNWolfRigFrameV001.py', 'smooth(X[:, 2], .42, .52)', 'must do the same turn and neck bend as HeadRepair: copy its numbers'),
    ('PNWolfBones.py', 'neck_02=np.array([0, .245, .642])', 'joints that do not come from VARCO: shoulder blades, second neck bone, head, jaw, tongue, ears, last tail bone, and the ends in E'),
    ('PNWolfSkeletonV001.py', 'mir = g0[i] < .21', SEAM + ' (its middle)'),
    ('PNWolfSkeletonV001.py', 'hd = 1 - ss(g, .030, .120)', 'where the stiff head turns into neck'),
    ('PNWolfSkeletonV001.py', 'ss(P[:, 2], .365, .425)', 'windows for belly, groin, chest and lower legs; ears; the jaw rule'),
    ('PNWolfRetargetV001.py', "opt.get('about', '0,.55')", 'the point the animal spins around'),
    ('PNWolfRetargetV001.py', 'wl_ = ss(np.abs(rl)', 'how the front legs hang once the body has rolled over'),
    ('PNWolfClips.sh', 'PNWolf_Varco$c', 'names of the downloaded GLB files'),
    ('PNWolfClips.sh', 'speed=380', 'clip list, lengths and ground speeds of the game (walk 100 cm/s; chase from GetMonsterSpec in PNM01MonsterComponent.cpp), stride options. First check that the bought clips suit the animal: they are dog clips'),
    ('PNWolfPoseV001.py', '.85 * (180 - ang(dd)) - 21', 'how the hock folds with the knee, and the limits -6 (hind) and -28 (front). The last line of HockCheck gives the rule for your own bought clips'),
    ('PNWolfPoseV001.py', '[0, -.030, .610]', 'nose and head joint, only for the printed muzzle angle'),
    ('PNWolfPoseClips.py', 'def Bite(', 'all hand-made clips are the wolf\'s acting. Write new ones'),
    ('PNWolfBlendCheckV001.py', "('Walk', 'Run', .12, 'loop')", 'pairs of clips to test'),
    ('PNWolfClipRenderV001.py', 'C = Vector((0, .53, .40))', 'middle of the body and width of each view'),
    ('PNWolfClipVideoV001.py', "SETS = {'first'", 'views, captions and frame counts'),
    ('PNWolfExportV001.py', 'HR = np.zeros((10, 38, 3, 3))', '38 = number of bones; the 0.15 s flinch HitGame is cut from HitFront and Bite'),
    ('PNWolfImportV001.py', 'abs(hi.z - 89.94) > .5', 'expected height in cm (set by --height), material slots, screen sizes of the levels'),
    ('PNWolfFurV001.py', 'strip = ss(nz, .35, .85)', 'length, density, flow and clumps for every part of the body, all in cm from the nose and the ground. This is the look the user has to accept'),
    ('PNWolfFurGameV001.py', 'np.median(Q[m, 0, 1]) < 62', 'which tufts move (the mane): not on rump and tail'),
    ('PNWolfFurGameImportV001.py', '(.5, 1., .65, 1.45)', 'levels by distance: share of strands, of points, screen size, width. Measure the frame time again'),
    ('PNWolfStageV001.py', OLD_MESH, 'today\'s model to compare with (--old-mesh, --old-anims) and its half height 45.'),
    ('PNWolfStageV001.py', "'monster_id', 'M_WOLF'", 'monster id and clip slots in MON; camera distances and clip names in SHOTS'),
    ('PNWolfStageV001.py', 'd = 470 + 70 * (i % 2)', 'distance from the player: inside the 600 cm at which a wolf notices. A monster whose detect distance is 0 (M_BOAR) never comes on its own: it has to be hit first, and this stage cannot hit'),
    ('PNWolfStageV001.py', 'min(380., ', 'running speed in the shot mane, here and in the shot run of SHOTS: the chase speed of your monster, or the feet slide'),
]
# places that count the letters of "Wolf": (tool, text, start of the slice)
SLICES = [('PNWolfExportV001.py', 'x.name[7:]', 7), ('PNWolfHockCheckV001.py', '(path)[12:-4]', 12), ('PNWolfTouchCheckV001.py', '.stem[12:]', 12), ('PNWolfImportV001.py', 'name[9:]', 9)]
# true for the wolf only
SAID = [('PNWolfClips.sh', '# chosen by the user on 12-28: do not change. The walk', '# numbers of the wolf, to be chosen again. The walk')]
files = sorted(p for p in SRC.iterdir() if p.suffix in ('.py', '.sh', '.ps1') and not p.name.startswith(SKIP)); assert files, SRC
text = {p.name: p.read_bytes().decode('utf-8') for p in files}
bad = [f'{f}: "{s}"' for f, s, *_ in TODO + SLICES + SAID if s not in text.get(f, '')] + [f'{f}: a size in a new place' for f, t in text.items() if re.search(r'113\.6|89\.94|\b1136\b', sized(t, CM0, H0, 1, 1))]
if bad: sys.exit('The wolf\'s tools changed; bring the lists in this script up to date:\n  ' + '\n  '.join(bad))
counted = {f for f, *_ in SLICES}; new = [f for f, t in text.items() if f not in counted and re.search(r'(?:name|stem|basename\(\w+\))\[(?:[7-9]|1\d):', t)]
if new: sys.exit('A new place counts the letters of a name, add it to SLICES: ' + ', '.join(new))
def rename(s):
    for x, y in ((OLD_MESH, '\1'), (OLD_ANIMS, '\2'), ('MON_002_FieldMonsters', '\3'), ('MON_002', '_'.join(a.folder.split('_')[:2])), ('PNFieldMonsters', 'PN' + NAME), ('Wolf', NAME), ('WOLF', NAME.upper()), ('wolf', NAME.lower())): s = s.replace(x, y)
    return s.replace('\1', a.old_mesh or OLD_MESH).replace('\2', a.old_anims or OLD_ANIMS).replace('\3', a.folder)
clash = [rename(f) for f in text if (OUT / rename(f)).exists()]
if clash and not a.force: sys.exit(f'{len(clash)} files are already in {OUT} (first: {clash[0]}). They may hold your measured numbers; --force writes over them. For the size alone use --resize.')
OUT.mkdir(parents=True, exist_ok=True); d = len(NAME) - 4; cm = float(f'{CM:.5g}') if CM else None; line = lambda f, s: text[f][:text[f].index(s)].count('\n') + 1; rows = [f'| `{rename(f)}:{line(f, s)}` | {w} |' for f, s, w in TODO]; sizes = [rename(f) for f, t in text.items() if f'{CM0:g}' in t or f'* {CM0 * 10:g}' in t]
for f, t in text.items():
    for g, s, n in SLICES:
        if g == f and d: t = t.replace(s, s.replace(f'[{n}:', f'[{n + d}:'))
    for g, x, y in SAID: t = t.replace(x, y) if g == f else t
    (OUT / rename(f)).write_bytes(rename(sized(t, CM0, H0, cm, H)).replace('\r\n', '\n').encode('utf-8'))      # bash needs plain line ends
(OUT / '.gitattributes').write_bytes((SRC / '.gitattributes').read_bytes().replace(b'\r\n', b'\n'))
(OUT / f'PN{NAME}ToolsTodo.md').write_text(f'''# {NAME}: numbers still taken from the wolf

<!-- size {cm or CM0:g} {H or H0:g} -->
Made by `SkillPackages/pn-quadruped-creature/scripts/PNQuadrupedToolsCopyV001.py`. The names and folders are already changed. The lines below still hold the wolf's numbers; a tool that runs with them gives a wrong result without an error. Tick off each line once it is measured on the new animal. The list holds the places we know; there may be more, so look at the picture after every step.

- Size: {f'set to {cm:g} cm per scan unit, {H:g} cm high.' if cm else f'cm per scan unit is still the wolf ({CM0:g}). After the step "assemble", take "height" from the check report and run the copy script with --resize.'} It is in {len(sizes)} files: {', '.join('`' + x + '`' for x in sizes)}.
- Model to compare with: {f'`{a.old_mesh}`, `{a.old_anims}`' if a.old_mesh and a.old_anims else "still today's wolf (--old-mesh, --old-anims)"}.

| Where | What to measure or decide |
|---|---|
''' + '\n'.join(rows) + '\n', encoding='utf-8', newline='\n')
print(f'{len(text)} tools -> {OUT}\n{len(rows)} places to measure again -> PN{NAME}ToolsTodo.md'); left = [rename(f) for f in text if re.search('wolf', (OUT / rename(f)).read_text(encoding='utf-8').replace(OLD_MESH, '').replace(OLD_ANIMS, ''), re.I)]
if left: sys.exit('still names the wolf: ' + ', '.join(left))
