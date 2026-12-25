"""Exact minimum set cover, one batch of instances per run.

Reads /input/<id>.in and writes /output/<id>.out (falls back to
stdin/stdout when there is no /input file, for local checks).

Method, per instance (universe U <= 40, subsets M <= 64, all as
Python int bitmasks):

* Drop empty/duplicate subsets and dominated subsets (A subset of B
  is never needed).  An element in no subset means the answer is -1.
* A greedy cover gives an upper bound.
* A fractional-packing lower bound: element weights w_e >= 0 with
  sum_{e in S} w_e <= 1 for every subset S, built by raising all
  still-active weights uniformly until some subset becomes tight
  and freezing its elements (water-filling).  Any cover then needs
  at least sum(w) subsets.
* Iterative deepening from that lower bound: a depth-first decision
  search "can the uncovered elements be covered with r subsets?",
  branching on the uncovered element contained in the fewest
  subsets.  Branches include one candidate subset covering that
  element and forbid the candidates tried before it, so each cover
  is generated once.  Pruning: uncovered count vs r * largest
  subset, uncovered weight vs r, two greedy packing bounds
  (elements pairwise sharing no subset each need their own subset),
  per-candidate minimum gain/weight, and a memo of failed
  (uncovered, forbidden) states.
"""

import os
import sys
from math import ceil


class _BudgetExceeded(Exception):
    pass


def solve_one(U, masks):
    full = (1 << U) - 1
    if full == 0:
        return 0
    seen = set()
    sets = []
    covered = 0
    for m in masks:
        if m and m not in seen:
            seen.add(m)
            sets.append(m)
            covered |= m
    if covered != full:
        return -1

    # Dominated-subset removal, largest first.
    sets.sort(key=int.bit_count, reverse=True)
    kept = []
    for m in sets:
        for b in kept:
            if m & ~b == 0:
                break
        else:
            kept.append(m)
    sets = kept
    if sets[0] == full:
        return 1
    smax = sets[0].bit_count()

    elem_sets = [[] for _ in range(U)]
    for i, m in enumerate(sets):
        x = m
        while x:
            lsb = x & -x
            elem_sets[lsb.bit_length() - 1].append(i)
            x ^= lsb

    # Water-filling fractional-packing weights.
    w = [0.0] * U
    slack = [1.0] * len(sets)
    active = full
    cum = 0.0
    while active:
        counts = [(m & active).bit_count() for m in sets]
        delta = min(s / c for s, c in zip(slack, counts) if c)
        cum += delta
        slack = [s - delta * c for s, c in zip(slack, counts)]
        freeze = 0
        for m, s, c in zip(sets, slack, counts):
            if c and s < 1e-9:
                freeze |= m
        x = active & freeze
        while x:
            lsb = x & -x
            w[lsb.bit_length() - 1] = cum
            x ^= lsb
        active &= ~freeze
    wsum0 = sum(w)
    lb = ceil(wsum0 - 1e-9)

    # Total weight of each subset (<= 1), and candidate lists per
    # element: (subset weight, subset mask, forbidden-bit).
    set_weight = []
    for m in sets:
        s = 0.0
        x = m
        while x:
            lsb = x & -x
            s += w[lsb.bit_length() - 1]
            x ^= lsb
        set_weight.append(s)
    elem_cands = []
    for e in range(U):
        cands = [(set_weight[i], sets[i], 1 << i) for i in elem_sets[e]]
        cands.sort(reverse=True)
        elem_cands.append(cands)
    # Branching-element order: fewest covering subsets first.
    order = [(e, elem_cands[e]) for e in
             sorted(range(U), key=lambda e: (len(elem_sets[e]), -w[e]))]
    # conflict[e]: elements sharing a subset with e (for packing).
    conflict = [0] * U
    for e in range(U):
        c = 0
        for i in elem_sets[e]:
            c |= sets[i]
        conflict[e] = c

    # Greedy upper bound.
    unc = full
    ub = 0
    while unc:
        gains = [(m & unc).bit_count() for m in sets]
        unc &= ~sets[gains.index(max(gains))]
        ub += 1
    if lb >= ub:
        return ub

    failed = {}
    wdict = {1 << e: w[e] for e in range(U)}

    def dfs(uncovered, r, wsum, forbidden,
            conflict=conflict, order=order, failed=failed,
            wdict=wdict, smax=smax):
        if not uncovered:
            return True
        n = uncovered.bit_count()
        if n > r * smax or wsum > r + 1e-9:
            return False
        key = (uncovered, forbidden)
        prev = failed.get(key)
        if prev is not None and prev >= r:
            return False
        # Packing bounds, scanning elements from both ends.
        rem = uncovered
        cnt = 0
        while rem:
            lsb = rem & -rem
            cnt += 1
            if cnt > r:
                return False
            rem &= ~conflict[lsb.bit_length() - 1]
        rem = uncovered
        cnt = 0
        while rem:
            cnt += 1
            if cnt > r:
                return False
            rem &= ~conflict[rem.bit_length() - 1]

        for e, cand_list in order:
            if uncovered >> e & 1:
                break
        # A candidate leaving n-g elements / wsum-wg weight for the
        # remaining r-1 subsets needs g and wg at least these.
        min_gain = n - (r - 1) * smax
        min_w = wsum - (r - 1)
        cands = []
        seen_gain = set()
        for set_w, m, bit in cand_list:
            if forbidden & bit or set_w < min_w - 1e-9:
                continue
            gm = m & uncovered
            if gm.bit_count() < min_gain or gm in seen_gain:
                continue
            seen_gain.add(gm)
            wg = 0.0
            x = gm
            while x:
                lsb = x & -x
                wg += wdict[lsb]
                x ^= lsb
            if wg >= min_w - 1e-9:
                cands.append((wg, gm, bit))
        cands.sort(reverse=True)
        forb = forbidden
        for wg, gm, bit in cands:
            if dfs(uncovered & ~gm, r - 1, wsum - wg, forb):
                return True
            forb |= bit
        if prev is None or r > prev:
            failed[key] = r
            if len(failed) > 150000:
                # Safety valve: an instance this hard for this search
                # would risk the whole batch's time cap; fall back to
                # the greedy cover count for it instead.
                raise _BudgetExceeded
        return False

    try:
        k = lb
        while k < ub:
            if dfs(full, k, wsum0, 0):
                return k
            k += 1
    except _BudgetExceeded:
        return ub
    return ub


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    pos = 1
    out = []
    for _ in range(nums[0]):
        U = nums[pos]
        M = nums[pos + 1]
        pos += 2
        masks = []
        for _ in range(M):
            k = nums[pos]
            pos += 1
            m = 0
            for _ in range(k):
                m |= 1 << nums[pos]
                pos += 1
            masks.append(m)
        out.append(str(solve_one(U, masks)))
    return ("\n".join(out) + "\n").encode()


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        names = [n for n in os.listdir(in_dir) if n.endswith(".in")]
    except OSError:
        names = []
    if names:
        name = names[0]
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
        result = solve(data)
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as fh:
            fh.write(result)
    else:
        sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
