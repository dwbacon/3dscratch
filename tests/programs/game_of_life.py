# Conway's life on a 12x12 torus, flat lists, nested loops, helper with return.
S = 12
cells = [0] * 144
nxt = [0] * 144

def at(x, y):
    return cells[((y + S) % S) * S + ((x + S) % S)]

def neighbours(x, y):
    n = 0
    for dy in range(-1, 2):
        for dx in range(-1, 2):
            if dx == 0 and dy == 0:
                continue
            n += at(x + dx, y + dy)
    return n

# glider + blinker
cells[0 * S + 1] = 1
cells[1 * S + 2] = 1
cells[2 * S + 0] = 1
cells[2 * S + 1] = 1
cells[2 * S + 2] = 1
cells[8 * S + 7] = 1
cells[8 * S + 8] = 1
cells[8 * S + 9] = 1

for gen in range(8):
    for y in range(S):
        for x in range(S):
            n = neighbours(x, y)
            alive = cells[y * S + x]
            if alive == 1 and (n == 2 or n == 3):
                nxt[y * S + x] = 1
            elif alive == 0 and n == 3:
                nxt[y * S + x] = 1
            else:
                nxt[y * S + x] = 0
    pop = 0
    for i in range(S * S):
        cells[i] = nxt[i]
        pop += cells[i]
    print("gen", gen + 1, "population", pop)
row = ""
for x in range(S):
    row = row + str(cells[3 * S + x])
print("row 3:", row)
