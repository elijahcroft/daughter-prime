# Why the proof works

This explains the method in `kp.py` and how the code was tested. It was written with Claude. The proof of the
theorem is given in full, so you can check it without trusting either of us.

## 1. The long step

**Lemma.** If x^(2^(M-1)) = -1 (mod N), then every prime factor p of N is 1 mod 2^M.
*Proof.* Mod p, x^(2^(M-1)) is -1, which is not 1, and its square is 1. So the order of x mod p is exactly
2^M, and the order divides p - 1.

In practice x = a^K mod N for a small a whose Jacobi symbol (a/N) is -1 (if N is prime, Euler's criterion
then gives -1). But the lemma holds for any x: **the proof never needs to trust where x came from.** That
is why `finish_daughter.py` writes x to `witness.hex`: a second program only has to repeat the M-1
squarings, about 30% of the work.

This is Pocklington's theorem for the prime 2 (Pocklington 1914; stated on the PrimePages,
https://t5k.org/prove/prove3_1.html).

## 2. The cube-root test

This is what `finish.py` does for the earlier primes in the PoeticPrime repository.

Brillhart, Lehmer and Selfridge, "New primality criteria and factorizations of 2^m +- 1", Math. Comp. 29
(1975) 620-647, Theorem 5 with m = 1. In the form coded in `finish.py` and `kp.bls5_prime`:
let N - 1 = F R with F even, R odd, and every prime factor of N be 1 mod F. Write R = 2F q + r with
1 <= r < 2F. If N < (F + 1)(2F^2 + (r - 1)F + 1), then N is prime if and only if q = 0 or r^2 - 8q is not a
perfect square. The inequality holds once F is a little above (N/2)^(1/3).

The statement was not checked against the original paper. Wikipedia's "Pocklington primality test" article and the
PrimePages page above confirm the theorem number and the (N/2)^(1/3) threshold, and `test_kp.py whole` checks this
code against every small case (section 4). This prime does not use this test.

## 3. The Konyagin-Pomerance test, used for this prime

**Source:** S. Konyagin and C. Pomerance, "On primes recognizable in deterministic
polynomial time", in The Mathematics of Paul Erdos I (Springer 1997), pages 176-198. Scan on Pomerance's
site: https://math.dartmouth.edu/~carlp/PDF/110.pdf. Their Algorithm 3.2 (pages 10-12 of the scan) takes
n and F with F >= n^(3/10) and every prime factor of n equal to 1 mod F, and returns the complete
factorization of n; its correctness proof follows the algorithm. In the introduction the authors say it
"should be a practical addition to the Brillhart, Lehmer, Selfridge" test. The steps, in their notation:

1. n <= 243: trial division. F >= n^(1/3): the BLS method.
2. Otherwise n^(3/10) <= F < n^(1/3). Write n = c3 F^3 + c2 F^2 + c1 F + 1 in base F and let c4 = c3 F + c2.
   Try to split n through the base-F polynomial, and through the quadratics c4 x^2 + c1 x + 1 and
   (c4 - 1) x^2 + (c1 + F) x + 1.
3. Take consecutive continued-fraction convergents u/v, u'/v' of c1/F with v < F^2/sqrt(n) <= v'.
4. For each integer d with |d - c4 v/F| < 2 n^(3/2)/F^5 (at most four values), find the integer roots of a
   cubic built from d, u, v and the next convergent; a root gives a candidate factor. If nothing splits n,
   n is prime.

**Textbook form:** Crandall and Pomerance, Prime Numbers: A Computational Perspective (2nd ed. 2005), section 4.1,
Theorem 4.1.6, has a tidier version with six square tests and one cubic. The book was not at hand, so here is the
statement that `kp.kp_split` implements, with its proof, so that nothing rests on memory of the book.

**Theorem (as implemented).** Let n - 1 = F R and suppose every prime factor of n is 1 mod F. Suppose
F^10 >= n^3 and F >= 240. Write R = c4 F + c1 with 0 <= c1 < F. Let u, v be integers with v >= 1,
v^2 n < F^4 and (c1 v - u F)^2 F^2 <= n (the convergent of c1/F with the largest such v always qualifies),
and let d be the integer nearest to c4 v / F. Then n is composite if and only if one of these happens:

1. for some t in {0, ..., 5} the number (c1 + tF)^2 - 4(c4 - t) is a perfect square s^2 and, with
   a = (c1 + tF - s)/2, the number aF + 1 is a divisor of n other than 1 and n;
2. the cubic g(x) = v x^3 + (uF - c1 v) x^2 + (c4 v - dF + u) x - d has an integer root a with
   1 <= a <= (sqrt(n) - 1)/F such that aF + 1 divides n.

*Proof.* If either happens n has a proper divisor. Conversely let n be composite, p = aF + 1 its least
prime factor and n/p = bF + 1. Then 1 <= a <= b and aF + 1 <= sqrt(n). Expanding, R = abF + a + b, so
a + b = c1 + tF and ab = c4 - t for an integer t >= 0.

If t <= 5 then (c1 + tF)^2 - 4(c4 - t) = (b - a)^2, and case 1 returns a.

If t >= 6 then b >= 3F, so n > abF^2 >= 3aF^3 and a < n/(3F^3). Eliminating b gives
t(aF + 1) = a^2 - c1 a + c4. Put e = c1 v - uF and w = u + vt, multiply by v and replace c1 v by uF + e:

    w (aF + 1) = v a^2 - e a + c4 v + u,   hence   w a - c4 v/F = (v a^2 - e a - v t)/F.

Since n^(3/2) <= F^5: v a^2 < (F^2/sqrt n)(n/3F^3)^2 <= F/9, and |e| a < (sqrt n/F)(n/3F^3) <= F/3, and
v t <= v(a + b)/F < (aF + bF)/sqrt n < 1 + F^(2/3) (because aF < sqrt n and bF < n/F). For F >= 240,
1 + F^(2/3) <= F/6. So the right side lies strictly between -1/2 and 1/2, and w a, an integer, is d.
Multiplying the displayed identity by a and putting w a = d gives g(a) = 0. That is case 2. QED

Two points that make this safe to rely on:

- The proof uses nothing about u and v except the two inequalities, and the code asserts both with exact
  integers. A bug in the continued fraction could make the test fail to finish, never give a wrong "prime".
- The roots of the cubic are found twice, by two methods with nothing in common (exact bisection between
  the critical points; Hensel lifting from a small prime), and the results must agree.

For F below 240 the bound in the proof is too weak, so there the theorem is checked by exhaustion instead:
every product (aF+1)(bF+1) up to F^(10/3) for every F from 2 to 600 (section 4). Here F = 2^240,168.

**Cost.** For this prime the long step took 59.9 minutes and the short step 2.0 minutes.

## 4. How the code was tested

The first six rows come from `test_kp.py`. "Brute force" means a direct search for
divisors that are 1 mod F.

| Test | What was checked | Result |
|---|---|---|
| coreA | Every n = 1 mod F up to F^(10/3), for every F from 2 to 80 (not only powers of two): 675,650 numbers, 32,151 of them with a divisor 1 mod F | all 32,151 split, none of the others touched, 0 wrong |
| coreB | Every product (aF+1)(bF+1) up to F^(10/3), for every F from 2 to 600 and F = 2^10 to 2^14: 9,576,526 products | all split, 0 missed; 931,959 of them could only be split by the cubic |
| beyond | The same products with F below N^(3/10): `kp_split` must refuse | refuses every time. With the size check switched off it misses 1 in 60,000 just below the line and 1.3% to 1.9% between N^0.29 and N^0.27, so the condition is real |
| whole | The whole procedure `prove(N, m)` for every N = R * 2^m + 1, m = 1 to 11, to 25% past the line (N up to 136 billion), against `gmpy2.is_prime` (exact at this size): 83,073,814 numbers, twice (automatic choice of test, and Konyagin-Pomerance forced) | 0 wrong verdicts (26 minutes). Every prime in range proved: 757,759 by the cube-root test, 4,847,331 by Konyagin-Pomerance. Everything beyond the line refused (16.6 million, 1,337,035 of them prime). Forced Konyagin-Pomerance proved 5,605,025 primes; it declined 65, all with m <= 6, where N is above F^(10/3) but still inside the cube-root zone |
| random | Primes and non-primes of 60 to 6,000 bits with the block between 30.01% and 33.33%, against `gmpy2.is_prime` with 40 rounds; planted composites of seven shapes up to 120,000 bits | 346 primes all proved, 13,841 non-primes all rejected; 5,874 planted composites all split, 1,813 of them only by the cubic; 0 failures |
| roots | The two cubic root finders against brute force on small cubics, and against each other on planted roots up to 100,000 bits | 60,092 cubics, 0 mismatches |
| JavaScript | `verify_witness.js` short step against `kp.py`: 1,021 planted composites and 251 numbers with no divisor, 64 to 20,000 bits | 0 disagreements |

Both programs were also run on the three earlier primes in the PoeticPrime repository, and on a 9,755-digit prime made
for the purpose, which the cube-root test cannot prove and Konyagin-Pomerance can. They agreed every time, and
`finish_daughter.py` refused each earlier prime when it was allowed one power of two too few.
