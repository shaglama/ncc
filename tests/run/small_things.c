/* npkcee: -std=gnu2x */
// One thing of each kind that a mistake in npkcee could hide behind.
#include <stddef.h>
#include <stdio.h>
struct a { char c; int b : 3 __attribute__((aligned(8))); char d; }; struct b { char c; short b : 9 __attribute__((aligned(4))); int e : 20; };
struct c { char c; long b : 5 __attribute__((aligned(16))), f : 2; }; struct __attribute__((packed)) d { char c; int b : 3 __attribute__((aligned(2))); char d; };
#if __has_c_attribute(maybe_unused) < 201904L || !__has_c_attribute(nodiscard) || !__has_c_attribute(fallthrough) || __has_c_attribute(nothing_like_it)
#error "it doesn't know its own attributes"
#endif
int infinite[] = { __builtin_isinf_sign(-__builtin_inf()), __builtin_isinf_sign(__builtin_inf()), __builtin_isinf_sign(-1.0), __builtin_isinf(-__builtin_inff()) != 0 };
int main(void)
{
    printf("%zu %zu, %zu %zu, %zu %zu, %zu %zu\n", sizeof(struct a), offsetof(struct a, d), sizeof(struct b), _Alignof(struct b), sizeof(struct c), _Alignof(struct c), sizeof(struct d), offsetof(struct d, d));
    printf("%d %d %d %d\n", infinite[0], infinite[1], infinite[2], infinite[3]);
    // The first and the last character of each length in UTF-8.
    const unsigned *w = (const unsigned *)U"\x7f\u0080\u07ff\u0800\u0fff\u1000\ud7ff\ue000\uffff\U00010000\U0010ffff"; for (; *w; w++) printf("%x ", *w);
    const unsigned short *h = (const unsigned short *)u"\u0080߿ࠀ￿𐀀􏿿"; for (; *h; h++) printf("%x ", *h);
    const unsigned char *n = (const unsigned char *)"\u0080\u07ff\u0800\uffff\U00010000\U0010ffff"; for (; *n; n++) printf("%x ", *n);
    volatile int unknown = 3; char *p = unknown ? (char *)main : 0;
    printf("\n%zd %zd %zd %zd\n", (ptrdiff_t)__builtin_object_size(p, 0), (ptrdiff_t)__builtin_object_size(p, 1), (ptrdiff_t)__builtin_object_size(p, 2), (ptrdiff_t)__builtin_object_size(p, 3));
    return 0;
}
