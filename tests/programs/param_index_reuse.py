# Parameters and locals used as list indexes many times (index alias / parameter
# copy optimizations), in warp and non-warp procedures, plus single-use call temps.
TITLE = ["dawn", "caught", "arrested", "loop", "gone"]
BODY = ["sun", "cuffs", "badge", "again", "rain"]
log = []


def note(s):
    log.append(s)


def ending_text(end_n):
    t = TITLE[end_n - 1]
    b = BODY[end_n - 1]
    if end_n == 1 or end_n == 2:
        note("paid")
    return f"ENDING {end_n}: {TITLE[end_n - 1]} / {b} / {t} / {BODY[end_n - 1]} {end_n * 2 + end_n * 2}"


def pick(kind, n):
    # a local assigned only in an elif branch, then used as an index many times
    if kind == 0:
        idx = 0
    elif kind == 1:
        idx = n % 5
    elif kind == 2:
        if n > 2:
            idx = 4
        else:
            idx = 3
    else:
        idx = 2
    return TITLE[idx] + BODY[idx] + TITLE[idx] + str(len(BODY[idx]))


def sum_window(start, width):
    total = 0
    k = start
    for i in range(width):
        total += len(TITLE[k]) + len(BODY[k]) + len(TITLE[k])
        k = (k + 1) % 5
    return total + start + start + start + start + start


def twice(x):
    return x * 2


def calls(x):
    a = twice(x) + 1
    b = twice(x) + twice(a)
    return a + b + twice(twice(x))


for n in range(1, 6):
    print(ending_text(n))
    print(pick(n % 4, n), pick(1, n), pick(2, n))
print(sum_window(0, 5), sum_window(3, 4), sum_window(4, 1))
print(calls(3), calls(-2))
print(len(log), log[0])
