# Recursion: needs a real call stack for locals and return values.
def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)

moves = []

def hanoi(n, src, dst, via):
    if n == 0:
        return
    hanoi(n - 1, src, via, dst)
    moves.append(src * 10 + dst)
    hanoi(n - 1, via, dst, src)

def is_even(n):
    if n == 0:
        return 1
    return is_odd(n - 1)

def is_odd(n):
    if n == 0:
        return 0
    return is_even(n - 1)

def ackermann(m, n):
    if m == 0:
        return n + 1
    if n == 0:
        return ackermann(m - 1, 1)
    return ackermann(m - 1, ackermann(m, n - 1))

for i in range(12):
    print(f"fib({i}) = {fib(i)}")
hanoi(5, 1, 3, 2)
print("hanoi moves", len(moves), moves[0], moves[len(moves) - 1])
print("even 17?", is_even(17), "odd 17?", is_odd(17))
print("ackermann(2, 3) =", ackermann(2, 3))
