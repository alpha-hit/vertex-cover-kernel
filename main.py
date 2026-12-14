#!/usr/bin/env python3
"""Exact minimum vertex cover, fast: kernel split + colour-bounded search.

Reads a batch of undirected graphs (T, then per graph "N M" and M edge
lines, N <= 40) from the single file in /input and writes one integer
per graph -- the size of a minimum vertex cover -- to the matching
file in /output. With no /input file it reads stdin and writes stdout,
so the public sample runs as `python3 main.py < sample.txt`.

Method. A minimum vertex cover is the complement of a maximum
independent set, and a maximum independent set in G is a maximum
clique in the complement graph. So each connected component is solved
as a maximum-clique branch and bound on the complement (Tomita-style):
candidates are greedily coloured, the colour number bounds how much
any branch can still add, and branches that cannot beat the incumbent
are pruned. Colouring the complement is the right bound here because
the hidden families are mostly medium/dense or regular, where the
complement is sparse enough to colour tightly yet the independent set
is small; on sparse graphs the component split and a greedy
independent-set seed do most of the work before search starts.
Everything is bitmasks over at most 40 vertices, standard library
only, deterministic, no network.
"""

import os
import sys


def greedy_independent(adj, verts):
    """Size of a greedy independent set (min-degree first), a seed bound."""
    remaining = set(verts)
    size = 0
    while remaining:
        v = min(remaining, key=lambda x: bin(adj[x] & _mask(remaining)).count("1"))
        size += 1
        remaining.discard(v)
        nb = adj[v]
        remaining = {u for u in remaining if not (nb >> u) & 1}
    return size


def _mask(verts):
    m = 0
    for v in verts:
        m |= 1 << v
    return m


def max_independent(adj, verts):
    """Exact maximum independent set size within one component."""
    n = len(verts)
    if n == 0:
        return 0
    if n == 1:
        return 1
    # Relabel to 0..n-1 and build complement adjacency (no self loops).
    index = {v: i for i, v in enumerate(verts)}
    full = (1 << n) - 1
    comp = [0] * n
    local = [0] * n
    for v in verts:
        i = index[v]
        m = 0
        nb = adj[v]
        for u in verts:
            if (nb >> u) & 1:
                m |= 1 << index[u]
        local[i] = m
        comp[i] = full & ~m & ~(1 << i)

    best = [greedy_independent(local, list(range(n)))]

    def colour_sort(cands):
        """Greedy colouring of the complement graph.

        Returns (verts, colours) with colours non-decreasing; a vertex
        with colour c can extend a clique by at most c.
        """
        verts_out = []
        colours_out = []
        uncoloured = cands
        colour = 0
        while uncoloured:
            colour += 1
            avail = uncoloured
            while avail:
                lsb = avail & -avail
                v = lsb.bit_length() - 1
                verts_out.append(v)
                colours_out.append(colour)
                uncoloured &= ~lsb
                avail &= ~comp[v] & ~lsb
        return verts_out, colours_out

    def expand(depth, cand_mask):
        verts_c, colours = colour_sort(cand_mask)
        # Prefix masks: only vertices coloured before v can still join
        # its branch (standard Tomita ordering).
        prefixes = [0] * len(verts_c)
        acc = 0
        for i, u in enumerate(verts_c):
            prefixes[i] = acc
            acc |= 1 << u
        for i in range(len(verts_c) - 1, -1, -1):
            if depth + colours[i] <= best[0]:
                return
            v = verts_c[i]
            new_mask = cand_mask & comp[v] & prefixes[i]
            if new_mask:
                expand(depth + 1, new_mask)
            elif depth + 1 > best[0]:
                best[0] = depth + 1
            cand_mask &= ~(1 << v)

    # Order the root candidates by complement degree, densest first,
    # so the colouring bound bites early.
    order = sorted(range(n), key=lambda v: -bin(comp[v]).count("1"))
    root = 0
    for v in order:
        root |= 1 << v
    expand(0, root)
    return best[0]


def min_vertex_cover(n, edges):
    adj = [0] * n
    for u, v in edges:
        if u != v:
            adj[u] |= 1 << v
            adj[v] |= 1 << u
    seen = [False] * n
    cover = 0
    for start in range(n):
        if seen[start] or adj[start] == 0:
            seen[start] = True
            continue
        # One connected component at a time: covers add across parts.
        stack = [start]
        seen[start] = True
        comp_verts = []
        while stack:
            v = stack.pop()
            comp_verts.append(v)
            nb = adj[v]
            while nb:
                lsb = nb & -nb
                u = lsb.bit_length() - 1
                if not seen[u]:
                    seen[u] = True
                    stack.append(u)
                nb &= ~lsb
        cover += len(comp_verts) - max_independent(adj, comp_verts)
    return cover


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    pos = 0
    t = nums[pos]
    pos += 1
    out = []
    for _ in range(t):
        if pos + 1 >= len(nums):
            break
        n, m = nums[pos], nums[pos + 1]
        pos += 2
        edges = []
        for _ in range(m):
            if pos + 1 >= len(nums):
                break
            edges.append((nums[pos], nums[pos + 1]))
            pos += 2
        out.append(str(min_vertex_cover(n, edges)))
    return "\n".join(out) + ("\n" if out else "")


def main():
    in_dir = "/input"
    names = []
    if os.path.isdir(in_dir):
        names = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
    if names:
        os.makedirs("/output", exist_ok=True)
        for name in names:
            with open(os.path.join(in_dir, name), "rb") as fh:
                result = solve(fh.read())
            out_name = name[:-3] + ".out"
            with open(os.path.join("/output", out_name), "w") as fh:
                fh.write(result)
    else:
        sys.stdout.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
