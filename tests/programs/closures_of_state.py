# Globals vs locals: functions sharing loop variable names must not clobber each other.
counter = 0

def bump(k):
    global counter
    for i in range(k):
        counter += 1
    return counter

def outer():
    total = 0
    for i in range(5):
        total += bump(i)
    return total

print("outer", outer(), "counter", counter)

def inner_loop():
    acc = 0
    for i in range(3):
        acc += i
    return acc

out = ""
for i in range(4):
    out = out + str(i) + ":" + str(inner_loop()) + " "
print(out)

def default_args(a, b=10, c=100):
    return a + b + c

print("defaults", default_args(1), default_args(1, 2), default_args(1, c=3))

def nested_calls(x):
    return default_args(x, default_args(x)) * 2

print("nested", nested_calls(1))
