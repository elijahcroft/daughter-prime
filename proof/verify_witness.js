// Second check of the proof, written separately in JavaScript. It starts from the value in witness.hex.
// It uses the JavaScript engine's own big-number arithmetic (BigInt), not GMP, and shares no code
// with finish_daughter.py.
//
//   node verify_witness.js SOURCE_FOLDER WITNESS_FILE [--block m] [--state FILE]
//
// SOURCE_FOLDER holds model.gz, model.py and c.txt ("c M").   N = (D * 2^32 + c) * 2^M + 1.
// WITNESS_FILE is the witness.hex written by finish_daughter.py: a number x, in hex, on line 2.
//
// What it checks:
//  1. x^(2^(v-1)) = -1 (mod N), where 2^v is the power of two in N - 1.  Whatever x is, this shows
//     that every prime factor of N is 1 mod 2^v.  (v - 1 squarings: about a third of the full power.)
//  2. The short step: the cube-root test of Brillhart, Lehmer and Selfridge when 2^v is big enough,
//     otherwise the Konyagin-Pomerance test (needs 2^v >= N^(3/10)).
//  3. N written in bytes unzips to exactly model.py.
// --block m uses only 2^m in step 2 (to try the Konyagin-Pomerance test on a prime with more zeros).
// --state FILE saves progress of step 1 every ten minutes (--save seconds to change) and resumes from it.
'use strict';
const fs = require('fs'), path = require('path'), zlib = require('zlib');

const bitLength = n => n === 0n ? 0 : n.toString(2).length;
function isqrt(n) {                                   // floor of the square root, by Newton's method
  if (n < 2n) return n;
  let x = 1n << BigInt((bitLength(n) + 1) >> 1);
  for (;;) { const y = (x + n / x) >> 1n; if (y >= x) return x; x = y; }
}
const mod = (a, m) => { const r = a % m; return r < 0n ? r + m : r; };
const evalG = (g, x) => ((g[0] * x + g[1]) * x + g[2]) * x + g[3];
const derG = (g, x) => (3n * g[0] * x + 2n * g[1]) * x + g[2];

// every integer a in [1, A] with g(a) = 0: lift the roots mod a small prime p to roots mod p^k > A
function integerRoots(g, A) {
  if (A < 1n) return [];
  for (const p of [5n, 7n, 11n, 13n, 17n, 19n, 23n, 29n, 31n, 37n, 41n, 43n, 47n, 53n, 59n, 61n, 67n, 71n]) {
    const gp = g.map(c => mod(c, p));
    if (gp.every(c => c === 0n)) continue;
    const rs = []; let simple = true;
    for (let r = 0n; r < p; r++) if (mod(evalG(gp, r), p) === 0n) { rs.push(r); if (mod(derG(gp, r), p) === 0n) simple = false; }
    if (!simple) continue;
    const out = [];
    for (const r of rs) {
      let x = r, pk = p, inv = 0n;
      for (let i = 1n; i < p; i++) if (mod(derG(gp, r) * i, p) === 1n) inv = i;      // 1 / g'(r) mod p
      while (pk <= A) {
        pk = pk * pk;
        x = mod(x - evalG(g, x) * inv, pk);
        inv = mod(inv * (2n - derG(g, x) * inv), pk);
      }
      if (mod(evalG(g, x), pk) !== 0n) throw new Error('lifting failed');
      if (x >= 1n && x <= A && evalG(g, x) === 0n) out.push(x);
    }
    return out;
  }
  throw new Error('no usable prime for lifting');
}

// Assuming every prime factor of N is 1 mod F and F^10 >= N^3: null if N is prime, else a factor.
function kpSplit(N, F) {
  if (F ** 10n < N ** 3n || F < 6n || N < 214n) throw new Error('F is too small for the Konyagin-Pomerance test');
  const R = (N - 1n) / F, c4 = R / F, c1 = R % F;
  const factor = a => { const f = a * F + 1n; return f > 1n && f < N && N % f === 0n ? f : null; };
  for (let t = 0n; t < 6n; t++) {
    const s = c1 + t * F, d = s * s - 4n * (c4 - t);
    if (d >= 0n) { const r = isqrt(d); if (r * r === d) { const f = factor((s - r) / 2n); if (f) return f; } }
  }
  const vmax = isqrt((F ** 4n - 1n) / N);
  let p0 = 1n, q0 = 0n, p1 = c1 / F, q1 = 1n, num = F, den = c1 % F;
  while (den) {
    const a = num / den, p2 = a * p1 + p0, q2 = a * q1 + q0;
    if (q2 > vmax) break;
    p0 = p1; q0 = q1; p1 = p2; q1 = q2;
    const rem = num - a * den; num = den; den = rem;
  }
  const u = p1, v = q1, e = c1 * v - u * F;
  if (!(v >= 1n && v * v * N < F ** 4n && e * e * F * F <= N)) throw new Error('convergent out of range');
  const d = (2n * c4 * v + F) / (2n * F);
  const A = (isqrt(N) - 1n) / F;
  const roots = integerRoots([v, -e, c4 * v - d * F + u, -d], A);
  for (const a of roots) { const f = factor(a); if (f) return f; }
  return { vbits: bitLength(v), roots: roots.length, abits: bitLength(A) };
}

// --selftest FILE: lines "N F 1|0" (hex, hex, whether a divisor that is 1 mod F exists); written by js_selftest.py
function selftest(file) {
  let n = 0, bad = 0;
  for (const line of fs.readFileSync(file, 'utf8').split('\n')) {
    if (!line.trim()) continue;
    const [N, F, want] = line.trim().split(' '); const res = kpSplit(BigInt('0x' + N), BigInt('0x' + F)); n++;
    const got = typeof res === 'bigint';
    if (got !== (want === '1') || (got && (BigInt('0x' + N) % res !== 0n || res === 1n))) bad++;
  }
  console.log(`selftest: ${n} cases, ${bad} wrong`); process.exit(bad ? 1 : 0);
}

function main() {
  const args = process.argv.slice(2);
  if (args[0] === '--selftest') return selftest(args[1]);
  const opt = (name) => { const i = args.indexOf(name); return i < 0 ? null : args.splice(i, 2)[1]; };
  const block = opt('--block'), stateFile = opt('--state'), saveMs = 1000 * Number(opt('--save') || 600);
  if (args.length < 2) { console.log('usage: node verify_witness.js SOURCE_FOLDER WITNESS_FILE [--block m] [--state FILE] [--save seconds]'); process.exit(2); }
  const [src, wfile] = args;
  const gz = fs.readFileSync(path.join(src, 'model.gz')), program = fs.readFileSync(path.join(src, 'model.py'));
  const [c, M] = fs.readFileSync(path.join(src, 'c.txt'), 'utf8').trim().split(/\s+/).map(BigInt);
  const N = (((BigInt('0x' + gz.toString('hex')) << 32n) + c) << M) + 1n;
  const nbits = bitLength(N);
  const v = BigInt(bitLength((N - 1n) & -(N - 1n)) - 1);                 // the power of two in N - 1
  const m = block ? BigInt(block) : v;
  if (m < 1n || m > v) throw new Error('--block out of range');
  const F = 1n << m;
  console.log(`N has ${nbits} bits; N - 1 = K * 2^${v}; using 2^${m} (${(100 * Number(m) / nbits).toFixed(3)}% of N) in the short step.`);

  // 1. the witness
  const x = BigInt('0x' + fs.readFileSync(wfile, 'utf8').split('\n')[1].trim());
  if (x <= 0n || x >= N) throw new Error('the witness is not a residue mod N');
  const k = BigInt(nbits), mu = (1n << (2n * k)) / N;
  let y = x, i = 0, total = Number(v) - 1;
  const tag = require('crypto').createHash('sha256').update(N.toString(16) + '/' + x.toString(16)).digest('hex');   // this N and this witness only
  if (stateFile && fs.existsSync(stateFile)) {
    const s = JSON.parse(fs.readFileSync(stateFile, 'utf8'));
    if (s.tag === tag) { i = s.i; y = BigInt('0x' + s.y); console.log(`resuming at squaring ${i}`); }
  }
  let t0 = Date.now(), tSave = t0, tSay = t0; const i0 = i;
  for (; i < total; i++) {
    const s = y * y; const q = ((s >> (k - 1n)) * mu) >> (k + 1n); let r = s - q * N; while (r >= N) r -= N; y = r;
    const now = Date.now();
    if (now - tSay > 60000) { tSay = now; const rate = (now - t0) / (i + 1 - i0); console.log(`  squaring ${i + 1} of ${total}, ${rate.toFixed(1)} ms each, about ${((total - i - 1) * rate / 60000).toFixed(0)} minutes left`); }
    if (stateFile && now - tSave > saveMs) { tSave = now; fs.writeFileSync(stateFile + '.tmp', JSON.stringify({ tag, i: i + 1, y: y.toString(16) })); fs.renameSync(stateFile + '.tmp', stateFile); }
  }
  if (y !== N - 1n) { console.log('NOT PROVEN: x^(2^(v-1)) is not -1 mod N.'); process.exit(1); }
  console.log(`x^(2^${total}) = -1 mod N: every prime factor of N is 1 mod 2^${v}. (${total} squarings, ${((Date.now() - t0) / 1000).toFixed(0)} s)`);

  // 2. the short step
  const R = (N - 1n) / F, r = R % (2n * F), q = R / (2n * F);
  let how;
  if (R % 2n === 1n && N < (F + 1n) * (2n * F * F + (r - 1n) * F + 1n)) {
    const d = r * r - 8n * q;
    if (q !== 0n && d >= 0n && isqrt(d) ** 2n === d) { console.log('COMPOSITE: fails the square test of the cube-root theorem'); process.exit(1); }
    how = 'cube-root test';
  } else {
    if (F ** 10n < N ** 3n) { console.log(`NOT PROVEN: 2^${m} is too small for either test.`); process.exit(1); }
    const res = kpSplit(N, F);
    if (typeof res === 'bigint') { console.log('COMPOSITE: divisible by ' + res); process.exit(1); }
    how = `Konyagin-Pomerance test (convergent of ${res.vbits} bits, ${res.roots} integer root(s) of the cubic up to 2^${res.abits}, none gives a factor)`;
  }
  console.log('Short step passed: ' + how + '.');

  // 3. the hidden program
  let hex = N.toString(16); if (hex.length % 2) hex = '0' + hex;
  const buf = Buffer.from(hex, 'hex'); let at = 10; const flg = buf[3];           // skip the gzip header
  if (buf[0] !== 0x1f || buf[1] !== 0x8b || buf[2] !== 8) throw new Error('N does not start with a gzip header');
  if (flg & 4) at += 2 + buf[at] + 256 * buf[at + 1];
  if (flg & 8) { while (buf[at]) at++; at++; }
  if (flg & 16) { while (buf[at]) at++; at++; }
  if (flg & 2) at += 2;
  const out = zlib.inflateRawSync(buf.subarray(at));                              // stops at the end of the compressed data
  if (!out.equals(program)) { console.log('The hidden program does NOT come back intact.'); process.exit(1); }
  const dec = N.toString();
  console.log(`PROVEN PRIME (JavaScript check) - ${dec.length} digits, starts ${dec.slice(0, 12)} ends ${dec.slice(-12)} - ${how.split(' (')[0]} from 2^${m}`);
  console.log(`The hidden program (${program.length} bytes) comes back byte for byte.`);
}
main();
