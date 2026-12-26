#!/usr/bin/env python3
"""npkcee's headers for MMX, SSE to SSE4.2 and AES against Clang's: does everything in them give the same?

    tests/sse.py [ROUNDS] [SEED]

What's tried is read from npkcee's own headers: each function, and each macro that takes a vector,
with random bits, and with the numbers where things change: infinities, zeros of both kinds, NaNs,
the largest and the smallest. A number that has to be a constant is tried with all that differ.
"""
import os, random, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOT_THESE = {"undefined_ps", "undefined_pd", "undefined_si128", "sfence", "lfence", "mfence", "pause", "getcsr", "setcsr", "clflush"}
MACROS = {"shuffle_ps": ("__m128", ["__m128", "__m128"], range(0, 256, 5)), "shuffle_pd": ("__m128d", ["__m128d", "__m128d"], range(4)),
          "shuffle_epi32": ("__m128i", ["__m128i"], range(0, 256, 7)), "shufflelo_epi16": ("__m128i", ["__m128i"], range(0, 256, 7)),
          "shufflehi_epi16": ("__m128i", ["__m128i"], range(0, 256, 7)), "slli_si128": ("__m128i", ["__m128i"], range(18)), "srli_si128": ("__m128i", ["__m128i"], range(18)),
          "bslli_si128": ("__m128i", ["__m128i"], (0, 3, 16, 255)), "bsrli_si128": ("__m128i", ["__m128i"], (0, 3, 16, 255)),
          "alignr_epi8": ("__m128i", ["__m128i", "__m128i"], range(0, 40, 3)), "blend_epi16": ("__m128i", ["__m128i", "__m128i"], range(0, 256, 9)),
          "blend_ps": ("__m128", ["__m128", "__m128"], range(16)), "blend_pd": ("__m128d", ["__m128d", "__m128d"], range(4)),
          "dp_ps": ("__m128", ["__m128", "__m128"], range(1, 256, 17)), "dp_pd": ("__m128d", ["__m128d", "__m128d"], range(1, 64, 5)),
          "insert_ps": ("__m128", ["__m128", "__m128"], range(0, 256, 11)), "mpsadbw_epu8": ("__m128i", ["__m128i", "__m128i"], range(8)),
          "round_ps": ("__m128", ["__m128"], range(12)), "round_pd": ("__m128d", ["__m128d"], range(12)),
          "round_ss": ("__m128", ["__m128", "__m128"], range(12)), "round_sd": ("__m128d", ["__m128d", "__m128d"], range(12)),
          "aeskeygenassist_si128": ("__m128i", ["__m128i"], (0, 1, 27, 54, 255)), "clmulepi64_si128": ("__m128i", ["__m128i", "__m128i"], (0, 1, 16, 17)),
          "shuffle_pi16": ("__m64", ["__m64"], range(0, 256, 7))}
for _k in "imacosz":                    # text: a mask, a place, or one of the flags
    MACROS["cmpistr" + _k] = ("__m128i" if _k == "m" else "int", ["__m128i", "__m128i"], range(0, 128, 3))
    MACROS["cmpestr" + _k] = ("__m128i" if _k == "m" else "int", ["__m128i", 5, "__m128i", 11], range(0, 128, 3))
MACROS["test_all_zeros"] = MACROS["test_mix_ones_zeros"] = ("int", ["__m128i", "__m128i"], ("",))
NUMBERS = {"int": "((int *)in)[%d]", "long long": "((long long *)in)[%d]", "short": "((short *)in)[%d]", "char": "((char *)in)[%d]", "float": "((float *)in)[%d]", "double": "((double *)in)[%d]",
           "unsigned": "((unsigned *)in)[%d]", "unsigned char": "((unsigned char *)in)[%d]", "unsigned short": "((unsigned short *)in)[%d]", "unsigned long long": "((unsigned long long *)in)[%d]"}
WIDTH = {"int": 4, "long long": 8, "short": 2, "char": 1, "float": 4, "double": 8, "unsigned": 4, "unsigned char": 1, "unsigned short": 2, "unsigned long long": 8}
BLOCKS = 64


def bits(r):
    """One block of 16 bytes."""
    import struct
    k = r.randrange(6)
    if k == 0:
        return r.randbytes(16)
    if k == 1:
        return struct.pack("<4f", *(r.choice([0.0, -0.0, 1.0, -1.5, 2.5, 3.5, float("inf"), -float("inf"), float("nan"), 3e9, -3e9, 1e-40, 1e38, 0.1]) for _ in range(4)))
    if k == 2:
        return struct.pack("<2d", *(r.choice([0.0, -0.0, 1.0, -1.5, 2.5, 3.5, float("inf"), -float("inf"), float("nan"), 3e9, -1e19, 1e-310, 1e300, 0.1, 1e39]) for _ in range(2)))
    if k == 3:
        return struct.pack("<8H", *(r.choice([0, 1, 127, 128, 255, 256, 32767, 32768, 65535, 65280]) for _ in range(8)))
    if k == 4:
        return struct.pack("<2Q", r.choice([0, 1, 7, 8, 15, 16, 17, 31, 32, 33, 63, 64, 1 << 32, 1 << 63]), r.getrandbits(64))
    return struct.pack("<4f", *(r.uniform(-1000, 1000) for _ in range(4)))


def found():
    for h in ("xmmintrin.h", "emmintrin.h", "mmintrin.h", "pmmintrin.h", "tmmintrin.h", "smmintrin.h", "popcntintrin.h", "wmmintrin.h"):
        text = open(f"{ROOT}/include/npkcee/{h}").read()
        for ret, name, args in re.findall(r"^__NPKCEE_SSE (.*?) ?_mm_(\w+)\((.*?)\) \{", text, re.M):
            if name not in NOT_THESE:
                yield ret.strip(), name, [] if args == "void" else [re.sub(r"__\w+$", "", a.strip()).strip() for a in args.split(",")]


def program(r, rounds):
    out = ["#include <smmintrin.h>", "#include <wmmintrin.h>", "#include <stdio.h>", "#include <string.h>",
           "#if defined __clang__ && !defined __NPKCEE__          // GCC's names",
           *(f"#define _mm_{n} _mm_{n.replace('si64x', 'si64')}" for _, n, _ in found() if "si64x" in n), "#endif", "_Alignas(16) unsigned char data[] = {"]
    for _ in range(BLOCKS):
        out.append(",".join(map(str, bits(r))) + ",")
    out += ["};", "static _Alignas(16) unsigned char to[64];",
            "static __attribute__((noinline)) void say(const char *name, const void *p, int n) { printf(\"%s \", name); for (int i = 0; i < n; i++) printf(\"%02x\", ((const unsigned char *)p)[i]); puts(\"\"); }"]
    body = []
    for ret, name, args in found():
        lines = []
        shift = args[1:] == ["int"] and re.match(r"s[lr][la]i_", name)
        lane = re.match("(extract|insert)_", name)
        for k in range(rounds if args else 1):
            for n in ((0, 1, 7, 8, 15, 16, 31, 32, 63, 64, 100, -1) if shift else range({"8": 16, "6": 8, "2": 4, "4": 2, "s": 4}[name[-1]] >> ("pi" in name and "epi" not in name)) if lane else [None]):
                given, after = [], ""
                loose = "loadu" in name or "storeu" in name or name[-3:] in ("_ss", "_sd", "_pi") or re.search("^load1_p|^load_p[sd]1|l_epi64|[lh]_pd|lddqu|loaddup", name)
                for i, a in enumerate(args):
                    last = i == len(args) - 1
                    if n is not None and last:
                        given.append(str(n))
                    elif a.endswith("*"):
                        at = (r.randrange(1, 16) if loose or "mask" in name else 0) + 16 * r.randrange(BLOCKS - 2)
                        given.append(f"({a})(data + {at})" if "const" in a else f"({a})(to + {at % 16})")
                    elif a.startswith("__m"):
                        given.append(f"*(const {a} *)(data + {16 * r.randrange(BLOCKS)})")
                    else:
                        given.append((NUMBERS[a] % r.randrange(BLOCKS * 16 // WIDTH[a])).replace("in", "data", 1) if a not in ("int",) else f"((int *)data)[{r.randrange(BLOCKS * 4)}]")
                call = f"_mm_{name}({', '.join(given)})"
                if ret == "void":
                    lines.append(f"memset(to, 9, 64); {call}; _mm_sfence(); say(\"{name}\", to, 40);")
                else:
                    lines.append(f"{{ {ret} x = {call}; say(\"{name}\", &x, sizeof x); }}")
        out.append(f"static __attribute__((noinline)) void t_{name}(void) {{\n" + "\n".join(lines) + "\n}")
        body.append(f"t_{name}();")
    for name, (ret, args, all_n) in MACROS.items():
        out.append(f"static __attribute__((noinline)) void t_{name}(void) {{")
        for n in all_n:
            given = ", ".join(str(a) if isinstance(a, int) else f"*(const {a} *)(data + {16 * r.randrange(BLOCKS)})" for a in args)
            out.append(f"{{ {ret} x = _mm_{name}({given}{', ' * (n != "")}{n}); say(\"{name}\", &x, sizeof x); }}")
        out.append("}")
        body.append(f"t_{name}();")
    # How the processor rounds, and the bits it keeps of what went wrong.
    body.append("""for (int i = 0; i < 4; i++) {
        _MM_SET_ROUNDING_MODE(i << 13);
        for (int k = 0; k < 20; k++) { __m128i a = _mm_cvtps_epi32(*(const __m128 *)(data + 16 * k)), b = _mm_cvtpd_epi32(*(const __m128d *)(data + 16 * k)); say("rounded", &a, 16); say("rounded", &b, 16); }
        printf("%x %x\\n", _MM_GET_ROUNDING_MODE(), _MM_GET_EXCEPTION_MASK());
    }
    _MM_SET_ROUNDING_MODE(_MM_ROUND_NEAREST);
    { __m128 a = *(const __m128 *)data, b = *(const __m128 *)(data + 16), c = *(const __m128 *)(data + 32), d = *(const __m128 *)(data + 48); _MM_TRANSPOSE4_PS(a, b, c, d); say("transposed", &a, 16); say("transposed", &b, 16); say("transposed", &c, 16); say("transposed", &d, 16); }
    { double *p = _mm_malloc(100, 64); printf("%d\\n", p && !((unsigned long)p & 63)); _mm_free(p); _mm_prefetch(data, _MM_HINT_T0); _mm_pause(); _mm_lfence(); _mm_mfence(); _mm_clflush(data); }""")
    return "\n".join(out) + "\nint main(void) {\n" + "\n".join(body) + "\nreturn 0; }\n"


def main():
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    r = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    with tempfile.TemporaryDirectory() as tmp:
        open(tmp + "/a.c", "w").write(program(r, rounds))
        ways = ((ROOT + "/build/npkcee", "-O0"), (ROOT + "/build/npkcee", "-O2"), ("clang-20", "-O0"))
        started = [subprocess.Popen([*cc, *(["-msse4.2", "-maes", "-mpclmul"] if cc[0] == "clang-20" else []), "-w", "-ffp-contract=off", "a.c", "-o", f"a{i}"], cwd=tmp, stderr=subprocess.PIPE, text=True) for i, cc in enumerate(ways)]
        said = []
        for i, p in enumerate(started):
            err = p.communicate()[1]
            if p.returncode:
                print(f"{ways[i]} refuses it:\n" + err[:1500])
                return 1
            p = subprocess.run([f"{tmp}/a{i}"], capture_output=True, text=True)
            said.append(p.stdout.split("\n"))
            if p.returncode:
                print(f"{ways[i]}: its program ends with {p.returncode}, after {said[-1][-3:]}")
                return 1
    bad = {}
    for mine in said[:2]:
        if len(mine) != len(said[2]):
            print(f"{len(mine)} answers, and Clang's program gives {len(said[2])}")
            return 1
        for a, b in zip(mine, said[2]):
            if a != b:
                bad.setdefault(b.split(" ")[0], (a, b))
    for name, (a, b) in list(bad.items())[:12]:
        print(f"{name}: {a.split(' ')[-1]}, and Clang's {b.split(' ')[-1]}")
    print(f"{len(list(found())) + len(MACROS)} of SSE's functions, {len(said[2])} answers, {len(bad)} functions wrong")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
