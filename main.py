#!/usr/bin/env python3
"""Sliding 15-puzzle: fewest moves per board, exact A* search.

Heuristic: max over four disjoint additive pattern-database partitions
(5-5-5 tiles each, blank-min). Each group table stores, per placement of
its five tiles, delta = (abstract distance - group Manhattan) // 2, so a
partition bound is Manhattan_total + 2 * sum of its three group deltas.
Tables ship as zlib+base64 text in tables.txt and unpack once per run.
The search is exact: admissible bound, goal accepted only when popped
from the bucket queue in (f, -g) order, duplicates kept at best g.
"""
import os
import zlib
from base64 import b64decode

_HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_HERE, "tables.txt"), "rb") as _f:
    TABLES = zlib.decompress(b64decode(_f.read()))

PARTS = (
    ((2, 1, 3, 4, 6), (10, 9, 5, 13, 14), (11, 8, 7, 12, 15)),
    ((2, 1, 5, 6, 10), (4, 3, 7, 8, 12), (9, 11, 13, 14, 15)),
    ((6, 5, 1, 9, 13), (3, 2, 4, 7, 8), (11, 10, 12, 14, 15)),
    ((2, 1, 5, 6, 7), (9, 10, 13, 14, 15), (8, 4, 3, 11, 12)),
)

GOAL = 0
for _t in range(1, 16):
    GOAL |= _t << (4 * (_t - 1))

# MANH[t][c]: Manhattan distance of tile t sitting on cell c.
MANH = [[0] * 16 for _ in range(16)]
for _t in range(1, 16):
    _hr, _hc = divmod(_t - 1, 4)
    for _c in range(16):
        _r, _col = divmod(_c, 4)
        MANH[_t][_c] = abs(_r - _hr) + abs(_col - _hc)

# NEIGH[blank]: tuples (nb, board_coef, dms) per neighbour cell nb, where
# board_coef multiplies the moving tile to update the packed board and
# dms[t] is the Manhattan change when tile t moves nb -> blank.
NEIGH = []
for _b in range(16):
    _r, _col = divmod(_b, 4)
    _ns = []
    for _nb in (_b - 4 if _r > 0 else -1, _b + 4 if _r < 3 else -1,
                _b - 1 if _col > 0 else -1, _b + 1 if _col < 3 else -1):
        if _nb < 0:
            continue
        _dms = tuple(MANH[_t][_b] - MANH[_t][_nb] for _t in range(16))
        _ns.append((_nb, (1 << (4 * _b)) - (1 << (4 * _nb)), _dms))
    NEIGH.append(tuple(_ns))
NEIGH = tuple(NEIGH)

# Per tile: TG[t] flat 12-tuple, per partition (table offset, key shift
# inside its group key, kpack shift of that group). KCOEF[t] packs the
# four group-key increments for a move of tile t into one multiplier:
# kpack_new = kpack + (blank - nb) * KCOEF[t].
TG = [None] * 16
KCOEF = [0] * 16
for _t in range(1, 16):
    _flat = []
    _coef = 0
    for _p in range(4):
        for _gi in range(3):
            _group = PARTS[_p][_gi]
            if _t in _group:
                _slot = _group.index(_t)
                _ks = 4 * (4 - _slot)
                _g = _p * 3 + _gi
                _flat += [(_g << 20), _ks, 20 * _g]
                _coef += 1 << (20 * _g + _ks)
    TG[_t] = tuple(_flat)
    KCOEF[_t] = _coef
TG = tuple(TG)
KCOEF = tuple(KCOEF)


def solve(tiles):
    """Fewest moves for one board given as 16 ints, 0 = blank."""
    board = 0
    pos = [0] * 16
    manh = 0
    for c, t in enumerate(tiles):
        board |= t << (4 * c)
        pos[t] = c
        manh += MANH[t][c]
    if board == GOAL:
        return 0
    blank = pos[0]
    # Initial kpack and per-partition bounds.
    kpack = 0
    hs = [0, 0, 0, 0]
    for p in range(4):
        total = manh
        for gi in range(3):
            g = p * 3 + gi
            key = 0
            for slot, t in enumerate(PARTS[p][gi]):
                key |= pos[t] << (4 * (4 - slot))
            kpack |= key << (20 * g)
            total += 2 * TABLES[(g << 20) + key]
        hs[p] = total
    h0, h1, h2, h3 = hs
    h = h0
    if h1 > h:
        h = h1
    if h2 > h:
        h = h2
    if h3 > h:
        h = h3

    # Bucket A*: buckets[f] = [stacks by g, max g present]. Pop order is
    # f ascending, then g descending. Node tuple carries no g; g comes
    # from the stack index it was popped from.
    buckets = [None] * 256
    stacks = [None] * 65
    stacks[0] = [(board, blank, -1, h0, h1, h2, h3, kpack)]
    buckets[h] = [stacks, 0]
    cur_f = h
    best = {board: 0}
    best_get = best.get
    tab = TABLES
    neigh = NEIGH
    tg = TG
    kcoef = KCOEF
    goal = GOAL

    while True:
        bucket = buckets[cur_f]
        while bucket is None or bucket[1] < 0:
            cur_f += 1
            if cur_f >= len(buckets):
                buckets.extend([None] * 256)
            bucket = buckets[cur_f]
        stacks, g = bucket
        stack = stacks[g]
        while not stack:
            g -= 1
            if g < 0:
                break
            stack = stacks[g]
        bucket[1] = g
        if g < 0:
            continue
        node = stack.pop()
        board, blank, prev, h0, h1, h2, h3, kpack = node
        if best_get(board) != g:
            continue
        if board == goal:
            return g
        ng = g + 1
        for nb, coef, dms in neigh[blank]:
            if nb == prev:
                continue
            t = (board >> (4 * nb)) & 15
            child = board + t * coef
            seen = best_get(child)
            if seen is not None and seen <= ng:
                continue
            dm = dms[t]
            dpos = blank - nb
            (off0, ks0, ksh0, off1, ks1, ksh1,
             off2, ks2, ksh2, off3, ks3, ksh3) = tg[t]
            ok = (kpack >> ksh0) & 0xFFFFF
            ch0 = h0 + dm + 2 * (tab[off0 + ok + (dpos << ks0)]
                                 - tab[off0 + ok])
            ok = (kpack >> ksh1) & 0xFFFFF
            ch1 = h1 + dm + 2 * (tab[off1 + ok + (dpos << ks1)]
                                 - tab[off1 + ok])
            ok = (kpack >> ksh2) & 0xFFFFF
            ch2 = h2 + dm + 2 * (tab[off2 + ok + (dpos << ks2)]
                                 - tab[off2 + ok])
            ok = (kpack >> ksh3) & 0xFFFFF
            ch3 = h3 + dm + 2 * (tab[off3 + ok + (dpos << ks3)]
                                 - tab[off3 + ok])
            ch = ch0
            if ch1 > ch:
                ch = ch1
            if ch2 > ch:
                ch = ch2
            if ch3 > ch:
                ch = ch3
            f = ng + ch
            if f >= len(buckets):
                buckets.extend([None] * (f - len(buckets) + 256))
            bucket_f = buckets[f]
            if bucket_f is None:
                bucket_f = [[None] * 65, -1]
                buckets[f] = bucket_f
            stacks_f = bucket_f[0]
            if ng >= len(stacks_f):
                stacks_f.extend([None] * (ng - len(stacks_f) + 65))
            stack_f = stacks_f[ng]
            if stack_f is None:
                stack_f = []
                stacks_f[ng] = stack_f
            stack_f.append((child, nb, blank, ch0, ch1, ch2, ch3,
                            kpack + dpos * kcoef[t]))
            if ng > bucket_f[1]:
                bucket_f[1] = ng
            if f < cur_f:
                cur_f = f
            best[child] = ng


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
    for name in names:
        with open(os.path.join(in_dir, name), "rb") as f:
            numbers = [int(x) for x in f.read().split()]
        answers = []
        for i in range(0, len(numbers), 16):
            answers.append(str(solve(numbers[i:i + 16])))
        os.makedirs(out_dir, exist_ok=True)
        out_name = name[:-3] + ".out"
        with open(os.path.join(out_dir, out_name), "w") as f:
            f.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
