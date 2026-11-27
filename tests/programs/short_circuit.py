# `and` / `or` evaluate the right side only when needed (function calls with side effects).
count = 0
items = [5, 6, 7]


def bump(v):
    global count
    count += 1
    return v


def first_big(limit):
    i = 0
    while i < len(items) and bump(items[i]) < limit:
        i += 1
    return i


x = 0
if x == 1 and bump(True):
    print("never")
print("after and:", count)
if x == 0 or bump(True):
    print("or short")
print("after or:", count)
if x == 0 and bump(1) == 1:
    print("both ran")
print("after and2:", count)
r = x == 1 and bump(1) == 1
print(r, count)
s = x == 0 or bump(1) == 1
print(s, count)
if (x == 1 and bump(1) == 1) or (x == 0 and bump(2) == 2) or bump(3) == 3:
    print("mixed", count)
print("first big", first_big(7), count)
print("pure", x == 0 and len(items) == 3, x == 1 or items[0] == 5)
