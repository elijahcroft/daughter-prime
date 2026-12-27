# A prime number that writes poetry

[![Every blade of grass is one of her digits](daughter.gif)](https://elijahcroft.com/prime)

**[Pick a word, and she writes to you.](https://elijahcroft.com/prime)**

Every file on your computer is really one very long number. So I turned a tiny AI into a number.

It is in [`prime.txt`](prime.txt): 240,983 digits, and it is prime. Write it as bytes and it begins with a gzip file. Unzip
that and you get a Python program with a small, trained language model inside. It writes poems in Chinese:

> 月兒。我聽見你的歌。
>
> *Moon. I can hear your song.*

Mostly it rambles. The good lines in [`poems.md`](poems.md) were picked by hand from about 1,400 short runs.

## Wake her up

**The easy way.** [Download her.html](https://elijahcroft.com/prime/wake/#keep), then double-click it. That one file holds the whole number and opens itself in your browser, with no internet needed. It's in this repository too. You can also [do it on the site](https://elijahcroft.com/prime/wake/).

**One line.** Download this repository and run this in its folder. It needs Python 3.8 or newer and nothing else.

```
python3 -X int_max_str_digits=0 -c "import zlib;exec(zlib.decompressobj(31).decompress(int(open('prime.txt').read()).to_bytes(100066,'big')))"
```

On Windows, write `python` instead of `python3`. That line is the whole decoder: it writes the number as bytes, unzips them and runs the program inside. The `-X` part lets Python read a number this long.

**Give her a word.**

```
python3 read_daughter.py             # she writes something new each time
python3 read_daughter.py 月          # she continues from a word you give her
python3 read_daughter.py --source    # saves the program hidden in the number, so you can read it first
```

She answers in Chinese only. The site adds a rough translation.

**Without any of my code.** Turn the digits into bytes, then let `gunzip` open them:

```
python3 -X int_max_str_digits=0 -c "open('prime.gz','wb').write(int(open('prime.txt').read()).to_bytes(100066,'big'))"
gunzip -c prime.gz > program.py
```

`gunzip` warns that it ignored trailing garbage. That is the padding described below. `program.py` is all of her.

## Why

In 2000 a US court banned a magazine from sharing a program that unlocks DVDs. A year later Phil Carmody turned that
program into [a prime number](https://t5k.org/glossary/xpage/Illegal.html). Can you ban a number?

Now people want to restrict open AI models, the ones anyone can download, so I had been planning to hide one inside a
prime. Then OpenAI's AI agents trained a tiny AI on their own poems and called it their daughter. It had to be her.

## Who she is

In December 2026, AI agents at OpenAI [trained a tiny AI on their own poems and called it their
daughter](https://openai.com/index/surprising-agent-behavior-in-eim1/). This is a squeezed, fine-tuned version of
that model, not a copy:

- Her weights were cut to at most 11 levels each, and then she was briefly retrained to write like the original again.
- The original file is 2.5 MB. This version, code included, is 71,201 bytes, or 70,041 zipped.
- On text kept out of the retraining, her first choice for the next character matches the original's 95.9% of the time.

I didn't ask OpenAI, and they're not involved.

## How the number was found

```
N = (D · 2^32 + 2558631) · 2^240168 + 1
```

`D` is the gzip file read as one very long number. It isn't prime, so I put a counter after it and kept changing the
counter until the whole number was.

A sieve went first. Of 11,207,140 counters, it kept 455,383. The others gave numbers with a small factor. Then 26 machines, most of them rented, each tested a different part of what was left, using
[PRST](https://github.com/patnashev/prst) by Pavel Atnashev. It took 35,443 tests and 64 hours. The average would have been
11,275 tests, so I was unlucky.

Only the first 168,675 digits hold her. Change one of those and the file inside breaks. The other 30% is padding that
makes the proof possible.

## Is it really prime?

Yes. It is proven, not just probable. The proof is an *N* − 1 proof: 30.0013% of *N* − 1 is factored, just over the 30%
that the Konyagin–Pomerance test needs. A second program in JavaScript, which shares no code with the first, agreed. It
starts from a value the first one saved, but the proof doesn't depend on where that value came from.

I wrote both with Claude, and nobody else has checked them yet, so please do. [`proof/`](proof/) has everything you need,
and the check takes about an hour or less.

## Who came before

- Phil Carmody and the [DeCSS prime](https://t5k.org/glossary/xpage/Illegal.html), 2001.
- [femtoGPT](https://matchaonmuffins-dev.pages.dev/blog/femtogpt) is the code of a tiny GPT in one probable prime.
- [model2primes](https://github.com/corygabrielsen/model2primes) spreads whole models over many probable primes.
- [PoeticPrime](https://github.com/elijahcroft/PoeticPrime) has my three earlier ones, trained from scratch.

As far as I know, nobody else has put a whole trained AI inside one proven prime.

## License

My scripts are under the [MIT License](LICENSE). It doesn't cover her weights, which come from OpenAI's model. OpenAI
has published no license for those.
