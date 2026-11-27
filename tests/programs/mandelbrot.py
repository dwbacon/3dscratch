# Float-heavy nested loops with break: ASCII Mandelbrot.
chars = " .:-=+*#%@"
for row in range(12):
    y0 = -1.2 + row * 0.2
    line = ""
    for col in range(40):
        x0 = -2.1 + col * 0.075
        x = 0.0
        y = 0.0
        it = 0
        while it < 30:
            x2 = x * x
            y2 = y * y
            if x2 + y2 > 4:
                break
            y = 2 * x * y + y0
            x = x2 - y2 + x0
            it += 1
        line = line + chars[it % 10]
    print("|" + line + "|")
