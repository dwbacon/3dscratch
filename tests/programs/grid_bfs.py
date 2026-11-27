# BFS shortest path on a grid stored as a flat list, queue as a list.
W = 10
H = 8
MAZE = "..........#.####.#.....#...#.#.#####.#.#.....#...#.###.#.#.#...#...#.#.#.#####...#........."
grid = []
for ch in MAZE:
    if ch == "#":
        grid.append(1)
    else:
        grid.append(0)

def bfs(sx, sy, tx, ty):
    dist = [-1] * 80
    queue = []
    dist[sy * W + sx] = 0
    queue.append(sy * W + sx)
    head = 0
    while head < len(queue):
        cur = queue[head]
        head += 1
        cx = cur % W
        cy = cur // W
        if cx == tx and cy == ty:
            return dist[cur]
        for d in range(4):
            nx = cx
            ny = cy
            if d == 0:
                nx += 1
            elif d == 1:
                nx -= 1
            elif d == 2:
                ny += 1
            else:
                ny -= 1
            if nx < 0 or ny < 0 or nx >= W or ny >= H:
                continue
            ni = ny * W + nx
            if grid[ni] == 1 or dist[ni] != -1:
                continue
            dist[ni] = dist[cur] + 1
            queue.append(ni)
    return -1

print("path 0,0 -> 9,7:", bfs(0, 0, 9, 7))
print("path 0,0 -> 5,3:", bfs(0, 0, 5, 3))
print("blocked:", bfs(0, 0, 1, 1))
