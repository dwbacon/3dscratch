# List API surface: index/remove/insert/pop/in/enumerate/del, binary search.
items = [5, 3, 8, 1]
items.append(9)
items.insert(0, 7)
print("len", len(items), "first", items[0], "last", items[-1], "second-last", items[-2])
popped = items.pop()
front = items.pop(0)
print("popped", popped, front, "now", len(items))
items.remove(8)
print("index of 1:", items.index(1), "has 3?", 3 in items, "has 42?", 42 in items)
del items[0]
for i, v in enumerate(items):
    print("item", i, v)

sorted_vals = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]

def bsearch(target):
    lo = 0
    hi = len(sorted_vals) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if sorted_vals[mid] == target:
            return mid
        if sorted_vals[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1

for t in [2, 13, 37, 4]:
    print("bsearch", t, bsearch(t))

squares = [i * i for i in range(8)]
s = 0
for v in squares:
    s += v
print("sum squares", s, squares[7])
