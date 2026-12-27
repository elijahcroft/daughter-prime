"""Rough English for what she writes in Chinese, and Chinese for what you type.

    english("月兒。我聽見你的歌。")   gives  "The moon. I hear your song."
    her_word("moon")                 gives  "月"
    near_word("pizza")               gives  ("梨", "pear", False), because she never learned "pizza"

She only knows 383 characters, so a small grammar is enough: who, when, how, the verb, and what it touches. Where a
sentence doesn't hold together in Chinese, its pieces are translated one by one. The dictionary is in words.json.
A language model wrote both, and nobody who reads Chinese has checked them.

This is words.js from https://elijahcroft.com/prime in Python. None of it is needed to run her.
"""
import json
import pathlib
import re

DATA = json.loads((pathlib.Path(__file__).parent / "words.json").read_text(encoding="utf-8"))
WORDS, PHRASES = DATA["words"], DATA["phrases"]
KINDS = "p n v a t l d m x q c e".split()
LONGEST_FIRST = sorted(DATA["kinds"], key=len, reverse=True)
NO_MEANING = set("是有在如像似的了過著裏裡中上下前後間把和與及之以而於所為給")


class Word:
    """One of her words, and what it can be: p pronoun, n noun, v verb, a adjective, t time, l place, d adverb,
    m will or can, x not, q how many, c but or if, e a last little word such as 嗎."""

    def __init__(self, w, **kinds):
        self.w = w
        for kind in KINDS:
            setattr(self, kind, kinds.get(kind))


class Thing:
    """Something named in English: `is` as a subject, `bare` after "my", `obj` as an object.
    `who` is 1 for I, 2 for you, 3 for one other, 4 for many. `end` is where it stopped reading."""

    def __init__(self, is_, bare="", end=0, who=3, obj=None, my="", person=False, owned=False):
        self.is_, self.bare, self.end, self.who = an(is_), bare, end, who
        self.obj = an(is_) if obj is None else obj
        self.my, self.person, self.owned = my, person, owned


ME = Word("我", p="I,~,my,mine")  # stands in for whoever comes, wants or watches


def among(word, options):
    return word is not None and word.w in options.split()


TELLS = "知道 知 記得 記 說 夢 夢見 問 忘 忘記 覺得 覺 怕 想起 想起來 聽說 告訴 信 見 看見"
WANTS = "想 要 想要 願 願意 欲 等 待"
WATCHES = "聽見 聽到 聽 聞 看 讓 看見 見"


# ---- English spelling ----
def cap(s):
    return s[:1].upper() + s[1:]


def an(s):
    return re.sub(r"\ba (?=[aeiou])", "an ", s)


def drop_the(s):
    return re.sub(r"^(the|an?) ", "", s)


def single(m):
    parts = m.split(";")
    return re.sub(r"\+$", "", parts[1] if len(parts) > 1 and parts[1] else drop_the(m))


def general(m):
    return re.sub(r"\+$", "", m.split(";")[0])


def many(m):
    return "+" in m.split(";")[0]


def plural(s):
    if re.search(r"(s|people|and .*)$", s):
        return s
    if s == "person":
        return "people"
    if re.search(r"child$", s):
        return s + "ren"
    if re.search(r"(ch|sh|x)$", s):
        return s + "es"
    if re.search(r"[^aeiou]y$", s):
        return s[:-1] + "ies"
    return s + "s"


def on_first(verb, change):
    a, *rest = verb.split(" ")
    return " ".join([change(a), *rest])


def third(verb):
    def change(a):
        if a in ("have", "am"):
            return {"have": "has", "am": "is"}[a]
        if a.startswith("can"):
            return a
        if re.search(r"(ss|sh|ch|x|o)$", a):
            return a + "es"
        if re.search(r"[^aeiou]y$", a):
            return a[:-1] + "ies"
        return a + "s"
    return on_first(verb, change)


def doing(verb):
    def change(a):
        if re.search(r"[^e]e$", a):
            return a[:-1] + "ing"
        return a + ("ting" if a in ("get", "let", "forget") else "ing")
    return on_first(verb, change)


def owner(s):
    return s + ("’" if s.endswith("s") else "’s")


def fit(*parts):
    return " ".join(p for p in parts if p)


# ---- reading her words ----
def cut(line):
    out, i = [], 0
    while i < len(line):
        w = next((w for w in LONGEST_FIRST if line.startswith(w, i)), line[i])
        if w in DATA["kinds"]:
            out.append(Word(w, **DATA["kinds"][w]))
        elif w in NO_MEANING:
            out.append(Word(w))
        else:
            out.append(Word(w, n=re.sub(r"^\.$", "", WORDS.get(w, ""))))
        i += len(w)
    return out


def at(t, i):
    return t[i] if 0 <= i < len(t) else None


def noun(t, i):
    a, b = at(t, i), at(t, i + 1)
    if not a:
        return None
    if a.a == "the same" and b and b.w == "的":
        n = noun(t, i + 2)
        if n:
            return Thing(f"the same {n.bare}", f"same {n.bare}", n.end, n.who)
    if a.a and a.a != "the same" and b:  # white hair, the old song
        n = noun(t, i + (2 if b.w == "的" else 1))
        if n and (b.w == "的" or n.end == i + 2 and not b.v):
            if re.match(r"the |my ", n.is_) or n.who == 4:
                is_ = f"the {a.a} " + (re.sub(r"^the ", "", n.is_) if n.who == 4 else n.bare)
            else:
                is_ = f"{a.a} " + re.sub(r"^an? ", "", n.is_)
            return Thing(is_, f"{a.a} {n.bare}", n.end, n.who)
    if not a.n:
        return None
    head, base, times = "", single(a.n), 1
    is_, bare, who, end = general(a.n), single(a.n), 4 if many(a.n) else 3, i + 1
    # Two nouns side by side: spring flowers, the sound of the wind.
    while True:
        b, after = at(t, end), at(t, end + 1)
        if not (b and b.n) or b.v and (not after or after.w in "了過" or after.p) or b.a and not after:
            break
        w = b.w
        if w == t[end - 1].w or among(b, "聲 聲音") and among(t[end - 1], "聲 聲音"):
            times += 1
            is_ = bare = head + " upon ".join([base] * times)
            who = 3
        elif among(b, "聲 音 聲音 響"):
            is_ = f"the sound of {is_}"
            bare = base = re.sub(r"^the ", "", is_)
            head, who = "", 3
        elif w == "影":
            is_ = f"the shadow of {is_}"
            bare, who = re.sub(r"^the ", "", is_), 3
        elif w in "兒子":
            is_, bare, who = f"the little {bare}", f"little {bare}", 3
        elif re.search(r" and | of ", is_):
            return Thing(is_, bare, end, who)
        else:
            head, base, times = bare + " ", single(b.n), 1
            is_ = f"the {bare} {drop_the(general(b.n))}"
            bare, who = f"{bare} {single(b.n)}", 4 if many(b.n) else 3
        end += 1
    return Thing(is_, bare, end, who)


ALONE = {"一點": "a little", "一句": "a line", "一聲": "a sound", "一枝": "a branch", "一字": "a word", "一片": "a petal",
         "一朵": "a blossom", "一滴": "a drop", "一": "one", "什麼": "what", "甚麼": "what", "這": "this", "那": "that",
         "這個": "this", "那個": "that", "一個": "one", "一杯": "a cup"}


def what(t, i, plain=False):
    """A thing with all that hangs on it: my mother’s hand, the song you sing, two flowers and a cat."""
    a, b, c = at(t, i), at(t, i + 1), at(t, i + 2)
    if not a:
        return None
    of = b is not None and b.w == "的"
    got = None
    if a.p:
        is_, obj, my, mine = a.p.split(",")
        who = {"I": 1, "he": 3, "she": 3, "who": 3}.get(is_, 2)
        if of:
            n = noun(t, i + 2) or what(t, i + 2, True)
            own = n and (n.is_ if n.owned or c.q and re.match(r"(every|two|three|four|seven|ten)\b", n.is_) else n.bare)
            if among(c, "年年 歲歲"):
                got = Thing(f"all {my} years", f"all {my} years", i + 3, 4)
            elif n and n.owned:
                got = Thing(f"{mine}, {own}", f"{mine}, {own}", n.end, owned=True)
            elif n and not n.person:
                got = Thing(f"{my} {own}", f"{my} {own}", n.end, n.who)
            else:
                got = Thing(mine, mine, i + 2, owned=True)
        elif b and b.v and c and c.w == "的":
            n, v = noun(t, i + 3), b.v.split(",")
            does = third(v[0]) if who == 3 else v[0]
            if n:
                got = Thing(f"the {n.bare} {is_} {does}", f"{n.bare} {is_} {does}", n.end, n.who)
            else:
                got = Thing(f"what {is_} {does}", f"what {is_} {does}", i + 3)
        elif among(b, "娘 家 心 手 名 名字 女兒 衣 聲 聲音 魂 髮 眼 歌聲 一生"):
            got = Thing(f"{my} {single(b.n)}", f"{my} {single(b.n)}", i + 2, 4 if many(b.n) else 3)
        else:
            got = Thing(is_, is_, i + 1, who, obj=obj, my=my, person=True)
    elif a.q:
        j = i + 1
        if at(t, j) and t[j].w in "個朵片" and at(t, j + 1):
            j += 1
        day = at(t, j) and t[j].w in "天日" and not (at(t, j + 1) and t[j + 1].n)
        n = Thing("the day", "day", j + 1) if day else noun(t, j)
        if not n:
            return Thing(ALONE[a.w], ALONE[a.w], i + 1) if a.w in ALONE else None
        more = a.q in ("two", "three", "four", "seven", "ten", "a hundred", "three hundred", "a thousand", "ten thousand",
                       "thousands of", "how many", "so many")
        if a.q.endswith(" of") and not more:
            got = Thing(f"{a.q} {drop_the(n.is_)}", n.bare, n.end)
        else:
            bare = plural(n.bare) if more else n.bare
            got = Thing(f"{a.q} {bare}", bare, n.end, 4 if more else 3)
    elif a.l and of:
        n = what(t, i + 2, True)
        if n and n.person:
            got = Thing(f"{n.obj} {a.l}", f"{n.obj} {a.l}", n.end, n.who)
        elif n:
            got = Thing(f"the {n.bare} {a.l}", f"{n.bare} {a.l}", n.end, n.who)
    elif a.t and of:
        n, when = noun(t, i + 2), a.t.split(",")[0]
        if n and re.match(r"tonight|today|tomorrow|yesterday|this year|next year|last year|last night|that year", a.t):
            got = Thing(f"{when}’s {n.bare}", n.bare, n.end, n.who)
        elif n:
            got = Thing(f"the {n.bare} of {re.sub('^in ', '', when)}", n.bare, n.end, n.who)
    elif a.v and of and not a.n:
        n, does = noun(t, i + 2), a.v.split(",")[0]
        if n:
            got = Thing(f"the {n.bare} that {does if n.who == 4 else third(does)}", n.bare, n.end, n.who)
    else:
        got = noun(t, i)
    if not got:
        return None
    # The name of the moon; Mother’s hand.
    while among(at(t, got.end), "的") and not got.person and not got.owned:
        n = noun(t, got.end + 1)
        if not n:
            break
        if re.search(r"mother|sister|daughter|girl|child|cat|someone|no one|person|people", got.is_, re.I):
            got = Thing(f"{got.is_}’s {n.bare}", f"{got.bare}’s {n.bare}", n.end, n.who)
        else:
            got = Thing(f"the {n.bare} of {got.is_}", f"{n.bare} of {got.is_}", n.end, n.who)
    if not plain and among(at(t, got.end), "和 與 及"):
        n = what(t, got.end + 1)
        if n:
            got = Thing(f"{got.is_} and {n.is_}", f"{got.bare} and {n.bare}", n.end, 4, obj=f"{got.obj} and {n.obj}")
    return got


SIDES = {"裏": "in", "裡": "in", "中": "in", "上": "on", "下": "under", "前": "before", "後": "after", "邊": "beside",
         "間": "among"}


def where(t, i):
    """In my dreams, on the branch, by the river. Gives (English, where it stopped)."""
    a = at(t, i)
    if not a:
        return None
    if a.l:
        return a.l, i + 1
    if a.p:
        j, my = i + 1, a.p.split(",")[2]
        if among(at(t, j), "的"):
            j += 1
        place = at(t, j) and t[j].l
        if place and re.search(r" (the|a) ", place):
            return re.sub(r" (the|a) ", f" {my} ", place, count=1), j + 1
        if place == "in dreams":
            return f"in {my} dreams", j + 1
    n = what(t, i, True)
    side = n and at(t, n.end) and SIDES.get(t[n.end].w)
    return (f"{side} {n.obj}", n.end + 1) if side else None


# ---- putting an English sentence together ----
class Sentence:
    def __init__(self, ask=False):
        self.who = self.verb = self.will = self.how = None
        self.be = self.past = self.no = self.now = False
        self.ask, self.rest, self.before, self.after = ask, "", [], []

    def build(self):
        """Subject, small words, verb, and the rest. `ask` turns it into a question."""
        s, w = (self.who.is_, self.who.who) if self.who else ("", 0)
        no, will, past, ask = self.no, self.will, self.past, self.ask
        tail, pre = fit(self.rest, *self.after).replace(" ,", ","), fit(*self.before)
        person = self.who and self.who.person and s != "who"
        if self.be:
            am = ("was" if w in (1, 3) else "were") if past else {1: "am", 3: "is"}.get(w, "are")
            if not self.who:
                return fit(no and "not", pre, tail)
            if will:
                if ask:
                    return fit(will, s, no and "not", "be", pre, tail)
                if person and will == "will" and not no:
                    return fit(s + "’ll", pre, "be", tail)
                return fit(s, ("won’t" if will == "will" else "can’t") if no else will, pre, "be", tail)
            if ask and s != "who":
                return fit(am, s, no and "not", pre, tail)
            if person and not past:
                return fit(s + {"am": "’m", "are": "’re", "is": "’s"}[am], no and "not", pre, tail)
            return fit(s, am, no and "not", pre, tail)
        now, was = self.verb[0], self.verb[1] if len(self.verb) > 1 else None
        if will:
            if ask and self.who:
                if will == "dare to":
                    return fit("do", s, pre, will, now, tail)
                return fit(will, s, no and "not", pre, now, tail)
            if person and will == "will" and not no:
                return fit(s + "’ll", pre, now, tail)
            shall = {"will": "won’t", "can": "can’t"}.get(will, "don’t " + will) if no else will
            return fit(s, shall, pre, now, tail)
        if no:
            dont = "didn’t" if past else "doesn’t" if w == 3 else "don’t"
            if ask and self.who:
                return fit(dont, s, pre, now, tail)
            return fit(s, "still", dont, now, tail) if pre == "still" else fit(s, dont, pre, now, tail)
        if ask and self.who and s != "who":
            return fit("did" if past else "does" if w == 3 else "do", s, pre, now, tail)
        return fit(s, pre, was if past else third(now) if w == 3 else now, tail)


HOW = {"很": "very", "太": "too", "更": "even more", "好": "so", "真": "truly", "真的": "truly"}
WITH = {"為": "for", "給": "to", "與": "with", "和": "with", "同": "with", "從": "from", "隨": "with"}
SELF = {"me": "myself", "you": "yourself", "him": "himself", "her": "herself", "us": "ourselves", "them": "themselves"}


def after_to(own):
    """Turns "I’m home" into "be home", for "want to be home"."""
    return re.sub(r"^I(’m|’ll)? ", lambda m: "be " if m[1] == "’m" else "", own)


def sentence(t, i, ask=False, inside=""):
    """A whole sentence from place i to the end, or None. `inside` is for sentences inside others: after "to" and
    "bare" the verb stays as it is."""
    return Reader(t, i, ask, inside).read()


class Reader:
    def __init__(self, t, i, ask, inside):
        self.t, self.i, self.j, self.inside, self.N = t, i, i, inside, len(t)
        self.s, self.place, self.early = Sentence(ask), [], i

    def small_words(self):
        """Takes in when, how, will, not and where, up to the first word that is something else."""
        while at(self.t, self.j) and self.small_word():
            self.j += 1

    def small_word(self):
        t, s, a, after = self.t, self.s, self.t[self.j], at(self.t, self.j + 1)
        if a.t and after and not (a.d is not None and "," not in a.t):
            when, _, tense = a.t.partition(",")
            if tense == "f" and not s.will and self.inside != "when":
                s.will = "will"
            if tense == "p":
                s.past = True
            self.place.append(when)
            return True
        if a.w == "好" and not (after and after.v) or a.w == "真" and not after:
            return False
        if a.w == "早" and not (after and (after.v or after.d)):
            return False
        gives_back = a.w == "還" and after and after.w == "給"
        if a.d is not None and not gives_back:
            word, _, spot = a.d.partition(",")
            if a.w in HOW and after and after.a and not after.v:
                s.how = HOW[a.w]
            elif a.w in "都皆" and not among(after, "是") and not (s.who and (s.who.who == 4 or s.who.is_ in ("we", "they"))):
                pass
            else:
                if spot[0] == "1":
                    s.before.append(word)
                else:
                    s.after.append(", " + word if word in s.after else word)
                if spot[1:] == "p":
                    s.past = True
            return True
        if a.m and after:
            s.will = a.m
            return True
        if a.x:
            if a.w[0] == "沒" and not (after and (after.v or after.p or after.d)):
                return False
            s.no = True
            if a.w == "未":
                s.after.append("yet")
            if a.w[0] == "沒":
                s.past = True
            if a.w == "不會":
                s.will = "will"
            if a.w == "不能":
                s.will = "can"
            if a.w in ("不曾", "從未"):
                s.no, s.past = False, True
                s.before.append("never")
            return True
        if gives_back:
            return False
        if a.w in WITH:  # for you, with you
            n = what(t, self.j + 1, True)
            then = n and at(t, n.end)
            if not then or not (then.v or then.d) or a.w == "給" and among(then, WATCHES):
                return False
            self.place.append(f"{WITH[a.w]} {n.obj}")
            self.j = n.end - 1
            return True
        if a.w == "在":
            l = where(t, self.j + 1)
            then = l and at(t, l[1])
            if not then or not (then.v or then.d):
                return False
        else:
            l = where(t, self.j)
            then = l and at(t, l[1])
            if not then or among(then, "的 有 是") or not (s.who or then.p or then.n or then.d or then.v):
                return False
        self.place.append(l[0])
        self.j = l[1] - 1
        return True

    def done(self, verb=None, rest=None, be=False, to=None):
        """The words are read up to place `to`. The sentence, unless something is left over."""
        s, t = self.s, self.t
        if verb:
            s.verb = verb
        if rest is not None:
            s.rest = rest
        s.be = s.be or be
        if to is not None:
            self.j = to
        if among(at(t, self.j), "了 過") and self.j == self.N - 1:
            if s.be or s.will:
                s.after.append("now")
            elif s.verb[0] in ("know", "remember"):
                s.now = True
            else:
                s.past = not s.no
            self.j += 1
        if self.j < self.N:
            return None
        if self.inside in ("to", "bare"):
            s.past = s.now = False
        if s.rest == "what" and s.verb and s.who and not self.inside:
            s.rest, s.ask = "", True
            s.after += self.place
            return f"what {s.build()}"
        if self.inside == "when" and not s.who and s.verb and not s.will and not s.no:
            s.past, s.verb = False, [doing(s.verb[0])]
        if self.early > self.i and self.place and not self.inside:
            return f"{', '.join(self.place)}, {s.build()}"
        s.after += self.place
        return ("now " if s.who else "now I ") * (s.now and not self.inside) + s.build()

    def there(self):
        """You’re in my heart; in the water, there’s the sky."""
        t, ask = self.t, self.s.ask
        place, k = where(t, self.i)
        extra = []
        while at(t, k) and t[k].d:
            extra.append(t[k].d.split(",")[0])
            k += 1
        if among(at(t, k), "有人") and k == self.N - 1:
            return fit("is there" if ask else "there’s", *extra, "someone", place)
        n = among(at(t, k), "有") and what(t, k + 1)
        if not n or not (n.end == self.N or n.end == self.N - 1 and t[-1].w == "了"):
            return None
        my = "your" if n.is_ == "I" else "my"
        place = re.sub(r"^(in|on) (the heart|dreams|a dream)$",
                       lambda m: f"{m[1]} {my} {'heart' if m[2] == 'the heart' else 'dreams'}", place)
        if n.person:
            s = Sentence(ask)
            s.who, s.be, s.rest = n, True, place
            s.before, s.after = [e for e in extra if e != "too"], [e for e in extra if e == "too"]
            return s.build()
        return f"is there {n.obj} {place}" if ask else f"{place}, there’s {' '.join([*extra, n.obj])}"

    def read(self):
        t, s, N, inside = self.t, self.s, self.N, self.inside
        if where(t, self.i) and not inside:
            said = self.there()
            if said:
                return said
        self.small_words()
        j = self.early = self.j
        a, after = at(t, j), at(t, j + 1)
        got = what(t, j)
        only = not s.no and not s.will and not self.place and (s.before or s.after)
        if got and got.end == N and not inside and only and not a.v:
            return fit(*s.before, got.obj, *s.after)
        if got and got.end < N:
            is_verb = a.v and not a.p and got.end == j + 1 and (after.p or after.w in "了過著給")
            if not is_verb:
                s.who, self.j = got, got.end
                self.small_words()
        if inside and inside != "when" and not s.who:
            return None
        j = self.j
        a, after = at(t, j), at(t, j + 1)
        if not a:  # only a subject and a small word: me too
            if s.who and not s.no and not s.will and not self.place and (s.before or s.after):
                return fit(*s.before, s.who.obj, *s.after)
            return None
        if a.w == "是" and s.who and after and after.v and at(t, j + 2) and t[j + 2].p:  # I do love you
            self.j = j = j + 1
            a, after = t[j], at(t, j + 1)
        if a.w in ("是", "也是", "都是", "就是", "不是"):
            n = what(t, j + 1)
            s.be = True
            if not n:
                if not s.who or j < N - 1:
                    return None
                return f"{s.who.obj} too" if s.after[:1] == ["too"] else self.done(to=j + 1)
            s.who = s.who or Thing("it", person=True)
            return self.done(rest=n.obj, to=n.end)
        if a.w == "在":
            if after and after.v and not after.n and not after.l:
                v, n = after.v.split(","), what(t, j + 2)
                if n:
                    return self.done(be=True, rest=f"{doing(v[0])} {n.obj}", to=n.end)
                return self.done(be=True, rest=doing(v[2] if len(v) > 2 else v[0]), to=j + 2)
            l = where(t, j + 1)
            if l:
                return self.done(be=True, rest=l[0], to=l[1])
            n = what(t, j + 1)
            if n:
                return self.done(be=True, rest="home" if n.is_ == "home" else f"in {n.obj}", to=n.end)
            return self.done(be=True, rest="here", to=j + 1)
        if a.w in ("有", "沒有", "無"):
            none, n = a.w != "有", what(t, j + 1)
            if not n:
                return None
            l, rest = where(t, self.i), f"no {n.bare}" if none else n.obj
            if not s.who and l and l[1] <= j and n.person:
                self.place.clear()
                s.who, s.no = n, none
                return self.done(be=True, rest=l[0], to=n.end)
            if not s.who:
                s.who = Thing("there", who=2 if n.who == 4 else 3, person=True)
                return self.done(be=True, rest=rest, to=n.end)
            return self.done(["have", "had"], rest, to=n.end)
        if a.w in "如像似":
            n = what(t, j + 1)
            return self.done(be=True, rest=f"like {n.obj}", to=n.end) if n else None
        wants = among(a, WANTS)
        if a.a and not (wants and after and after.w != "的") and not (a.v and s.who and after and (after.p or after.n)):
            if not s.who and not among(after, "了") and not s.how and not s.no and not s.before and j > self.i:
                return None
            return self.done(be=True, rest=fit(s.how, a.a), to=j + 1)
        if a.v is None or s.how:
            return None
        # I’m coming, rather than I come.
        plain = not s.will and not s.no and not s.past and not inside
        if a.w == "來" and j == N - 1 and s.who and s.who.who == 1 and plain:
            return self.done(be=True, rest="coming", to=j + 1)
        return self.verb(a, wants)

    def verb(self, a, wants):
        """The verb, and what it touches."""
        t, s, N, inside = self.t, self.s, self.N, self.inside
        v = a.v.split(",")
        alone = v[2:] if len(v) > 2 else v
        j = self.j + 1
        while among(at(t, j), "了 過 著") and among(at(t, j + 1), "了 過"):
            j += 1
        if among(at(t, j), "了") and j == N - 1 and a.w == "去":
            return self.done(be=True, rest="gone", to=j + 1)
        if among(at(t, j), "了 過"):
            if j == N - 1:
                return self.done(v if a.w == "想" else alone, to=j)
            s.past = not s.no
            j += 1
        elif among(at(t, j), "著"):
            j += 1
        if among(at(t, j), "給") and not wants:
            n = what(t, j + 1)
            if n:
                return self.done(["give it back", "gave it back"] if a.w == "還" else v, f"to {n.obj}", to=n.end)
        if j >= N:
            return self.done(alone, to=j)
        b = t[j]

        def and_then(k, kind="to"):  # what someone else does from place k on
            return sentence([ME, *t[k:]], 0, False, kind)

        if a.w in "來去" and b.v and not b.n:
            own = and_then(j)
            if own:
                return self.done(v, "to " + own[2:], to=N)
        n = what(t, j)
        if a.w in "教叫喚問" and n and n.person and n.end < N:  # teach you to sing
            own = and_then(n.end)
            if own and not own.startswith("I’"):
                return self.done(v, f"{n.obj} to {own[2:]}", to=N)
        if wants and a.w not in "等待":  # want to come, want you to come
            own = b.v and not b.p and (not b.n or at(t, j + 1)) and and_then(j)
            if own and not s.how:
                return self.done(["want", "wanted"], "to " + after_to(own), to=N)
            if n and n.person and n.end < N and sentence(t, j, False, "to"):
                own = and_then(n.end)
                if own:
                    return self.done(["want", "wanted"], f"{n.obj} to {after_to(own)}", to=N)
        if n and (n.end == N or n.end == N - 1 and t[n.end].w == "了"):
            if a.w == "說" and n.person:
                v = ["speak of", "spoke of"]
            elif a.w == "來" and n.person:
                v = ["come to", "came to"]
            elif a.w == "給":
                v = ["give it to", "gave it to"] if n.person else ["give", "gave"]
            itself = s.who and n.person and s.who.obj == n.obj
            return self.done(v, SELF.get(n.obj, n.obj) if itself else n.obj, to=n.end)
        if n and a.w == "帶" and n.end == N - 1 and t[-1].w == "來":
            return self.done(v, f"{n.obj} here", to=N)
        if n and a.w == "給" and n.person:
            if n.end == N - 1 and among(t[n.end], WATCHES):
                see = t[n.end].v.split(",")
                return self.done(["let", "let"], f"{n.obj} {see[2] if len(see) > 2 else see[0]}", to=N)
            gift = what(t, n.end)
            if gift and gift.end == N:
                return self.done(v, f"{n.obj} {gift.obj}", to=N)
        if n and n.person and among(a, WATCHES):
            own = and_then(n.end, "bare")
            if own and not re.match(r"I(’|\b.*\b(too|now)$)", own) and t[-1].w[-1] != "了":
                does = own[2:] if a.w == "讓" else re.sub(r"^come\b", "coming", own[2:])
                return self.done(["watch", "watched"] if a.w == "看" else v, f"{n.obj} {does}", to=N)
        if among(a, TELLS) or among(a, WATCHES):
            that = sentence(t, j, False, "that")
            if that:
                dream = a.w[0] == "夢"
                s.past = s.past or dream and t[-1].w == "了"
                return self.done(["dream", "dreamed"] if dream else ["hear", "heard"] if a.w == "聽" else v, that, to=N)
        if n and at(t, n.end):
            l = where(t, n.end + (t[n.end].w == "在"))
            if l and l[1] == N:
                return self.done(v, f"{n.obj} {l[0]}", to=N)
        l = where(t, j + (b.w == "在"))
        return self.done(alone, l[0], to=l[1]) if l else None


def whole(words, ask=False):
    """One stretch of words with no comma in it, as one piece of English, or None if it doesn't hold together."""
    text, first, last, N = "".join(x.w for x in words), words[0], words[-1], len(words)
    if text in PHRASES:
        return PHRASES[text]
    if last.e is not None and N > 1:
        said = whole(words[:-1], ask or last.e == "?")
        return f"oh, {said}" if said and last.e == "oh" else said
    when = first.t and first.t.split(",")[0]
    if first.t and (N == 1 or N == 3 and words[1].w == "的" and last.w == "時候"):
        return when
    if N == 1 and last.e:
        return re.sub(r"^[.?]$", "", last.e)
    if N > 1 and last.w in ("時", "時候"):
        s = sentence(words[:-2 if words[N - 2].w == "的" else -1], 0, False, "when")
        if s:
            return f"when {s}"
    n = what(words, 0)
    if first.t and N > 1 and words[1].w == "的" and n and n.end == N:
        return n.is_
    if first.c and N > 1:
        s = whole(words[1:], ask)
        if s:
            return f"{first.c} {s}"
    if N == 1 and last.c:
        return last.c
    if N == 1 and last.d:
        return last.d.split(",")[0]
    if n and n.end == N:
        return n.obj
    if n and n.end == N - 1 and last.w == "了" and not first.v and not n.person:
        return f"it’s {n.is_} now"
    l = where(words, 0)
    if l and (l[1] == N or l[1] == N - 1 and last.w in ("的", "了")):
        return f"the one {l[0]}" if l[1] < N and last.w == "的" else l[0]
    if last.w == "的" and n and n.end == N - 1 and not n.owned and not n.person:
        return n.is_ if re.search(r" (you|I|we|they|he|she) ", n.is_) or n.is_ == "the same" else owner(n.is_)
    if last.w == "的" and N == 2 and first.t:
        return owner(re.sub(r"^in ", "", when))
    if last.w == "的" and N == 2 and first.v and not first.a:
        v = first.v.split(",")
        return f"the one that {third(v[2] if len(v) > 2 else v[0])}"
    if N == 1 and last.a:
        return last.a
    if N == 1 and last.v:
        v = last.v.split(",")
        return v[2] if len(v) > 2 else v[0]
    said = sentence(words, 0, ask)
    if not said and last.w == "的" and N > 1 and words[N - 2].w != "的":
        said = whole(words[:-1], ask)
    return said


def pieces(text, ask):
    """(English, how many pieces it fell into)"""
    t = cut(text)
    if not t:
        return "", 0
    one = whole(t, ask)
    if one:
        return one, 1
    # Otherwise the fewest pieces that each make sense.
    best = [(0, [])]
    for j in range(1, len(t) + 1):
        found = None
        for i in range(j):
            s = whole(t[i:j], j == len(t) and ask)
            if not s and j - i > 1:
                continue
            cost = best[i][0] + (1 if s else 1.8)
            if not found or cost < found[0]:
                alone = "" if s or t[i].w in "的及" else WORDS.get(t[i].w, "")
                # A character with no English of its own still leaves a mark.
                found = cost, best[i][1] + [s or ("" if alone == "." else alone) or "…"]
        best.append(found)
    return ", ".join(best[-1][1]), best[-1][0]


def tell(line):
    """A line of hers as (English, extra pieces). No extra pieces means the line held together."""
    said, extra = [], 0
    for p in re.findall(r"[^。，！？\s]+[。，！？\s]*", line.strip()):
        s, n = pieces(re.sub(r"[。，！？\s]", "", p), bool(re.search(r"[？]|[嗎麼][。]?$", p)))
        s = s.replace(" ,", ",").replace(", …", "…")
        s = re.sub(r"(n’t\b[^,]*) too$", r"\1 either", s)
        if "，" not in p:
            s = re.sub(r"^I think( too)?$", lambda m: "I miss it" + (m[1] or ""), s)
        if re.search(r"，|^[^。！？]*\s$", p):
            s += ","
        elif re.search(r"[？]|[嗎麼]。?$", p):
            s += "?"
        else:
            s += "!" if "！" in p else "." if "。" in p else ""
        said.append(s if said and said[-1].endswith(",") else cap(s))
        extra += n - 1
    return " ".join(said), extra


def english(line):
    return tell(line)[0]


def broken(line):
    return tell(line)[1]


# ---- the other way round: what you type, in her words ----
def plain(text):
    text = re.sub(r"[^a-z ]", " ", re.sub(r"[’']", "", text.lower()))
    return re.sub(r" +", " ", re.sub(r"^ *(the|a|an) +", "", text)).strip()


def her_word(text):
    """What you typed, in her words: whole phrases first, then word by word. Empty when she never learned it."""
    hers, same = DATA["hers"], DATA["same"]  # same: simplified characters and everyday words, with the ones she knows
    said = re.sub(r"[\s。，！？!?,.]", "", text)
    typed = same.get(said) or "".join(c if c in WORDS else same.get(c, c) for c in said)
    if typed and all(c in WORDS for c in typed):
        return typed if len(typed) < 9 else ""

    def find(w):
        return next((hers[v] for v in (w, re.sub("s$", "", w), re.sub("ing$", "", w), re.sub("ing$", "e", w)) if v in hers), "")
    parts = [find(w) for w in plain(text).split(" ")]
    return find(plain(text)) or ("".join(parts) if all(parts) and len("".join(parts)) < 9 else "")


def near_word(text):
    """For a word she never learned, the nearest one she has: (her word, its English, whether it is only a guess)."""
    own = re.sub(r"\s", "", text)
    mine = DATA["nearly"].get(own)
    if not mine and not re.search("[a-z]", own, re.I):
        mine = next(filter(None, map(her_word, own)), None)
    if mine:
        return mine, WORDS.get(mine, ""), False
    small = "the a an my your i me you is are am to of and in on it for with".split()
    parts = [w for w in re.sub(r"[^a-z ]", " ", text.lower()).split() if w not in small]
    for w in parts:
        if her_word(w):
            return her_word(w), w, False
    endings = ("", ""), ("s$", ""), ("es$", ""), ("ies$", "y"), ("(ed|ing|er|ly)$", ""), ("(d|r)$", ""), ("ing$", "e")
    for w in parts:
        for end, instead in endings:
            means = DATA["near"].get(re.sub(end, instead, w))
            if means:
                word = DATA["chosen"].get(means) or her_word(means)
                return word, {"number": "one", "heaven": "sky"}.get(means, means), False
    guesses = [("夢", "dream"), ("風", "wind"), ("心", "heart"), ("月", "moon"), ("雨", "rain")]
    return (*guesses[sum(map(ord, text)) % len(guesses)], True)
