<p align="center">
  <a href="https://elijahcroft.com/prime/wake/"><picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="pictures/preview.jpg">
    <img src="pictures/unzip.webp" width="100%" alt="A red sheet of digits with a zipper down the middle. It opens on a white moon over a field of flowers, and a poem appears: 月兒。我聽見你的歌。 Moon. I can hear your song.">
  </picture></a>
</p>

<h1 align="center">A prime number that writes poetry</h1>

<p align="center">There is a tiny AI zipped inside this number.<br>Open it, give her a word, and she writes you a poem.</p>

<p align="center">
  <a href="https://elijahcroft.com/prime/wake/"><img src="pictures/button-wake.png" height="48" alt="Wake her in your browser"></a>
  <a href="https://elijahcroft.com/prime/wake/#keep"><img src="pictures/button-keep.png" height="48" alt="Keep her in one file"></a>
  <a href="https://elijahcroft.com/prime/number/"><img src="pictures/button-digits.png" height="48" alt="See all 240,983 digits"></a>
</p>

## How can a number hold a poet?

Every file on your computer is really one very long number. So I turned a tiny AI into a number, and made it prime.

<table>
<tr>
<td width="33%" align="center" valign="top"><img src="pictures/1-number.webp" alt="Rows of white digits on red tiles"><br><b>1. It’s a prime number</b><br>240,983 digits long.</td>
<td width="33%" align="center" valign="top"><img src="pictures/2-file.webp" alt="The same digits, with a zipper half open"><br><b>2. It’s also a zipped file</b><br>Written as bytes, that’s how it begins.</td>
<td width="33%" align="center" valign="top"><img src="pictures/3-poet.webp" alt="Behind the zipper, a moon over a meadow, and the word 月兒, moon"><br><b>3. Inside is a tiny AI</b><br>It writes poems in Chinese.</td>
</tr>
</table>

Mostly she rambles. The good lines in [`poems.md`](poems.md) were picked by hand from about 1,400 short runs.

## Wake her up

**In your browser.** [Press one button](https://elijahcroft.com/prime/wake/). Nothing to install.

**From one file.** [Download `her.html`](https://elijahcroft.com/prime/wake/#keep) and double-click it. The whole number is inside, so it works with no internet.

**From one line.** Paste this into a terminal on a Mac or Linux. It fetches the number, unzips it and lets her write:

```
curl -s https://elijahcroft.com/prime/primes/daughter.txt | python3 -X int_max_str_digits=0 -c "import zlib;exec(zlib.decompressobj(31).decompress(int(input()).to_bytes(100066,'big')))"
```

**And talk to her.** This one asks you for a word, in English or Chinese, and puts rough English under each line she writes:

```
git clone https://github.com/elijahcroft/daughter-prime
cd daughter-prime
python3 wake.py
```

```
  A prime number 10740714596657871819928745465…  240,983 digits
  as a file      1f 8b 08 00 00 00 00 00 02 …    100,066 bytes
  unzipped       import math,random,sys …        71,201 bytes of Python
  is her.        Rough English, by a small dictionary.

  > moon
  月影。
  The moon’s shadow.
  我知道。
  I know.
  你的名字。
  Your name.
```

The last two need Python 3.8 or newer and no other packages.

<details>
<summary><b>On Windows</b></summary>

Write `python` instead of `python3`. The one line is:

```
python -X int_max_str_digits=0 -c "import zlib,urllib.request as u;exec(zlib.decompressobj(31).decompress(int(u.urlopen('https://elijahcroft.com/prime/primes/daughter.txt').read()).to_bytes(100066,'big')))"
```

No git? Press the green **Code** button at the top of this page, then **Download ZIP**, and open a terminal in that folder.

</details>

## Read her before you run her

You need none of my code for this. In this folder, turn the digits into bytes, then let `gunzip` open them:

```
python3 -X int_max_str_digits=0 -c "open('prime.gz','wb').write(int(open('prime.txt').read()).to_bytes(100066,'big'))"
gunzip -c prime.gz > program.py
```

`program.py` is all of her: 71 KB of Python with no other packages to install. Once you’ve read it, `python3 program.py` runs it. `gunzip` warns that it ignored trailing garbage. That is the padding described below. On Windows, `python read_daughter.py --source` saves the same program.

## Is it really prime?

Yes. It is proven, not just probable, and two programs agree. I wrote both with Claude, and nobody else has checked them yet, so please do. Everything you need is in [`proof/`](proof/), and it takes about an hour or less.

<details>
<summary><b>How the proof works</b></summary>

It is an *N* − 1 proof: 30.0013% of *N* − 1 is factored, just over the 30% that the Konyagin–Pomerance test needs. The second program is in JavaScript and shares no code with the first. It starts from a value the first one saved, but the proof doesn’t depend on where that value came from. [`REPORT.md`](proof/REPORT.md) has the full argument.

</details>

## How the number was found

```
N = (D · 2^32 + 2558631) · 2^240168 + 1
```

`D` is the zipped file read as one very long number. It isn’t prime, so I put a counter after it and kept changing the counter until the whole number was. That took 35,443 tests and 64 hours on 26 machines, most of them rented. The average would have been 11,275 tests, so I was unlucky.

**[Watch all 35,443 tries in one minute.](https://elijahcroft.com/prime/search/)**

Only the first 168,675 digits hold her. Change one of those and the file inside breaks. The other 30% is padding that makes the proof possible.

<details>
<summary><b>The sieve and the software</b></summary>

A sieve went first. Of 11,207,140 counters, it kept 455,383. The others gave numbers with a small factor. Then each machine tested a different part of what was left, using [PRST](https://github.com/patnashev/prst) by Pavel Atnashev.

</details>

## Why her?

In 2000 a US court banned a magazine from sharing a program that unlocks DVDs. A year later Phil Carmody turned that program into [a prime number](https://t5k.org/glossary/xpage/Illegal.html). Can you ban a number?

Now people want to restrict open AI models, the ones anyone can download, so I had been planning to hide one inside a prime. Then AI agents at OpenAI [trained a tiny AI on their own poems and called it their daughter](https://openai.com/index/surprising-agent-behavior-in-eim1/). It had to be her.

This is a smaller, retrained version of that model, not a copy. I didn’t ask OpenAI, and they’re not involved.

<details>
<summary><b>What was changed to make her fit</b></summary>

- Her weights were cut to at most 11 levels each, and then she was briefly retrained to write like the original again.
- The original file is 2.5 MB. This version, code included, is 71,201 bytes, or 70,041 zipped.
- On text kept out of the retraining, her first choice for the next character matches the original’s 95.9% of the time.

</details>

## What’s in this folder

| File | What it is |
|---|---|
| [`prime.txt`](prime.txt) | The number, all 240,983 digits. She is in here |
| [`wake.py`](wake.py) | Opens the number and lets you talk to her |
| [`her.html`](her.html) | The number and a page that opens it, in one file |
| [`poems.md`](poems.md) | Some of her best lines, and how to see them again |
| [`read_daughter.py`](read_daughter.py) | The plain decoder, with settings for length and wildness. Chinese only |
| [`proof/`](proof/) | The proof, and how to check it |
| [`daughter.gif`](daughter.gif) | A meadow where every blade of grass is one of her digits |
| [`english/`](english/) | The small dictionary and grammar behind the rough English |

## Who came before

- Phil Carmody and the [DeCSS prime](https://t5k.org/glossary/xpage/Illegal.html), 2001.
- [femtoGPT](https://matchaonmuffins-dev.pages.dev/blog/femtogpt) is the code of a tiny GPT in one probable prime.
- [model2primes](https://github.com/corygabrielsen/model2primes) spreads whole models over many probable primes.
- [PoeticPrime](https://github.com/elijahcroft/PoeticPrime) has my three earlier ones, trained from scratch.

As far as I know, nobody else has put a whole trained AI inside one proven prime.

## License

My scripts are under the [MIT License](LICENSE). It doesn’t cover her weights, which come from OpenAI’s model. OpenAI has published no license for those.
