"""Exact 15-puzzle solver: A* over additive disjoint pattern databases.

The fifteen tiles are split into three disjoint groups of five.  For each
group, tables.txt holds a precomputed table giving, for every placement of
that group's tiles, the fewest slides of those tiles that bring them home
(the blank and the other tiles are ignored, so a group tile may slide into
any neighbouring cell that holds no tile of its own group).  Each real slide
moves a tile of exactly one group, so the three table values sum to a lower
bound on the remaining slides that never overshoots.

Transposing the board (and relabelling tiles by the transpose of their
homes, which fixes the blank's corner) turns the same three tables into a
second partition bound; the search uses the larger of the two sums.  The
bound is consistent -- one slide changes only one group value in each sum,
by at most one -- so A* proves optimality the moment it pops the solved
board.
"""

import base64
import os
import zlib

GROUPS = ((1, 2, 3, 5, 6), (4, 7, 8, 11, 12), (9, 10, 13, 14, 15))

# Neighbouring cells of each cell, and the bit shift of each cell in the
# packed board (one nibble per cell, cell 0 in the lowest nibble).
NB = []
for _c in range(16):
    _r, _col = divmod(_c, 4)
    _ns = []
    if _r > 0:
        _ns.append(_c - 4)
    if _r < 3:
        _ns.append(_c + 4)
    if _col > 0:
        _ns.append(_c - 1)
    if _col < 3:
        _ns.append(_c + 1)
    NB.append(tuple(_ns))
NB = tuple(NB)
SH = tuple(4 * c for c in range(16))
# Transpose of a cell: (row, col) -> (col, row).
TC = tuple((c % 4) * 4 + c // 4 for c in range(16))

# For each tile: (group, digit shift inside that group's table index) for
# the plain bound, and the same for the transposed bound.  In the
# transposed reading, tile x plays the role of tile r(x), where r relabels
# a tile by the transpose of its home cell; r is its own inverse.
def _relabel(t):
    home = t - 1
    return TC[home] + 1


PLAIN = [None] * 16
TRANS = [None] * 16
for _g, _group in enumerate(GROUPS):
    for _i, _t in enumerate(_group):
        PLAIN[_t] = (_g, 16 - 4 * _i)
for _t in range(1, 16):
    TRANS[_t] = PLAIN[_relabel(_t)]
PLAIN = tuple(PLAIN)
TRANS = tuple(TRANS)

# Everything a slide changes in the two bounds, precomputed per
# (tile, blank cell, tile's cell): for each bound, the delta to the packed
# table indices, the delta to the moved tile's group index, that group,
# and the bit shifts of the group index and group value inside the packed
# integers.  Only the moved tile's group can change value, so a child
# needs just two table readings, one per bound.
MOVE = [None] * (16 * 256)
for _tile in range(1, 16):
    _g1, _s1 = PLAIN[_tile]
    _g2, _s2 = TRANS[_tile]
    for _blank in range(16):
        for _nb in NB[_blank]:
            _d1 = (_blank - _nb) << _s1
            _d2 = (TC[_blank] - TC[_nb]) << _s2
            MOVE[_tile * 256 + _blank * 16 + _nb] = (
                _d1 << (20 * _g1), _d1, _g1, 20 * _g1, 8 * _g1,
                _d2 << (20 * _g2), _d2, _g2, 20 * _g2, 8 * _g2,
            )
MOVE = tuple(MOVE)

GOAL = 0
for _c in range(15):
    GOAL |= (_c + 1) << SH[_c]


def load_tables():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tables.txt")
    with open(path, "rb") as fh:
        raw = zlib.decompress(base64.b64decode(fh.read()))
    size = 1 << 20
    return (raw[:size], raw[size:2 * size], raw[2 * size:3 * size])


def initial_state(board_cells):
    """Packed table indices, packed group values and both bounds."""
    pos = [0] * 16
    for cell, tile in enumerate(board_cells):
        pos[tile] = cell
    packed = [0, 0]
    comp = [0, 0]
    bound = [0, 0]
    for which, info in enumerate((PLAIN, TRANS)):
        idx = [0, 0, 0]
        for tile in range(1, 16):
            g, shift = info[tile]
            cell = pos[tile]
            if which:
                cell = TC[cell]
            idx[g] |= cell << shift
        for g in range(3):
            packed[which] |= idx[g] << (20 * g)
            value = TABLES[g][idx[g]]
            comp[which] |= value << (8 * g)
            bound[which] += value
    return packed[0], packed[1], comp[0], comp[1], bound[0], bound[1]


def solve(board_cells):
    board = 0
    blank = 15
    for cell, tile in enumerate(board_cells):
        board |= tile << SH[cell]
        if tile == 0:
            blank = cell
    if board == GOAL:
        return 0
    p1, p2, c1, c2, h1, h2 = initial_state(board_cells)
    start_h = h1 if h1 >= h2 else h2
    # Buckets by f = g + h; a node is
    # (board, blank, prev_blank, packed1, packed2, comp1, comp2, h1, h2)
    buckets = [[] for _ in range(160)]
    buckets[start_h].append((board, blank, -1, p1, p2, c1, c2, h1, h2))
    # With a consistent bound the first pop of a board is at its optimal
    # g, so a closed set alone suffices; duplicate pushes are skipped
    # when popped.  (The one forbidden slide, straight back, only leads
    # to the parent board, already reached with a smaller g.)
    closed = set()
    tables = TABLES
    neighbours = NB
    shifts = SH
    moves = MOVE
    f = start_h
    while True:
        while not buckets[f]:
            f += 1
        node = buckets[f].pop()
        board, blank, prev, p1, p2, c1, c2, h1, h2 = node
        if board in closed:
            continue
        closed.add(board)
        h = h1 if h1 >= h2 else h2
        g = f - h
        if board == GOAL:
            return g
        g_child = g + 1
        blank_shift = shifts[blank]
        for nb in neighbours[blank]:
            if nb == prev:
                continue
            tile = (board >> shifts[nb]) & 15
            child = board + (tile << blank_shift) - (tile << shifts[nb])
            if child in closed:
                continue
            (pd1, gd1, grp1, gs1, cs1,
             pd2, gd2, grp2, gs2, cs2) = moves[tile * 256 + blank * 16 + nb]
            new_value = tables[grp1][((p1 >> gs1) & 0xFFFFF) + gd1]
            old_value = (c1 >> cs1) & 255
            np1 = p1 + pd1
            nc1 = c1 + ((new_value - old_value) << cs1)
            nh1 = h1 + new_value - old_value
            new_value = tables[grp2][((p2 >> gs2) & 0xFFFFF) + gd2]
            old_value = (c2 >> cs2) & 255
            np2 = p2 + pd2
            nc2 = c2 + ((new_value - old_value) << cs2)
            nh2 = h2 + new_value - old_value
            nh = nh1 if nh1 >= nh2 else nh2
            buckets[g_child + nh].append(
                (child, nb, blank, np1, np2, nc1, nc2, nh1, nh2)
            )


def main():
    names = [n for n in os.listdir("/input") if n.endswith(".in")]
    name = names[0]
    with open(os.path.join("/input", name), "rb") as fh:
        numbers = list(map(int, fh.read().split()))
    answers = []
    for start in range(0, len(numbers), 16):
        answers.append(str(solve(numbers[start:start + 16])))
    out_name = name[:-3] + ".out"
    with open(os.path.join("/output", out_name), "w") as fh:
        fh.write("\n".join(answers) + "\n")


TABLES = load_tables()

if __name__ == "__main__":
    main()
