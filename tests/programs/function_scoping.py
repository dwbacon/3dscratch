# Python scoping: names assigned in a function are local unless declared global.
counter = 0
y = 100


def callee():
    y = 0
    for i in range(5):
        y += 5
    return y


def caller():
    y = 5
    r = callee()
    print("caller y", y, "callee returned", r)


def bump():
    global counter
    counter += 1


def shadow():
    counter = 999
    return counter


caller()
bump()
bump()
print("shadow", shadow(), "counter", counter, "module y", y)
