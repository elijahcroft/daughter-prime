"""Primality proofs for N = R*F + 1 when the factored part F of N-1 is a power of two that may be
SMALLER than the cube root of N (down to N^(3/10)).   Needs gmpy2.

The proof has two halves.

1. POCKLINGTON (the long computation). If x^(F/2) = -1 (mod N) for some x, with F = 2^m dividing N-1,
   then every prime factor p of N is 1 mod F.  (Mod p the order of x is exactly 2^m, and the order
   divides p-1.)  In practice x = a^((N-1)/F) for a small a with Jacobi symbol (a/N) = -1.

2. NO DIVISOR IN THE CLASS 1 MOD F (seconds). Given half 1, N is composite only if N = (aF+1)(bF+1)
   with 1 <= a <= b.  Two criteria rule that out:
     bls5()      Brillhart-Lehmer-Selfridge 1975, Theorem 5 (m = 1): needs F above about (N/2)^(1/3).
                 This is what finish.py does.
     kp_split()  Konyagin-Pomerance 1997, Algorithm 3.2, in the form of Crandall-Pomerance
                 Theorem 4.1.6: needs only F^10 >= N^3.  Six square tests, one continued fraction and
                 the integer roots of one cubic.  REPORT.md gives the statement and a full proof of
                 exactly what is coded here.

Nothing here is probabilistic: 'prime' is returned only when both halves hold.
"""
import gmpy2
from gmpy2 import mpz, isqrt, is_square, invert

BASES = [3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97,
         101, 103, 107, 109, 113, 127, 131, 137, 139, 149, 151, 157, 163, 167, 173, 179, 181, 191, 193, 197, 199]
LIFT_PRIMES = [3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97]
KP_MIN_F = 6          # see REPORT.md: proved for F >= 240, checked exhaustively for every smaller F
KP_MIN_N = 214


def zeros_block(kbits, proof='kp'):
    """M for N = K * 2^M + 1, where K = D * 2^32 + c has kbits bits (kbits = (D << 32).bit_length()).
    'cube': the layout used so far, M about kbits/2, for the cube-root proof.
    'kp':   the shortest block the Konyagin-Pomerance proof accepts, M just over 3/7 of kbits, so that
            2^M >= N^(3/10). Both are multiples of 8, so the gzip bytes stay aligned; 'kp' includes 8 to 15 spare bits."""
    if proof == 'cube': return (kbits // 2 + 40) // 8 * 8
    return ((3 * kbits + 6) // 7 + 15) // 8 * 8


def _must(ok, what):
    """A check the proof depends on. Not an assert statement, so 'python -O' cannot switch it off."""
    if not ok: raise RuntimeError('internal check failed: ' + what)


# ---------------------------------------------------------------- integer roots of a cubic
def _ev(g, x):
    return ((g[0] * x + g[1]) * x + g[2]) * x + g[3]


def _dev(g, x):
    return (3 * g[0] * x + 2 * g[1]) * x + g[2]


def roots_bisect(g, A):
    """Every integer a in [1, A] with g(a) = 0, for a cubic g = [g3, g2, g1, g0] with g3 > 0.
    Exact integer arithmetic only. The real line is cut at the critical points of g; on each piece g is
    strictly monotonic, so a sign change pins down the only root there and bisection finds it."""
    g = [mpz(c) for c in g]; A = mpz(A)
    _must(g[0] > 0, 'leading coefficient must be positive')
    if A < 1: return []
    special = []
    disc = g[1] * g[1] - 3 * g[0] * g[2]          # g' = 3 g3 x^2 + 2 g2 x + g1 has real roots iff disc >= 0
    if disc >= 0:
        s = isqrt(disc)                            # the critical points are (-g2 -+ sqrt(disc)) / (3 g3)
        for k in ((-g[1] - s - 1) // (3 * g[0]), (-g[1] + s) // (3 * g[0])):
            special += [k, k + 1, k + 2]           # each critical point lies in [k, k + 4/3]
    special = sorted(set(x for x in special if 1 <= x <= A))
    roots = [x for x in special if _ev(g, x) == 0]
    # the monotonic pieces are the gaps between special points (critical points are inside the triples)
    cuts = [mpz(0)] + special + [A + 1]
    for lo, hi in zip(cuts, cuts[1:]):
        lo, hi = lo + 1, hi - 1                    # integers strictly between two cuts
        if lo > hi: continue
        glo, ghi = _ev(g, lo), _ev(g, hi)
        if glo == 0: roots.append(lo); continue
        if ghi == 0: roots.append(hi); continue
        if (glo > 0) == (ghi > 0): continue        # monotonic and no sign change: no root in between
        while hi - lo > 1:
            mid = (lo + hi) >> 1
            gm = _ev(g, mid)
            if gm == 0: roots.append(mid); break
            if (gm > 0) == (glo > 0): lo = mid
            else: hi = mid
    return sorted(set(roots))


def roots_hensel(g, A):
    """The same set as roots_bisect, found a different way: every integer root is a root mod p, and a
    simple root mod p lifts in exactly one way to a root mod p^k (Hensel). Lift past A and test."""
    g = [mpz(c) for c in g]; A = mpz(A)
    if A < 1: return []
    for p in LIFT_PRIMES:
        gp = [int(c % p) for c in g]
        if not any(gp): continue
        rs = [r for r in range(p) if _ev(gp, r) % p == 0]
        if any(_dev(gp, r) % p == 0 for r in rs): continue      # a repeated root mod p: use another prime
        out = []
        for r in rs:
            x, pk = mpz(r), mpz(p)
            while pk <= A:
                pk = pk * pk
                x = (x - _ev(g, x) * invert(_dev(g, x) % pk, pk)) % pk
            _must(_ev(g, x) % pk == 0, 'Hensel lifting failed')
            if 1 <= x <= A and _ev(g, x) == 0: out.append(x)
        return sorted(out)
    return None                                                  # no usable prime (never seen): caller uses bisection


def integer_roots(g, A, check=True):
    """Integer roots in [1, A]. With check=True both methods run and must agree."""
    h = roots_hensel(g, A)
    if h is not None and not check: return h
    b = roots_bisect(g, A)
    _must(h is None or h == b, 'the two root finders disagree')
    return b


# ---------------------------------------------------------------- half 2: divisors that are 1 mod F
def convergent(c1, F, vmax):
    """The continued-fraction convergent u/v of c1/F with the largest v <= vmax (v >= 1 always)."""
    p0, q0, p1, q1 = mpz(1), mpz(0), c1 // F, mpz(1)
    num, den = F, c1 % F
    while den:
        a, rem = divmod(num, den)
        p2, q2 = a * p1 + p0, a * q1 + q0
        if q2 > vmax: break
        p0, q0, p1, q1 = p1, q1, p2, q2
        num, den = den, rem
    return p1, q1


def kp_ok(N, F):
    """True when kp_split's conclusion is a theorem for this N and F."""
    return (N - 1) % F == 0 and F >= KP_MIN_F and N >= KP_MIN_N and mpz(F) ** 10 >= mpz(N) ** 3


def kp_split(N, F, check_roots=True, info=None, _unchecked=False):
    """ASSUMING every prime factor of N is 1 mod F, and F^10 >= N^3: returns None if N is prime, or a
    nontrivial factor of N. (Without the assumption a returned factor is still a true factor.)
    _unchecked skips the size conditions; it exists only so the tests can show where the method breaks."""
    N, F = mpz(N), mpz(F)
    if not _unchecked and not kp_ok(N, F): raise ValueError('F is too small for this test: need F^10 >= N^3')
    c4, c1 = divmod((N - 1) // F, F)                # N = c4 F^2 + c1 F + 1,  0 <= c1 < F

    def is_factor(a):
        f = a * F + 1
        return f if 1 < f < N and N % f == 0 else None

    # (1) N = (aF+1)(bF+1) means a + b = c1 + tF and ab = c4 - t for some t >= 0. Small t: a square test.
    for t in range(6):
        s = c1 + t * F
        d = s * s - 4 * (c4 - t)
        if d >= 0 and is_square(d):
            f = is_factor((s - isqrt(d)) // 2)
            if f: return f
    # (2) t >= 6. Then the smaller cofactor a is an integer root of one cubic.
    vmax = isqrt((F ** 4 - 1) // N)                 # v <= vmax  <=>  v^2 N < F^4
    u, v = convergent(c1, F, vmax)
    e = c1 * v - u * F
    if not _unchecked:                              # all the proof needs from u and v
        _must(v >= 1 and v * v * N < F ** 4 and e * e * F * F <= N, 'the convergent does not satisfy its bounds')
    d = (2 * c4 * v + F) // (2 * F)                 # nearest integer to c4 v / F
    g = [v, -e, c4 * v - d * F + u, -d]
    A = (isqrt(N) - 1) // F                         # the smaller factor is at most sqrt(N)
    roots = integer_roots(g, A, check_roots)
    if info is not None: info.update(u=u, v=v, d=d, A=A, roots=roots, cubic=g)
    for a in roots:
        f = is_factor(a)
        if f: return f
    return None


def bls5_ok(N, F):
    """Hypotheses of Brillhart-Lehmer-Selfridge Theorem 5 with m = 1: F even, R odd, N < (F+1)(2F^2 + (r-1)F + 1)."""
    N, F = mpz(N), mpz(F)
    if (N - 1) % F or F % 2: return False
    R = (N - 1) // F
    r = R % (2 * F)
    return R % 2 == 1 and N < (F + 1) * (2 * F * F + (r - 1) * F + 1)


def bls5_prime(N, F):
    """ASSUMING every prime factor of N is 1 mod F and bls5_ok: True iff N is prime (as in finish.py)."""
    N, F = mpz(N), mpz(F)
    if not bls5_ok(N, F): raise ValueError('F is too small for the cube-root test')
    q, r = divmod((N - 1) // F, 2 * F)
    d = r * r - 8 * q
    return q == 0 or d < 0 or not is_square(d)


# ---------------------------------------------------------------- half 1 and the whole procedure
def witness_base(N):
    """Smallest listed a with Jacobi symbol (a/N) = -1, or None."""
    for a in BASES:
        if a % N and gmpy2.jacobi(a, N) == -1: return a
    return None


def prove(N, m, method='auto', check_roots=True):
    """Decide N = R * 2^m + 1 (2^m must divide N - 1; R may be even).
    Returns ('prime', how), ('composite', why), or ('refuse', why) when 2^m is too small to prove anything
    or no witness exists. 'prime' is only ever returned with a complete proof.
    method: 'auto' (cube-root test when it applies, else Konyagin-Pomerance), 'kp', or 'bls'."""
    N = mpz(N); F = mpz(1) << m
    if N < 3 or N % 2 == 0 or (N - 1) % F: raise ValueError('need odd N with 2^m dividing N - 1')
    use_bls = method in ('auto', 'bls') and bls5_ok(N, F)
    if not use_bls and (method == 'bls' or not kp_ok(N, F)):
        return 'refuse', 'the factored part 2^%d is too small' % m
    if is_square(N): return 'composite', 'a perfect square'
    a = witness_base(N)
    if a is None: return 'refuse', 'no small base with Jacobi symbol -1'
    if gmpy2.powmod(a, (N - 1) // 2, N) != N - 1:
        return 'composite', 'fails Euler\'s criterion for base %d' % a
    # now every prime factor of N is 1 mod 2^(2-adic valuation of N-1), so also 1 mod F
    if use_bls:
        return ('prime', 'BLS cube-root test, witness %d' % a) if bls5_prime(N, F) else ('composite', 'BLS square test')
    f = kp_split(N, F, check_roots)
    return ('prime', 'Konyagin-Pomerance test, witness %d' % a) if f is None else ('composite', 'factor %d' % f)
