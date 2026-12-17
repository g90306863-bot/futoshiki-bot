import os
import sys


_peer_cache = {}
_arc_cache = {}


def peers_for(n):
    result = _peer_cache.get(n)
    if result is None:
        result = []
        for r in range(n):
            for c in range(n):
                cell = r * n + c
                result.append(tuple(
                    [r * n + x for x in range(n) if x != c]
                    + [x * n + c for x in range(n) if x != r]
                ))
        _peer_cache[n] = result
    return result


def arcs_for(n, edges):
    key = (n, tuple(edges))
    result = _arc_cache.get(key)
    if result is not None:
        return result
    arcs = [[] for _ in range(n * n)]
    for a, b in edges:
        # kind 1: this cell is smaller than its neighbor; -1: larger.
        arcs[a].append((b, 1))
        arcs[b].append((a, -1))
    result = tuple(tuple(row) for row in arcs)
    _arc_cache[key] = result
    return result


def solve(n, givens, edges):
    full = (1 << n) - 1
    peers = peers_for(n)
    arcs = arcs_for(n, edges)
    rows = tuple(tuple(r * n + c for c in range(n)) for r in range(n))
    cols = tuple(tuple(r * n + c for r in range(n)) for c in range(n))

    def propagate(dom):
        # Cell and unit queues coalesce repeated updates until each is processed.
        q = list(range(n * n))
        qhead = 0
        inq = bytearray([1]) * (n * n)
        uq = list(range(2 * n))
        uhead = 0
        inu = bytearray([1]) * (2 * n)

        def change(cell, mask):
            old = dom[cell]
            mask &= old
            if not mask:
                return False
            if mask != old:
                dom[cell] = mask
                if not inq[cell]:
                    inq[cell] = 1
                    q.append(cell)
                r, c = divmod(cell, n)
                if not inu[r]:
                    inu[r] = 1
                    uq.append(r)
                u = n + c
                if not inu[u]:
                    inu[u] = 1
                    uq.append(u)
            return True

        while qhead < len(q) or uhead < len(uq):
            if qhead < len(q):
                cell = q[qhead]
                qhead += 1
                inq[cell] = 0
                mask = dom[cell]
                if mask & (mask - 1) == 0:
                    for other in peers[cell]:
                        if dom[other] & mask and not change(other, dom[other] & ~mask):
                            return False
                for other, kind in arcs[cell]:
                    other_mask = dom[other]
                    if kind == 1:
                        limit = other_mask.bit_length()
                        allowed = (1 << (limit - 1)) - 1
                    else:
                        least = (other_mask & -other_mask).bit_length()
                        allowed = full ^ ((1 << least) - 1)
                    if not change(cell, allowed):
                        return False
            else:
                unit = uq[uhead]
                uhead += 1
                inu[unit] = 0
                cells = rows[unit] if unit < n else cols[unit - n]
                counts = [0] * n
                last = [-1] * n
                for cell in cells:
                    m = dom[cell]
                    while m:
                        bit = m & -m
                        v = bit.bit_length() - 1
                        counts[v] += 1
                        last[v] = cell
                        m ^= bit
                for v, count in enumerate(counts):
                    if count == 0:
                        return False
                    if count == 1:
                        cell = last[v]
                        bit = 1 << v
                        if not change(cell, bit):
                            return False
        return True

    initial = [full] * (n * n)
    for cell, value in enumerate(givens):
        if value:
            initial[cell] = 1 << (value - 1)

    def search(dom):
        if not propagate(dom):
            return None
        best = -1
        best_count = n + 1
        for cell, mask in enumerate(dom):
            count = mask.bit_count()
            if 1 < count < best_count:
                best, best_count = cell, count
        if best < 0:
            return dom
        choices = dom[best]
        while choices:
            bit = choices & -choices
            choices ^= bit
            child = dom.copy()
            child[best] = bit
            answer = search(child)
            if answer is not None:
                return answer
        return None

    return search(initial)


def run(data):
    values = iter(map(int, data.split()))
    try:
        puzzles = next(values)
    except StopIteration:
        return b""
    output = []
    for _ in range(puzzles):
        n = next(values)
        k = next(values)
        givens = [next(values) for _ in range(n * n)]
        edges = []
        for _ in range(k):
            r1, c1, r2, c2 = next(values), next(values), next(values), next(values)
            edges.append((r1 * n + c1, r2 * n + c2))
        solution = solve(n, givens, edges)
        output.extend(" ".join(str(mask.bit_length()) for mask in solution[r * n:(r + 1) * n])
                      for r in range(n))
    return ("\n".join(output) + ("\n" if output else "")).encode()


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        files = [name for name in os.listdir(input_dir)
                 if os.path.isfile(os.path.join(input_dir, name))]
    except OSError:
        files = []
    if files:
        name = files[0]
        with open(os.path.join(input_dir, name), "rb") as source:
            result = run(source.read())
        os.makedirs(output_dir, exist_ok=True)
        out_name = os.path.splitext(name)[0] + ".out"
        with open(os.path.join(output_dir, out_name), "wb") as target:
            target.write(result)
    else:
        sys.stdout.buffer.write(run(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
