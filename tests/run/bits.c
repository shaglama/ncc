/* npkcee: -mbmi -mbmi2 -mlzcnt -mpopcnt -mrdrnd -mrdseed -madx */
// The processor's instructions for one number at a time, from <immintrin.h>.
#include <immintrin.h>
#include <stdio.h>

static unsigned long long next(unsigned long long *s) { *s ^= *s << 13; *s ^= *s >> 7; *s ^= *s << 17; return *s; }

int main(void) {
    unsigned long long s = 88172645463325252ull, sum = 0;
#define ADD(x) (sum = (sum ^ (unsigned long long)(x)) * 1099511628211ull)
    for (int i = 0; i < 300; i++) {
        unsigned long long a = i == 0 ? 0 : next(&s) >> (i % 64), b = i == 1 ? 0 : next(&s) >> (i * 7 % 64), high, low;
        unsigned c = (unsigned)a, d = (unsigned)b, l;
        ADD(__andn_u32(c, d)); ADD(__andn_u64(a, b)); ADD(__blsi_u32(c)); ADD(__blsi_u64(a)); ADD(__blsr_u32(c)); ADD(__blsr_u64(a));
        ADD(__blsmsk_u32(c)); ADD(__blsmsk_u64(a)); ADD(__tzcnt_u32(c)); ADD(__tzcnt_u64(a)); ADD(__lzcnt32(c)); ADD(__lzcnt64(a));
        ADD(__bextr_u32(c, d)); ADD(__bextr_u64(a, b)); ADD(_bextr_u32(c, i, i / 3)); ADD(_bextr_u64(a, i, i / 3));
        ADD(_bzhi_u32(c, i)); ADD(_bzhi_u64(a, i)); ADD(_pdep_u32(c, d)); ADD(_pdep_u64(a, b)); ADD(_pext_u32(c, d)); ADD(_pext_u64(a, b));
        ADD(_mulx_u64(a, b, &high)); ADD(high);
        ADD(_addcarry_u32(i % 3, c, d, &l)); ADD(l); ADD(_addcarry_u64(i % 3, a, ~b, &low)); ADD(low);
        ADD(_subborrow_u32(i % 3, c, d, &l)); ADD(l); ADD(_subborrow_u64(i % 3, a, b, &low)); ADD(low);
        ADD(__popcntd(c)); ADD(__popcntq(a)); ADD(_mm_popcnt_u32(c)); ADD(_mm_popcnt_u64(a)); ADD(_popcnt32(c)); ADD(_popcnt64(a));
        if (c) { ADD(__bsfd(c)); ADD(__bsrd(c)); ADD(_bit_scan_forward(c)); ADD(_bit_scan_reverse(c)); }
        if (a) { ADD(__bsfq(a)); ADD(__bsrq(a)); }
        ADD(_rotl(c, i % 32)); ADD(_rotr(c, i % 32)); ADD(_lrotl(a, i % 64)); ADD(_lrotr(a, i % 64)); ADD(_bswap(c)); ADD(_bswap64(a));
        if (i % 60 == 0) printf("%llx\n", sum);
    }
    unsigned short r16; unsigned r32; unsigned long long r64;
    int got = 0;
    for (int i = 0; i < 100 && got < 3; i++) got = (_rdrand16_step(&r16) != 0) + (_rdrand32_step(&r32) != 0) + (_rdrand64_step(&r64) != 0);
    int seeds = 0;
    for (int i = 0; i < 100000 && !seeds; i++) seeds = _rdseed16_step(&r16) | _rdseed32_step(&r32) | _rdseed64_step(&r64);
    printf("%d %d\n", got, seeds);
    return 0;
}
