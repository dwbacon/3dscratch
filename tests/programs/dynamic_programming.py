# DP tables in flat lists: LCS on strings, 0/1 knapsack, edit distance, memoized recursion.
def lcs(a, b):
    n = len(a)
    m = len(b)
    table = [0] * ((n + 1) * (m + 1))
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if a[i - 1] == b[j - 1]:
                table[i * (m + 1) + j] = table[(i - 1) * (m + 1) + (j - 1)] + 1
            else:
                table[i * (m + 1) + j] = max(table[(i - 1) * (m + 1) + j], table[i * (m + 1) + (j - 1)])
    return table[n * (m + 1) + m]

def edit_distance(a, b):
    n = len(a)
    m = len(b)
    d = [0] * ((n + 1) * (m + 1))
    for i in range(n + 1):
        d[i * (m + 1)] = i
    for j in range(m + 1):
        d[j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            d[i * (m + 1) + j] = min(d[(i - 1) * (m + 1) + j] + 1, d[i * (m + 1) + j - 1] + 1, d[(i - 1) * (m + 1) + j - 1] + cost)
    return d[n * (m + 1) + m]

weights = [12, 2, 1, 1, 4]
vals = [4, 2, 1, 2, 10]

def knapsack(cap):
    best = [0] * (cap + 1)
    for k in range(len(weights)):
        w = weights[k]
        for c in range(cap, w - 1, -1):
            cand = best[c - w] + vals[k]
            if cand > best[c]:
                best[c] = cand
    return best[cap]

memo = [-1] * 60

def ways(n):
    # number of ways to climb n stairs with steps of 1, 2 or 3
    if n < 0:
        return 0
    if n == 0:
        return 1
    if memo[n] != -1:
        return memo[n]
    r = ways(n - 1) + ways(n - 2) + ways(n - 3)
    memo[n] = r
    return r

print("lcs", lcs("ABCBDAB", "BDCABA"), lcs("scratch", "stretch"))
print("edit", edit_distance("kitten", "sitting"), edit_distance("flaw", "lawn"))
print("knapsack", knapsack(15), knapsack(5))
print("stairs", ways(10), ways(25))
