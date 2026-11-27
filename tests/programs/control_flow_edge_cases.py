# Calls in while conditions, elif chains with calls, ternaries in arguments,
# early returns from nested loops, while True + break, continue in while.
def remaining(n):
    return n - 3

def classify(n):
    if n % 15 == 0:
        return "FizzBuzz"
    elif n % 5 == 0:
        return "Buzz"
    elif n % 3 == 0:
        return "Fizz"
    return str(n)

def first_pair_summing_to(target):
    for i in range(10):
        for j in range(10):
            if i * 3 + j * 7 == target:
                return i * 100 + j
    return -1

def double(x):
    return x * 2

n = 20
steps = 0
while remaining(n) > 0:
    n -= 4
    steps += 1
print("steps", steps, "n", n)

line = ""
for i in range(1, 16):
    line = line + classify(i) + " "
print(line)

print("pair", first_pair_summing_to(41), first_pair_summing_to(2))

total = 0
k = 0
while True:
    k += 1
    if k % 2 == 0:
        continue
    if k > 15:
        break
    total += double(k if k < 10 else 0)
print("total", total, "k", k)

x = 7
label = "big" if x > 5 else "small"
print(label, double(3 if x > 5 else 4), double(double(double(1))))

def sign(v):
    if v > 0:
        return 1
    if v < 0:
        return -1
    return 0

print("signs", sign(-5), sign(0), sign(9), sign(-5) + sign(9) * 10)

count = 0
for a in range(3):
    for b in range(3):
        if a == b:
            continue
        for c in range(3):
            if c == a or c == b:
                continue
            count += 1
print("perm3", count)
