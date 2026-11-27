# Backtracking with recursion: locals (loop counter) must survive recursive calls.
N = 6
cols = [0] * 6
solutions = 0
first = ""

def safe(row, col):
    for r in range(row):
        c = cols[r]
        if c == col or abs(c - col) == row - r:
            return 0
    return 1

def solve(row):
    global solutions, first
    if row == N:
        solutions += 1
        if solutions == 1:
            s = ""
            for r in range(N):
                s = s + str(cols[r])
            first = s
        return
    for col in range(N):
        if safe(row, col):
            cols[row] = col
            solve(row + 1)

solve(0)
print("6-queens solutions:", solutions, "first:", first)

# permutations of 4 items via recursion + swap
perm = [1, 2, 3, 4]
perms = []

def permute(k):
    if k == len(perm):
        v = 0
        for x in perm:
            v = v * 10 + x
        perms.append(v)
        return
    for i in range(k, len(perm)):
        perm[k], perm[i] = perm[i], perm[k]
        permute(k + 1)
        perm[k], perm[i] = perm[i], perm[k]

permute(0)
print("perms:", len(perms), perms[0], perms[5], perms[23])
