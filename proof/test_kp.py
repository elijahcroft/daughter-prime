"""Tests for kp.py. Run:  python test_kp.py [section ...]     (no arguments = all sections)

  roots    the two cubic root finders against brute force and against each other
  coreA    the heart of the method on small numbers, exhaustively: every n = 1 mod F up to F^(10/3) for
           every F <= 80 (all integers F, not only powers of two), compared with a brute-force search
           for divisors that are 1 mod F
  coreB    every product (aF+1)(bF+1) <= F^(10/3) for every F <= 600 and for F = 2^10 .. 2^14:
           the method must split every one of them
  beyond   the same products with F BELOW N^(3/10): shows that the size condition is needed
  whole    the whole procedure prove(N, m) for EVERY N = R*2^m + 1 (m = 1..11) up to and past
           2^(10m/3), against gmpy2.is_prime (exact below 2^64)
  random   larger random cases: primes and non-primes of 60 to 6000 bits against gmpy2.is_prime with
           40 rounds, and planted composites up to 120,000 bits
Each section prints one PASS/FAIL line. Results are appended to test_log.txt.
"""
import ctypes, math, random, sys, time
import gmpy2
from gmpy2 import mpz
import kp

try: ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)  # below normal
except Exception: pass

LOG = open('test_log.txt', 'a', encoding='utf-8')


def say(*a):
    line = ' '.join(str(x) for x in a)
    print(line, flush=True); LOG.write(line + '\n'); LOG.flush()


def in_zone(n, F):
    return F ** 10 >= n ** 3


def t_roots():
    rng = random.Random(7); n = bad = 0
    for trial in range(60000):
        g3 = rng.randrange(1, 30)
        kind = rng.randrange(4)
        if kind == 0:                                   # random small coefficients
            g = [g3] + [rng.randrange(-400, 400) for _ in range(3)]
        else:                                           # planted integer roots, sometimes repeated
            r1 = rng.randrange(-5, 60); r2 = rng.choice([r1, rng.randrange(-60, 60)]); r3 = rng.randrange(-80, 80)
            if kind == 3: r3 = r2
            g = [g3, -g3 * (r1 + r2 + r3), g3 * (r1 * r2 + r1 * r3 + r2 * r3), -g3 * r1 * r2 * r3]
        A = rng.randrange(0, 70)
        want = [x for x in range(1, A + 1) if kp._ev(g, x) == 0]
        b = kp.roots_bisect(g, A); h = kp.roots_hensel(g, A)
        n += 1
        if b != want or (h is not None and h != want): bad += 1; say('  roots mismatch', g, A, want, b, h)
    # big planted roots: one integer root a, the other two real or complex and not integers
    for bits in (200, 2000, 20000, 100000):
        for _ in range(40 if bits < 20000 else (10 if bits < 100000 else 2)):
            a = mpz(rng.getrandbits(bits)) | 1; g3 = mpz(rng.getrandbits(bits // 2)) | 1
            p, q = mpz(rng.getrandbits(bits)) - (1 << (bits - 1)), mpz(rng.getrandbits(2 * bits))   # g3 x^2 + p x + q
            g = [g3, p - g3 * a, q - p * a, -q * a]
            A = a + rng.getrandbits(bits // 3)
            b = kp.roots_bisect(g, A); h = kp.roots_hensel(g, A); n += 1
            if a not in b or b != h: bad += 1; say('  big roots mismatch at', bits, 'bits')
            b2 = kp.roots_bisect(g, a - 1); h2 = kp.roots_hensel(g, a - 1)
            if a in b2 or b2 != h2: bad += 1; say('  root outside range reported at', bits, 'bits')
    say('roots  :', 'PASS' if not bad else 'FAIL', '-', n, 'cubics,', bad, 'mismatches')
    return bad


def has_class_divisor(n, F):
    """Brute force: does n have a divisor d = 1 mod F with 1 < d < n?"""
    d = F + 1
    while d * d <= n:
        if n % d == 0: return True
        d += F
    return False


def t_coreA(fmax=80):
    t0 = time.time(); total = split = missed = wrong = 0; missed_list = []
    for F in range(2, fmax + 1):
        n = F + 1
        top = gmpy2.iroot(mpz(F) ** 10, 3)[0]
        while n <= top:
            want = has_class_divisor(n, F)
            f = kp.kp_split(n, F, _unchecked=True)
            total += 1
            if f is not None and (n % f or f in (1, n)): wrong += 1
            if want and f is None: missed += 1; missed_list.append((F, n))
            if not want and f is not None: wrong += 1
            split += f is not None
            n += F
    big = [x for x in missed_list if x[1] >= kp.KP_MIN_N and x[0] >= kp.KP_MIN_F]
    say('coreA  :', 'PASS' if not big and not wrong else 'FAIL', f'- every n = 1 mod F, F = 2..{fmax}, n <= F^(10/3): {total} numbers,',
        f'{split} split, {wrong} wrong answers, {missed} missed in all, {len(big)} missed with n >= {kp.KP_MIN_N} and F >= {kp.KP_MIN_F}',
        f'({time.time() - t0:.0f} s)')
    if missed_list: say('         missed (F, n):', missed_list[:40])
    return len(big) + wrong


def pairs(F, top):
    """All (a, b), 1 <= a <= b, with (aF+1)(bF+1) <= top."""
    a = 1
    while (a * F + 1) ** 2 <= top:
        bmax = (top // (a * F + 1) - 1) // F
        for b in range(a, bmax + 1):
            yield a, b
        a += 1


def t_coreB():
    t0 = time.time(); total = missed = ncubic = 0; missed_list = []
    Fs = list(range(2, 601)) + [2 ** m for m in range(10, 15)]
    for F in Fs:
        top = gmpy2.iroot(mpz(F) ** 10, 3)[0]
        for a, b in pairs(F, top):
            n = (a * F + 1) * (b * F + 1)
            info = {}; f = kp.kp_split(n, F, info=info, _unchecked=True)
            total += 1; ncubic += bool(info)
            if f is None or n % f or f in (1, n): missed += 1; missed_list.append((F, a, b))
    big = [x for x in missed_list if x[0] >= kp.KP_MIN_F and (x[1] * x[0] + 1) * (x[2] * x[0] + 1) >= kp.KP_MIN_N]
    say('coreB  :', 'PASS' if not big else 'FAIL', f'- every product (aF+1)(bF+1) <= F^(10/3), F = 2..600 and 2^10..2^14: {total} products ({ncubic} of them split only by the cubic),',
        f'{missed} not split in all, {len(big)} not split inside the stated limits ({time.time() - t0:.0f} s)')
    if missed_list: say('         not split (F, a, b):', missed_list[:40])
    return len(big)


def t_beyond():
    """Below the 3/10 line the method must NOT be trusted: count how often it misses a planted factor."""
    out = []
    for F in (2 ** 8, 2 ** 10, 2 ** 12):
        lo = gmpy2.iroot(mpz(F) ** 10, 3)[0]
        for label, top in (('F = N^0.30 .. N^0.29', gmpy2.iroot(mpz(F) ** 100, 29)[0]), ('F = N^0.29 .. N^0.27', gmpy2.iroot(mpz(F) ** 100, 27)[0])):
            rng = random.Random(F); total = missed = 0
            while total < 20000:
                a = rng.randrange(1, int(gmpy2.isqrt(top)) // F + 1)
                b = rng.randrange(a, int(top // (a * F + 1)) // F + 2)
                n = (a * F + 1) * (b * F + 1)
                if not lo < n <= top: continue
                total += 1
                if kp.kp_split(n, F, _unchecked=True) is None: missed += 1
                try:
                    kp.kp_split(n, F); raise SystemExit('kp_split accepted an F that is too small')
                except ValueError: pass
            out.append(f'F=2^{F.bit_length() - 1} {label}: {missed}/{total} missed')
            lo = top
    say('beyond :', 'PASS - kp_split refuses every such case; with the check switched off it would miss:', '; '.join(out))
    return 0


def t_whole(mmax=11, mmin=1):
    t0 = time.time(); bad = 0
    for m in range(mmin, mmax + 1):
        F = 1 << m
        top = int(gmpy2.iroot(mpz(F) ** 10, 3)[0])
        Rtop = (top * 5 // 4) // F if m >= 4 else 4000          # go 25% past the line to see refusals
        tally = {}
        for R in range(1, Rtop + 1):
            N = R * F + 1
            isp = gmpy2.is_prime(N)
            for method in ('auto', 'kp'):
                v, why = kp.prove(N, m, method)
                zone = 'cube' if kp.bls5_ok(N, F) else ('kp' if kp.kp_ok(N, F) else 'too small')
                key = (method, zone, isp, v)
                tally[key] = tally.get(key, 0) + 1
                if v == 'prime' and not isp: bad += 1; say('  WRONG: says prime for composite', N, m, method)
                if v == 'composite' and isp: bad += 1; say('  WRONG: says composite for prime', N, m, method)
                if method == 'auto' and zone != 'too small' and v == 'refuse': bad += 1; say('  refused inside its range', N, m, why)
                if method == 'auto' and zone == 'too small' and v != 'refuse': bad += 1; say('  did not refuse', N, m)
        g = lambda meth, zone, isp, v: tally.get((meth, zone, isp, v), 0)
        say(f'  m={m:2d} N up to {Rtop * F + 1}: cube-root zone {g("auto", "cube", True, "prime")} primes all proved, '
            f'{g("auto", "cube", False, "composite")} composites; KP zone {g("auto", "kp", True, "prime")} primes all proved, '
            f'{g("auto", "kp", False, "composite")} composites; refused {g("auto", "too small", True, "refuse") + g("auto", "too small", False, "refuse")} '
            f'({g("auto", "too small", True, "refuse")} of them prime); forcing KP everywhere it is valid: '
            f'{g("kp", "cube", True, "prime") + g("kp", "kp", True, "prime")} primes proved, '
            f'{g("kp", "cube", True, "refuse") + g("kp", "kp", True, "refuse")} primes refused')
    say('whole  :', 'PASS' if not bad else 'FAIL', f'- every N = R*2^m+1 for m = {mmin}..{mmax}: {bad} wrong verdicts ({time.time() - t0:.0f} s)')
    return bad


def t_random():
    t0 = time.time(); rng = random.Random(2026); bad = 0
    # primes and non-primes in the KP zone, 60 to 6000 bits
    np_ = nc = 0
    for bits in (60, 100, 200, 400, 800, 1500, 3000, 6000):
        want = 60 if bits <= 800 else (20 if bits <= 3000 else 6)
        got = 0
        while got < want:
            frac = rng.uniform(0.3001, 0.3333)
            m = max(3, math.ceil(bits * frac)); R = rng.getrandbits(bits - m) | (1 << (bits - m - 1)) | rng.choice([0, 1])
            N = mpz(R) * (1 << m) + 1
            if not kp.kp_ok(N, mpz(1) << m): continue
            isp = gmpy2.is_prime(N, 40)
            if not isp and nc > 40 * (np_ + 1): continue          # keep the mix reasonable
            v, why = kp.prove(N, m, 'kp')
            if isp: np_ += 1; got += 1
            else: nc += 1
            if (v == 'prime') != isp: bad += 1; say('  WRONG at', bits, 'bits:', v, why, 'but is_prime says', isp)
    # planted composites: the cases a wrong method would let through
    npl = ncubic = 0
    shapes = ['a=1', 'tiny a', 'balanced', 'b<F (t small)', 'three factors', 'edge of zone', 'random']
    for bits in (64, 200, 1000, 5000, 30000, 120000):
        reps = 300 if bits <= 1000 else (60 if bits <= 5000 else (15 if bits <= 30000 else 4))
        for shape in shapes:
            done = 0; tries = 0
            while done < reps and tries < reps * 200:
                tries += 1
                frac = rng.uniform(0.3001, 0.3333) if shape != 'edge of zone' else 0.3001
                m = max(8, math.ceil(bits * frac)); F = mpz(1) << m
                rest = bits - 2 * m                                 # bits available for a*b
                if rest < 2: continue
                if shape == 'a=1': a = mpz(1)
                elif shape == 'tiny a': a = mpz(rng.randrange(1, 1000))
                elif shape == 'balanced': a = mpz(rng.getrandbits(rest // 2) | 1)
                elif shape == 'b<F (t small)': a = mpz(rng.getrandbits(max(1, rest - m + rng.randrange(1, 4))) | 1)
                else: a = mpz(rng.getrandbits(rng.randrange(1, rest // 2 + 1)) | 1)
                bb = rest - a.bit_length() + 1
                if bb < 1: continue
                b = mpz(rng.getrandbits(bb) | (1 << (bb - 1)))
                if shape == 'three factors':
                    c = mpz(rng.getrandbits(max(1, bb // 2)) | 1); b2 = b >> c.bit_length()
                    if b2 < 1: continue
                    cof = (b2 * F + 1) * (c * F + 1)
                    if (cof - 1) % F: continue
                    N = (a * F + 1) * cof
                else:
                    if b < a: a, b = b, a
                    N = (a * F + 1) * (b * F + 1)
                if not kp.kp_ok(N, F): continue
                info = {}; f = kp.kp_split(N, F, info=info); done += 1; npl += 1; ncubic += bool(info)
                if f is None or N % f or f in (1, N): bad += 1; say('  MISSED planted factor:', shape, bits, 'bits')
    say('random :', 'PASS' if not bad else 'FAIL', f'- {np_} primes all proved and {nc} non-primes all rejected (against gmpy2.is_prime, 40 rounds); '
        f'{npl} planted composites up to 120,000 bits all split ({ncubic} of them only by the cubic); {bad} failures ({time.time() - t0:.0f} s)')
    return bad


if __name__ == '__main__':
    todo = sys.argv[1:] or ['coreA', 'coreB', 'beyond', 'whole', 'random', 'roots']
    say('--- test_kp.py', ' '.join(todo), time.strftime('%Y-%m-%d %H:%M:%S'), 'gmpy2', gmpy2.version())
    fails = 0
    for name in todo:
        fails += globals()['t_' + name]()
    say('ALL PASS' if not fails else f'{fails} FAILURES')
    sys.exit(1 if fails else 0)
