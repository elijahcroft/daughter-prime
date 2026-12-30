"""Wake the daughter up and talk to her.

    python3 wake.py          wakes her, then waits for your words (on Windows, write python instead of python3)
    python3 wake.py moon     one poem about the moon

It turns the number in 00-THE-WHOLE-PRIME.txt back into a program, runs it, and puts rough English under what she writes. English or
Chinese words both work. Needs Python 3.8 or newer and nothing else, and it never goes online.

To read the program inside the number before you run it: python3 read_daughter.py --source
"""
import math
import os
import pathlib
import random
import re
import sys
import time
import zlib

if sys.version_info < (3, 8):
    sys.exit("She needs Python 3.8 or newer.")

from english import broken, english, her_word, near_word

PRIME = pathlib.Path(__file__).parent / "00-THE-WHOLE-PRIME.txt"
HEAT = 0.7  # lower is more careful, higher is wilder
MARKS = "。，！？"


def open_prime(digits):
    """The whole trick: write the number as bytes, and they begin with a gzip file. Returns (bytes, program)."""
    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(0)  # Python stops at 4,300 digits unless told not to
    number = int(digits)
    data = number.to_bytes((number.bit_length() + 7) // 8, "big")
    return data, zlib.decompressobj(31).decompress(data)  # 31 means gzip; what comes after the file is ignored


def wake(program):
    """Runs the program. It builds her out of its own text, and gives back her alphabet and her next-letter function."""
    her = {"__name__": "daughter"}
    exec(program, her)
    return her


def sentences(text):
    return [s.strip() for s in re.sub(f"([。！？])", r"\1\n", text).split("\n") if s.strip()]


def poem(her, opening="", most=4, patience=3):
    """Up to `most` sentences that begin with `opening`. She writes up to five drafts, and the one that holds together
    best is kept. `patience` is how many seconds she may take once she has one."""
    alphabet, next_letter = her["A"], her["T"]
    best, best_score, good, drafts, began = [], None, 0, 0, time.time()
    while not (good > 4 or good and time.time() - began > patience or best and drafts > 14):
        drafts += 1
        her["W"] = []  # forget the last draft
        for letter in "~" + opening:
            odds = next_letter(alphabet.find(letter))
        text, likely, count = opening, 0, 0
        while len(text) < 60 and len(sentences(text + "|")) <= most:
            i = random.choices(range(len(alphabet)), [p ** (1 / HEAT) for p in odds[:len(alphabet)]])[0]
            likely, count = likely + math.log(odds[i]), count + 1
            if alphabet[i] == "~":  # her own sign for the end of a poem
                break
            text += alphabet[i]
            odds = next_letter(i)
        lines = [s for s in sentences(text) if s[-1] in MARKS][:most]
        letters = [c for c in "".join(lines) if c not in MARKS]
        repeats = len(set(lines)) < len(lines) or len(set(letters)) <= .6 * len(letters)
        if len(lines) > 1 and len(letters) > 6 and not repeats and all(1 < len(s) < 14 for s in lines):
            good += 1
            score = sum(map(broken, lines)), -likely / count
            if best_score is None or score < best_score:
                best, best_score = lines, score
        elif not good and lines:
            best = lines
    return best


# ---- the part you see ----
COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ


def paint(text, code):
    return f"\033[{code}m{text}\033[0m" if COLOR else text


def red(text):
    return paint(text, "1;31")


def quiet(text):
    return paint(text, "2")


def recite(her, opening):
    if COLOR:
        print(quiet("  …"), end="", flush=True)
    lines = poem(her, opening)
    if COLOR:
        print("\r\033[K", end="")
    for line in lines:
        print("  ", end="")
        for letter in line:
            print(red(letter), end="", flush=True)
            if COLOR:
                time.sleep(.07)
        print("\n  " + english(line), flush=True)
    print()


def answer(her, said):
    word = her_word(said)
    if not word and said:
        word, means, guess = near_word(said)
        print(quiet(f"  She never learned “{said}”" + (", so here is" if guess else ". Her nearest word is") + f" “{means}”."))
    recite(her, word)


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    if os.name == "nt":
        os.system("")  # lets older Windows consoles show color
    if not PRIME.exists():
        sys.exit("00-THE-WHOLE-PRIME.txt has to be in the same folder: https://github.com/elijahcroft/daughter-prime")
    digits = PRIME.read_text().strip()

    def step(what, looks, size):
        print(f"  {what:<15}{quiet(looks.ljust(32))}{size}", flush=True)
        if COLOR:
            time.sleep(.8)

    print()
    step("A prime number", digits[:29] + "…", f"{len(digits):,} digits")
    data, program = open_prime(digits)
    step("as a file", data[:9].hex(" ") + " …", f"{len(data):,} bytes")
    step("unzipped", "import math,random,sys …", f"{len(program):,} bytes of Python")
    her = wake(program)
    print(f"  {'is her.':<15}{quiet('Rough English, by a small dictionary.')}\n")
    if sys.argv[1:]:
        return answer(her, " ".join(sys.argv[1:]))
    recite(her, "我在。")  # "I am here." The rest is up to her.
    print("  Give her a word, in English or Chinese. " + quiet("Enter alone lets her choose. Ctrl+C says goodbye.") + "\n")
    while True:
        said = input(red("  > ")).strip()
        if said.lower() in ("quit", "exit"):
            raise EOFError
        answer(her, said)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n  再見。\n  Goodbye.\n")
