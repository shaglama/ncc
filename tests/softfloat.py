#!/usr/bin/env python3
"""Compare npkcee's floating point with Clang's, bit for bit.

usage: tests/softfloat.py [COUNT] [SEED]        COUNT numbers, a million by default

Numbers written in many ways are put in a C file as constants of `float`, `double`,
`long double` and `__float128`. The bytes in Clang's object file have to be the ones
build/softfloat_bits works out from the same text. A tenth as many sums, differences,
products and quotients are compared too, and conversions from one format to another.
Numbers of thousands of digits, halfway between two of the smallest, are checked against
Python's whole numbers: Clang needs minutes for one.
"""
import os
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

sys.set_int_max_str_digits(0)
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLANG = os.environ.get('CLANG', 'clang-20')
OBJCOPY = os.environ.get('OBJCOPY', 'llvm-objcopy-20')
#        C's name       suffix bits largest exponent, bytes in memory, bytes that count
KINDS = {'s': ('float', 'f', 24, 127, 4, 4), 'd': ('double', '', 53, 1023, 8, 8),
         'e': ('long double', 'L', 64, 16383, 16, 10), 'q': ('__float128', 'q', 113, 16383, 16, 16)}


def exact(sig, exp):
    """sig * 2^exp in decimal, with every digit."""
    if exp >= 0:
        return str(sig << exp) + '.'
    digits = str(sig * 5 ** -exp)
    return digits + 'e%d' % exp


def number(r, k, wide=True):
    """The text of a number for format `k`."""
    _, _, p, most, _, _ = KINDS[k]
    way = r.randrange(10)
    if way < 3:         # a few digits, anywhere
        n = r.choice((1, 2, 3, 6, 9, 17, 20, 30, 40))
        t = ''.join(r.choice('0123456789') for _ in range(r.randint(1, n)))
        if r.random() < .5:
            at = r.randint(0, len(t))
            t = t[:at] + '.' + t[at:]
        big = int(most * .302) + 5
        e = r.randint(-big - 40, big) if r.random() < .5 else r.randint(-25, 25)
        return t + r.choice('eE') + r.choice(('', '+') if e >= 0 else ('',)) + str(e)
    if way < 4:         # as people write them
        return '%d.%0*d' % (r.randint(0, 10 ** r.randint(0, 6)), r.randint(1, 8), r.randint(0, 9))
    if way < 6:         # hexadecimal, with more digits than fit now and then
        n = r.randint(1, 36)
        t = ''.join(r.choice('0123456789abcdefABCDEF') for _ in range(n))
        at = r.randint(0, n)
        e = r.randint(-most - p - 140, most + 5) if r.random() < .5 else r.randint(-70, 70)
        return r.choice(('0x', '0X')) + t[:at] + r.choice(('.', '.' if at < n else '')) + t[at:] + r.choice('pP') + str(e)
    # On a number of the format, halfway between two of them, or as near to that as can be.
    low = 1 - most - (p - 1)
    if r.random() < .3:
        sig = r.getrandbits(r.randint(1, p)) | 1          # below the smallest normal one, often
        exp = low
    else:
        sig = r.getrandbits(p) | 1 << (p - 1)
        exp = r.randint(low, most - p + 1)
    # Clang needs minutes for halfway between two of the smallest: far_ones() has those.
    if k in 'eq' and (way >= 7 or r.random() < .995):
        exp = r.randint(-200, 200)
    if way < 7:
        return exact(sig, exp)
    t = exact(2 * sig + 1, exp - 1)
    if way < 8:
        return t
    mantissa, _, e = t.partition('e')
    mantissa = mantissa.rstrip('.')
    if r.random() < .5:                                   # a little more
        extra = '0' * r.randint(0, 30) + '1'
        return mantissa + '.' + extra + ('e' + e if e else '')
    return str(int(mantissa) - 1) + '.' + '9' * r.randint(1, 30) + ('e' + e if e else '')


def packed(k, sig, exp):
    """The bits of sig * 2^exp, which has to be a number of the format."""
    _, _, p, most, _, size = KINDS[k]
    while sig.bit_length() < p and exp > 1 - most - (p - 1):
        sig, exp = sig << 1, exp - 1
    field = 0 if sig.bit_length() < p else exp + p - 1 + most
    if k == 'e':
        return field << 64 | sig
    return field << (p - 1) | sig & (1 << (p - 1)) - 1


def far_ones(seed, count):
    """Exactly halfway, a little more and a little less, among the smallest and the
    largest numbers of each format, against what whole numbers say."""
    r = random.Random(seed)
    lines, want = [], []
    for i in range(count):
        k = 'sdeq'[i & 3]
        _, _, p, most, _, size = KINDS[k]
        low = 1 - most - (p - 1)
        if i & 4:
            sig, exp = r.getrandbits(r.randint(1, p)) or 1, low
        else:
            sig, exp = r.getrandbits(p) | 1 << (p - 1), r.choice((low, low + 1, most - p - 1, most - p + 1 - r.randint(1, 50)))
        mantissa, _, e = exact(2 * sig + 1, exp - 1).partition('e')
        mantissa = mantissa.rstrip('.')
        e = 'e' + (e or '0')
        for text, up in ((mantissa + e, sig & 1), (mantissa + '.' + '0' * r.randint(0, 40) + '1' + e, 1),
                         (str(int(mantissa) - 1) + '.' + '9' * r.randint(1, 40) + e, 0)):
            s2, e2 = sig + up, exp
            if s2.bit_length() > p:
                s2, e2 = s2 >> 1, e2 + 1
            lines.append((k, text))
            want.append('%0*x' % (size * 2, packed(k, s2, e2)))
    got = ours_for(lines)
    return len(lines), [(l, w, g) for l, w, g in zip(lines, want, got) if w != g]


def ours_for(lines):
    out = subprocess.run([HERE + '/build/softfloat_bits'], input='\n'.join(' '.join(x) for x in lines),
                         capture_output=True, text=True, check=True).stdout.split()
    assert len(out) == len(lines), 'as many answers as questions'
    return out


def suffixed(t, k):
    if '.' not in t and 'e' not in t.lower() and 'p' not in t.lower():
        t += '.'
    return t + KINDS[k][1]


def lines_for(seed, count):
    r = random.Random(seed)
    out = []
    for i in range(count):
        k = 'sdeq'[i & 3]
        out.append((k, number(r, k)))
    for i in range(count // 10):
        k = 'sdeq'[i & 3]
        a, b = number(r, k), number(r, k)
        if r.random() < .3:
            b = a
        out.append((k, a, r.choice('+-*/'), b))
        k2 = r.choice('sdeq'.replace(k, ''))
        out.append((k, a, 't', k2))
    return out


def in_c(line):
    k = line[0]
    if len(line) == 2:
        return k, suffixed(line[1], k)
    if line[2] == 't':
        return line[3], '(%s)%s' % (KINDS[line[3]][0], suffixed(line[1], k))
    return k, '%s%s%s' % (suffixed(line[1], k), line[2], suffixed(line[3], k))


def run(job):
    seed, count = job
    lines = lines_for(seed, count)
    ours = ours_for(lines)
    arrays = {k: [] for k in KINDS}
    where = []
    for line in lines:
        k, text = in_c(line)
        where.append((k, len(arrays[k])))
        arrays[k].append(text)
    theirs = {}
    with tempfile.TemporaryDirectory() as d:
        with open(d + '/n.c', 'w') as f:
            for k, items in arrays.items():
                f.write('__attribute__((section("n_%s"))) const %s a%s[] = {\n%s\n};\n' % (k, KINDS[k][0], k, ',\n'.join(items)))
        subprocess.run([CLANG, '-w', '-c', '-O0', d + '/n.c', '-o', d + '/n.o'], check=True)
        for k in arrays:
            subprocess.run([OBJCOPY, '-O', 'binary', '--only-section=n_' + k, d + '/n.o', d + '/n.bin'], check=True)
            theirs[k] = open(d + '/n.bin', 'rb').read()
    wrong = []
    for line, (k, i), got in zip(lines, where, ours):
        size, counts = KINDS[k][4:]
        want = theirs[k][i * size:i * size + counts][::-1].hex()
        if want != got:
            wrong.append((line, want, got))
    return len(lines), wrong


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 1000000
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    size = 10000
    jobs = [(seed * 1000003 + i, min(size, count - i * size)) for i in range((count + size - 1) // size)]
    done, wrong = 0, []
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        for n, bad in pool.map(run, jobs):
            done += n
            wrong += bad
    n, bad = far_ones(seed, 400)
    done += n
    wrong += bad
    for line, want, got in wrong[:20]:
        text = ' '.join(line)
        print('%s\n    right %s\n    npkcee   %s' % (text if len(text) < 200 else text[:200] + '...', want, got))
    print('softfloat: %d compared, %d wrong' % (done, len(wrong)))
    return 1 if wrong or done < count else 0


sys.exit(main())
