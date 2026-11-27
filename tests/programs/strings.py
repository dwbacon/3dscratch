# String building, indexing, iteration, f-strings with formatting.
def reverse(s):
    out = ""
    for ch in s:
        out = ch + out
    return out

def is_palindrome(s):
    i = 0
    j = len(s) - 1
    while i < j:
        if s[i] != s[j]:
            return 0
        i += 1
        j -= 1
    return 1

def count_vowels(s):
    n = 0
    for ch in s:
        if ch in "aeiou":
            n += 1
    return n

def split_words(s):
    words.clear()
    cur = ""
    for ch in s:
        if ch == " ":
            if len(cur) > 0:
                words.append(cur)
            cur = ""
        else:
            cur = cur + ch
    if len(cur) > 0:
        words.append(cur)

words = []
sentence = "the quick brown fox jumps over the lazy dog"
split_words(sentence)
print("words:", len(words), "third:", words[2], "last:", words[-1])
print("reversed:", reverse("scratch"))
for w in ["level", "rotor", "python", "noon"]:
    print(w, is_palindrome(w))
print("vowels:", count_vowels(sentence))
pi = 3.14159265
print(f"pi ~ {pi:.2f}, tau ~ {pi * 2:.3f}, n = {len(words)}")
acc = ""
for i in range(5):
    acc += str(i * i)
print("squares:", acc)
name = "Ada"
greeting = "Hello, " + name + "!"
print(greeting, len(greeting))
