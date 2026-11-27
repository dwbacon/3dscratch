# break / continue / while-else-free loop logic, sieve, factorization.
limit = 300
sieve = [1] * 301
sieve[0] = 0
sieve[1] = 0
p = 2
while p * p <= limit:
    if sieve[p] == 1:
        for m in range(p * p, limit + 1, p):
            sieve[m] = 0
    p += 1
count = 0
last = 0
for i in range(limit + 1):
    if sieve[i] == 0:
        continue
    count += 1
    last = i
print("primes <= 300:", count, "largest:", last)

def factorize(n):
    out = ""
    d = 2
    while n > 1:
        if d * d > n:
            out = out + str(n) + " "
            break
        while n % d == 0:
            out = out + str(d) + " "
            n = n // d
        d += 1
    return out

for n in [360, 97, 1001, 65536, 999]:
    print(n, "=", factorize(n))

# first number whose collatz chain is longer than 100
def collatz_len(n):
    steps = 0
    while n != 1:
        if n % 2 == 0:
            n = n // 2
        else:
            n = 3 * n + 1
        steps += 1
    return steps

found = 0
for start in range(1, 1000):
    if collatz_len(start) > 100:
        found = start
        break
print("first collatz > 100 steps:", found, collatz_len(found))

def gcd(a, b):
    while b:
        a, b = b, a % b
    return a

print("gcd", gcd(1071, 462), "lcm", 1071 * 462 // gcd(1071, 462))
