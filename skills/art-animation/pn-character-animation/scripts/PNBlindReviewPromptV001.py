"""Prompt for a reviewer who knows nothing about the work: the only scores that count (own scores were 1-3 points too kind, 2026-12-28).

    python PNBlindReviewPromptV001.py character <run folder> <sheet folder> "<who he is>" [--second <run with the game's camera>] [--segments walk_front=...]
    python PNBlindReviewPromptV001.py effects   <run folder> <sheet folder> "<who he is>" --segments "combo=basic attack chain" "skill_One=skill One (a wave of fire)"
      run folder    a capture with capture.json and its pictures (PNBerserkerMapPicturesV001.ps1); frame ranges are read from it
      --segments    name=description; effects: exactly these are scored; character: all segments are listed, a description is added where given
Prints the prompt (or -o file). Give it to a NEW agent without conversation context, one for the character and one for the effects.
Never tell the reviewer what was changed, the last score or the goal. Keep the wording (assets/review/*.txt) so that scores of two rounds compare.
"""
import argparse
import json
from pathlib import Path


def ranges(run):
    found = {}
    for row in json.loads((run / 'capture.json').read_text(encoding='utf-8'))['frames']:
        name = Path(row['file']).stem
        found.setdefault(row['segment'], [name, name])[1] = name
    return found


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('kind', choices=['character', 'effects']); a.add_argument('run', type=Path); a.add_argument('sheets', type=Path); a.add_argument('subject')
    a.add_argument('--second', type=Path); a.add_argument('--segments', nargs='*', default=[]); a.add_argument('-o', '--out', type=Path)
    a = a.parse_args()
    text = (Path(__file__).parent.parent / 'assets' / 'review' / f'{a.kind}_review.txt').read_text(encoding='utf-8')
    known, told = ranges(a.run), dict(s.split('=', 1) for s in a.segments)
    second = ranges(a.second) if a.second else {}
    lost = [s for s in told if s not in known and s not in second]
    if lost or (a.kind == 'effects' and not told):
        raise SystemExit(f'not in the capture: {lost}' if lost else 'effects need --segments; the capture has: ' + ', '.join(known))
    line = lambda s, r: f'{s} {r[0]}-{r[1]}' + (f' ({told[s]})' if s in told else '')
    where = lambda p: p.resolve().as_posix()
    more = (f' A second folder of the same form, {where(a.second)}/, holds the attacks seen by the game\'s own follow camera: ' + ', '.join(line(s, r) for s, r in second.items()) + '.') if second else ''
    for key, value in {'subject': a.subject, 'run': where(a.run), 'sheets': where(a.sheets), 'segments': ', '.join(line(s, r) for s, r in known.items()), 'second': more,
                       'ranges': '\n'.join(f'- {d}: {known[s][0]} to {known[s][1]}' for s, d in told.items() if s in known), 'names': ', '.join(d.split(' (')[0] for d in told.values())}.items():
        text = text.replace('{' + key + '}', value)
    if a.out: a.out.write_text(text, encoding='utf-8')
    else: print(text)


if __name__ == '__main__':
    main()
