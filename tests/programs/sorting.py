# In-place quicksort (recursive), merge sort (iterative), insertion sort.
data = [38, 27, 43, 3, 9, 82, 10, 3, 55, -4, 0, 71, 18, 18, 64]

def partition(lo, hi):
    pivot = arr[hi]
    i = lo - 1
    for j in range(lo, hi):
        if arr[j] <= pivot:
            i += 1
            arr[i], arr[j] = arr[j], arr[i]
    arr[i + 1], arr[hi] = arr[hi], arr[i + 1]
    return i + 1

def quicksort(lo, hi):
    if lo < hi:
        p = partition(lo, hi)
        quicksort(lo, p - 1)
        quicksort(p + 1, hi)

arr = []
for v in data:
    arr.append(v)
quicksort(0, len(arr) - 1)
print("quick:", arr[0], arr[1], arr[2], arr[len(arr) - 1])

# bottom-up merge sort
src = []
for v in data:
    src.append(v)
tmp = [0] * 15
width = 1
n = len(src)
while width < n:
    lo = 0
    while lo < n:
        mid = min(lo + width, n)
        hi = min(lo + 2 * width, n)
        i = lo
        j = mid
        k = lo
        while k < hi:
            if i < mid and (j >= hi or src[i] <= src[j]):
                tmp[k] = src[i]
                i += 1
            else:
                tmp[k] = src[j]
                j += 1
            k += 1
        lo += 2 * width
    for k in range(n):
        src[k] = tmp[k]
    width *= 2
out = ""
for v in src:
    out = out + str(v) + ","
print("merge:", out)

# insertion sort on strings
words = ["pear", "apple", "fig", "banana", "kiwi"]
for i in range(1, len(words)):
    key = words[i]
    j = i - 1
    while j >= 0 and len(words[j]) > len(key):
        words[j + 1] = words[j]
        j -= 1
    words[j + 1] = key
print("by length:", words[0], words[1], words[2], words[3], words[4])
