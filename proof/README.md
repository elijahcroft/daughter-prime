# Check the proof

```
pip install gmpy2
python finish_daughter.py --dir . --work out
```

This builds the number from its parts, proves it prime from scratch, and confirms that the hidden program comes back byte
for byte. It took 62 minutes on my PC. You can stop it and start it again.

Two shorter ways, which start from the value saved in `witness.hex`. The proof doesn't depend on where that value came
from.

```
python finish_daughter.py --dir . --work out --use-witness witness.hex
node verify_witness.js . witness.hex --state verify.state      # about 37 minutes, no packages needed
```

| File | What it is |
|---|---|
| `model.gz`, `model.py` | The gzip file at the start of the number, and the program inside it |
| `c.txt` | The counter and the power of two: 2558631 and 240168 |
| `finish_daughter.py`, `kp.py` | The proof, in Python |
| `verify_witness.js` | The second check, in JavaScript, with none of the same code |
| `proof.txt`, `proof_log.txt` | What the first program printed on December 26, 2026 |
| `witness.hex` | The saved value |
| `test_kp.py` | Tests of the method on small numbers. One section takes about 26 minutes |
| [`REPORT.md`](REPORT.md) | Why the method works, with a full proof, and how the code was tested |

I used Python 3.11.9 with gmpy2 2.3.2, and Node 24.11.0. Later that evening the squarings from `witness.hex` and the
last step passed again on a second machine, a Linux cloud server, with the same Python method. The SHA-256 of `00-THE-WHOLE-PRIME.txt` is
`35979d41eba62ac8dc18575d9aba59944169ff5494d25a1ab2d829954fb34bab`, with one line feed at the end of the file.
