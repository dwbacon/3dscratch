import math

# Python numeric semantics: int() truncates, //, %, ** and math in radians.
values = [7, -7, 7.9, -7.9]
for v in values:
    print(v, int(v), v // 2, v % 3)
print("pow", 2 ** 10, 3 ** 4, 9 ** 0.5)
print("trig", round(math.sin(math.pi / 6), 6), round(math.cos(0), 6), round(math.degrees(math.atan(1)), 6))
print("sqrt/hypot", math.sqrt(144), math.hypot(3, 4))
print("floor/ceil", math.floor(-2.5), math.ceil(-2.5), math.floor(2.5), math.ceil(2.1))
print("minmax", min(4, -2, 9), max(4, -2, 9), min(3, 3))
a = 5
b = 9
a, b = b, a
print("swap", a, b)
big = 1
for i in range(20):
    big *= 3
print("3^20 =", big)
print("ternary", "yes" if a > b else "no", 10 if a < b else 20)
x = 10
x -= 3
x *= 4
x //= 3
x %= 5
print("aug", x)
total = 0
for i in range(10, 0, -3):
    total = total + i
print("countdown sum", total)
print("abs/round", abs(-3.5), round(2.567, 2), round(7.5))
ys = [1, 1, -1, -1, 0, 3, 0, -2, 0.5]
xs = [1, -1, -1, 1, -2, 0, 0, 0, 2]
for k in range(len(ys)):
    print("atan2", ys[k], xs[k], round(math.degrees(math.atan2(ys[k], xs[k])), 6), round(math.atan2(ys[k], xs[k]), 6))
