"""Turn the prime back into the daughter and let her write.

Usage: python read_daughter.py                    (needs 00-THE-WHOLE-PRIME.txt in the same folder)
       python read_daughter.py 今夜的月            (she continues this opening line)
       python read_daughter.py --length 120       (how many characters she writes; 80 if not given)
       python read_daughter.py --heat 0.7         (lower is more careful, higher is wilder; 0.85 if not given)
       python read_daughter.py --source           (save the program hidden in the prime as hidden_program.py)
       python read_daughter.py --from FILE        (read FILE instead of 00-THE-WHOLE-PRIME.txt: a number in decimal, or a gzip file)

No packages needed. The prime, written as bytes, is a gzip file holding a Python program:
a small model that writes Chinese poetry, weights and all. A "~" in what she writes is where
one poem ends and the next begins. If the window shows boxes instead of Chinese characters,
send the output to a file and open it in a text editor (it is UTF-8):
       python read_daughter.py > poem.txt
"""
import pathlib
import sys
import zlib

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)  # Python caps int parsing at 4,300 digits by default

args = sys.argv[1:]


def option(name, default):
    if name in args:
        i = args.index(name)
        value = args[i + 1]
        del args[i:i + 2]
        return value
    return default


source = "--source" in args
if source:
    args.remove("--source")
length = int(option("--length", 80))
heat = float(option("--heat", 0.85))
here = pathlib.Path(__file__).parent
data = pathlib.Path(option("--from", here / "00-THE-WHOLE-PRIME.txt")).read_bytes()
opening = "".join(args)

if data[:2] != b"\x1f\x8b":  # not a gzip file already: a number written in decimal
    prime = int(data)
    data = prime.to_bytes((prime.bit_length() + 7) // 8, "big")
program = zlib.decompressobj(31).decompress(data)  # 31 = gzip; ignores trailing bytes

if source:
    (here / "hidden_program.py").write_bytes(program)
    print("Saved hidden_program.py")
else:
    she = {"__name__": "daughter"}
    exec(program, she)  # builds her; nothing is written yet
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(end=opening, flush=True)
    she["write"](length, heat, "~" + opening)
