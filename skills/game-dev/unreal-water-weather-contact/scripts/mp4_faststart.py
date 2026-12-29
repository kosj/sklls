#!/usr/bin/env python3
"""Puts the index of an mp4 (moov) before its pictures, so that a chat or a browser can show the film before all of it is there. No new encoding.

    python mp4_faststart.py in.mp4 out.mp4 [max_MB]

Exit code 1 when the file is no mp4 or larger than max_MB (some chats show nothing at all then)."""
import os, struct, sys

INSIDE = {b'moov', b'trak', b'mdia', b'minf', b'stbl'}


def boxes(data, at, end):
    while at + 8 <= end:
        size, kind = struct.unpack('>I4s', data[at:at + 8]); head = 8
        if size == 1:
            size, head = struct.unpack('>Q', data[at + 8:at + 16])[0], 16
        elif size == 0:
            size = end - at
        if size < head or at + size > end:
            sys.exit(f'broken box {kind!r} at {at}')
        yield kind, at, head, size
        at += size


def shift(moov, by):
    def walk(at, end):
        for kind, start, head, size in boxes(moov, at, end):
            if kind in INSIDE:
                walk(start + head, start + size)
            elif kind in (b'stco', b'co64'):
                wide, count = ('>Q', 8) if kind == b'co64' else ('>I', 4), struct.unpack('>I', moov[start + head + 4:start + head + 8])[0]
                for k in range(count):
                    p = start + head + 8 + k * wide[1]
                    moov[p:p + wide[1]] = struct.pack(wide[0], struct.unpack(wide[0], moov[p:p + wide[1]])[0] + by)
    walk(0, len(moov))


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    data = open(sys.argv[1], 'rb').read(); top = list(boxes(data, 0, len(data))); kinds = [q[0] for q in top]
    if b'ftyp' not in kinds or b'moov' not in kinds or b'mdat' not in kinds:
        sys.exit('no mp4 with ftyp, moov and mdat')
    if kinds.index(b'moov') < kinds.index(b'mdat'):
        out = data; print('was in order already')
    else:
        part = {k: data[s:s + n] for k, s, _, n in top if k in (b'ftyp', b'moov')}; moov = bytearray(part[b'moov']); shift(moov, len(moov))
        out = part[b'ftyp'] + bytes(moov) + b''.join(data[s:s + n] for k, s, _, n in top if k not in (b'ftyp', b'moov'))
        if top[0][0] != b'ftyp':
            sys.exit('ftyp is not first: not handled')
    open(sys.argv[2], 'wb').write(out); size = os.path.getsize(sys.argv[2]) / 1e6; print(f'{size:.1f} MB')
    if len(sys.argv) > 3 and size > float(sys.argv[3]):
        sys.exit(f'larger than {sys.argv[3]} MB')


if __name__ == '__main__':
    main()
