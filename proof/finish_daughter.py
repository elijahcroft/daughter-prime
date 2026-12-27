"""Assemble the prime, prove it, and check that the hidden program comes back byte for byte.

    python finish_daughter.py                      in a folder holding model.gz, model.py and c.txt
    python finish_daughter.py --dir SOURCE --work OUT       read SOURCE, write only into OUT

The same checks as finish.py in the PoeticPrime repository, for a number of any size:

    N = (D * 2^32 + c) * 2^M + 1       D = model.gz read as one integer;  c.txt holds "c M"

1. THE LONG STEP. Pick a small a with Jacobi symbol (a/N) = -1 and compute x = a^K mod N, where
   N - 1 = K * 2^v with K odd, then square x another v-1 times. The result must be N - 1.
   That shows every prime factor of N is 1 mod 2^v. The work is saved every few minutes
   (power.state in the work folder), so the run can be stopped and started again.
   x is written to witness.hex: anyone can repeat just the v-1 squarings, about a third of the work,
   with any program they trust (--use-witness does that here).
2. THE SHORT STEP. From "every prime factor is 1 mod 2^v", N is prime if
     - cube-root test (Brillhart-Lehmer-Selfridge, Theorem 5), when 2^v is above the cube root of N.
       This is finish.py's test and the default whenever it applies; or
     - Konyagin-Pomerance test, when 2^v is only above N^(3/10). See kp.py and REPORT.md.
3. Write the number in decimal to prime.txt, read it back, turn it into bytes, and unzip:
   the result must equal model.py exactly.

Options:  --method auto|bls|kp   --block m (pretend only 2^m of the zeros are known, to try the
Konyagin-Pomerance test on a prime that has more)   --chunk bits   --save seconds   --use-witness FILE
Needs gmpy2 (pip install gmpy2) and kp.py beside this file.
"""
import argparse, hashlib, json, os, sys, time, zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gmpy2
from gmpy2 import mpz
import kp

sys.set_int_max_str_digits(0)
CHECK_P = (1 << 61) - 1                                    # a prime, for the running check of phase 1


def say(*a):
    print(*a, flush=True)


def span(s):
    return f'{s:.0f} s' if s < 120 else (f'{s / 60:.1f} min' if s < 7200 else f'{s / 3600:.2f} h')


def to_bytes(x):
    return int(x).to_bytes((int(x).bit_length() + 7) // 8, 'big')


class Power:
    """a^E mod N for E = K * 2^(v-1), left to right in chunks, with the state saved to disk.
    Phase 1 gives x = a^K (the witness); phase 2 squares it v-1 times."""

    def __init__(self, N, a, K, v, work, chunk, save_every):
        self.N, self.a, self.K, self.v, self.chunk, self.save_every = N, a, K, v, chunk, save_every
        self.file = os.path.join(work, 'power.state')
        self.tag = hashlib.sha256(to_bytes(N)).hexdigest()
        self.kbits = K.bit_length()
        self.total = self.kbits + v - 1                     # squarings in all (the very first is trivial)
        self.snap = (mpz(1), 0, None)                       # (current value, squarings done, witness): always consistent
        self.spent = 0.0
        self.load()

    def load(self):
        if not os.path.exists(self.file): return
        with open(self.file, 'rb') as f:
            head = json.loads(f.readline()); body = f.read()
        if head.get('N') != self.tag or head.get('a') != self.a or hashlib.sha256(body).hexdigest() != head.get('sum'):
            say('  (ignoring power.state: it belongs to another number or is damaged)'); return
        x, w = body[:head['xlen']], body[head['xlen']:]
        self.snap = (mpz(int.from_bytes(x, 'big')), head['done'], mpz(int.from_bytes(w, 'big')) if w else None)
        self.spent = head['spent']
        say(f'  resuming from power.state: {head["done"]:,} of {self.total:,} squarings done, {span(self.spent)} spent so far')

    def save(self):
        x, done, w = self.snap
        bx, bw = to_bytes(x), (to_bytes(w) if w is not None else b'')
        head = {'N': self.tag, 'a': self.a, 'done': done, 'spent': round(self.spent, 1), 'xlen': len(bx),
                'sum': hashlib.sha256(bx + bw).hexdigest()}
        with open(self.file + '.tmp', 'wb') as f:
            f.write(json.dumps(head).encode() + b'\n' + bx + bw); f.flush(); os.fsync(f.fileno())
        os.replace(self.file + '.tmp', self.file)

    def run(self):
        N, K, a, kbits, total = self.N, self.K, self.a, self.kbits, self.total
        t0 = t_last = t_save = t_say = time.time(); done0 = self.snap[1]
        k = N.bit_length(); mu = (mpz(1) << (2 * k)) // N        # for reduction mod N by two multiplications
        Np = N % CHECK_P
        try:
            while self.snap[1] < total:
                x, done, w = self.snap
                if done < kbits:                            # phase 1: the next bits of K, from the top
                    n = min(self.chunk, kbits - done)
                    bits = (K >> (kbits - done - n)) & ((1 << n) - 1)
                    for i in range(n - 1, -1, -1):          # x <- x^2 * a^bit mod N, one bit at a time
                        y = x * x
                        q = ((y >> (k - 1)) * mu) >> (k + 1)
                        r = y - q * N
                        while r >= N: r -= N; q += 1
                        # the same step redone modulo a 61-bit prime: catches a slip in the big multiplications
                        xp = x % CHECK_P
                        if r < 0 or (xp * xp - q % CHECK_P * Np - r) % CHECK_P:
                            raise ArithmeticError('a squaring step failed its check (hardware error?). Run again: it resumes from the last save.')
                        x = r * a % N if (bits >> i) & 1 else r
                    if done + n == kbits: w = x             # x = a^K mod N: the witness
                else:                                       # phase 2: squarings only, GMP's own modular power
                    n = min(self.chunk, total - done)
                    x = gmpy2.powmod(x, mpz(1) << n, N)
                done += n
                self.snap = (x, done, w)
                now = time.time(); self.spent += now - t_last; t_last = now
                if now - t_say >= 30 or done == total:
                    rate = (now - t0) / (done - done0)
                    say(f'  {"phase 1 (a^K)" if done <= kbits else "phase 2 (squarings)"}: {done:,} of {total:,} '
                        f'({100 * done / total:.1f}%), {rate * 1000:.2f} ms per squaring, about {span(rate * (total - done))} left')
                    t_say = now
                if now - t_save >= self.save_every and done < total:
                    self.save(); t_save = t_last = time.time()
        except KeyboardInterrupt:
            self.save(); say('\nStopped. Progress saved; run the same command again to carry on.'); sys.exit(1)
        self.save()
        return self.snap[2], self.snap[0]


def main():
    ap = argparse.ArgumentParser(description='Build the prime, prove it, and check the hidden program.')
    ap.add_argument('--dir', default='.', help='folder with model.gz, model.py and c.txt')
    ap.add_argument('--work', default=None, help='folder for prime.txt, witness.hex, proof.txt and the saved state (default: --dir)')
    ap.add_argument('--method', default='auto', choices=['auto', 'bls', 'kp'])
    ap.add_argument('--block', type=int, default=0, help='use only 2^BLOCK of the zeros in the short step (testing)')
    ap.add_argument('--chunk', type=int, default=4096, help='squarings between progress checks')
    ap.add_argument('--save', type=float, default=300, help='seconds between saves of the state')
    ap.add_argument('--use-witness', default=None, help='skip phase 1: read x from this witness.hex and only square it')
    ap.add_argument('--fast-roots', action='store_true', help='find the cubic\'s roots one way only (default: two ways that must agree)')
    o = ap.parse_args()
    src = o.dir; work = o.work or o.dir
    os.makedirs(work, exist_ok=True)
    t_start = time.time()

    c, M = map(int, open(os.path.join(src, 'c.txt')).read().split()[:2])
    z = open(os.path.join(src, 'model.gz'), 'rb').read()
    program = open(os.path.join(src, 'model.py'), 'rb').read()
    N = (((mpz(int.from_bytes(z, 'big')) << 32) + c) << M) + 1
    nbits = N.bit_length()
    v = gmpy2.bit_scan1(N - 1)                              # N - 1 = K * 2^v, K odd
    K = (N - 1) >> v
    m = o.block or v
    if not 1 <= m <= v: sys.exit(f'--block must be between 1 and {v}')
    F = mpz(1) << m
    say(f'N = (D * 2^32 + {c}) * 2^{M} + 1 has {nbits:,} bits. N - 1 = K * 2^{v} with K odd.')
    say(f'Factored part used for the proof: 2^{m}, which is {100 * m / nbits:.3f}% of N'
        f' (cube-root test needs just over 33.33%, Konyagin-Pomerance 30%).')

    # which short step applies
    if o.method in ('auto', 'bls') and m == v and kp.bls5_ok(N, F): method = 'bls'
    elif o.method in ('auto', 'kp') and kp.kp_ok(N, F): method = 'kp'
    else: sys.exit('NOT PROVEN: the known factor 2^%d is too small for %s.' % (m, {'auto': 'either test', 'bls': 'the cube-root test', 'kp': 'the Konyagin-Pomerance test'}[o.method]))
    say('Short step: ' + ('cube-root test (Brillhart-Lehmer-Selfridge)' if method == 'bls' else 'Konyagin-Pomerance test'))
    if gmpy2.is_square(N): sys.exit('COMPOSITE: a perfect square')

    # 1. the long step
    if o.use_witness:
        head, hexx = open(o.use_witness).read().split('\n')[:2]
        a = int(head.split()[1]); x = mpz(hexx, 16)
        if not 0 < x < N: sys.exit('the witness is not a residue mod N')
        say(f'Using the witness x from {o.use_witness} (claimed to be {a}^K mod N; the proof does not depend on that claim).')
        t0 = time.time(); y = x; left = v - 1
        while left:
            n = min(o.chunk, left); y = gmpy2.powmod(y, mpz(1) << n, N); left -= n
            say(f'  squarings: {v - 1 - left:,} of {v - 1:,}')
        long_note = f'x read from a file; {v - 1:,} squarings in {span(time.time() - t0)}'
    else:
        a = kp.witness_base(N)
        if a is None: sys.exit('NOT PROVEN: no small base with Jacobi symbol -1')
        say(f'Witness base a = {a}. Computing a^((N-1)/2) mod N: {nbits - 1:,} squarings...')
        P = Power(N, a, K, v, work, o.chunk, o.save)
        x, y = P.run()
        open(os.path.join(work, 'witness.hex'), 'w').write(f'base {a} : x = {a}^K mod N, N - 1 = K * 2^{v}; x^(2^{v - 1}) must be N - 1\n{x:x}\n')
        long_note = f'{nbits - 1:,} squarings in {span(P.spent)}'
    if y != N - 1:
        sys.exit('NOT PROVEN: the power is not -1 mod N. Either N is composite or the computation went wrong.')
    say(f'x^(2^{v - 1}) = -1 mod N, so every prime factor of N is 1 mod 2^{v}. ({long_note})')

    # 2. the short step
    t0 = time.time()
    if method == 'bls':
        if not kp.bls5_prime(N, F): sys.exit('COMPOSITE: fails the square test of the cube-root theorem')
        short_note = 'cube-root test: r^2 - 8q is not a square'
    else:
        if nbits > 200000 and not o.fast_roots:
            say('Short step running. Its cross-check of the cubic can take a few minutes at this size, with nothing printed.')
        info = {}
        f = kp.kp_split(N, F, check_roots=not o.fast_roots, info=info)
        if f is not None: sys.exit(f'COMPOSITE: divisible by {f}')
        short_note = (f'Konyagin-Pomerance test: six square tests passed; convergent denominator of {info["v"].bit_length():,} bits; '
                      f'the cubic has {len(info["roots"])} integer root(s) up to 2^{info["A"].bit_length()} and none gives a factor'
                      + ('' if o.fast_roots else ' (two root finders agree)'))
    say(f'{short_note}. ({span(time.time() - t0)})')

    # 3. the hidden program
    s = str(N)
    out = os.path.join(work, 'prime.txt')
    open(out, 'w').write(s + '\n')
    b = int(open(out).read()); b = b.to_bytes((b.bit_length() + 7) // 8, 'big')
    if zlib.decompressobj(31).decompress(b) != program: sys.exit('The number is prime but the hidden program does NOT come back intact.')
    line = (f'PROVEN PRIME, witness {a} - {len(s):,} digits, starts {s[:12]} ends {s[-12:]} - '
            f'{"cube-root" if method == "bls" else "Konyagin-Pomerance"} proof from 2^{m} ({100 * m / nbits:.2f}% of N)')
    open(os.path.join(work, 'proof.txt'), 'w').write(
        f'{line}\nN = (D * 2^32 + {c}) * 2^{M} + 1, D = model.gz ({len(z)} bytes) as an integer; {nbits} bits\n'
        f'long step: {long_note}\nshort step: {short_note}\n'
        f'hidden program: {len(program)} bytes, identical to model.py\nsha256 of prime.txt: {hashlib.sha256((s + chr(10)).encode()).hexdigest()}\n'
        f'gmpy2 {gmpy2.version()}, {gmpy2.mp_version()}; total time {span(time.time() - t_start)}; finished {time.strftime("%Y-%m-%d %H:%M:%S")}\n')
    say(line)
    say(f'The hidden program ({len(program):,} bytes) comes back byte for byte. Total time {span(time.time() - t_start)}.')


if __name__ == '__main__':
    main()
