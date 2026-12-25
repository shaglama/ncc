/* npkcee: -std=gnu89 */
/* GNU's old inline: a plain one is for everybody, and an extern one is for nobody else.
   `isn't here` is what the library's abs would be if this one weren't used. */
#include <stdio.h>
inline int everywhere(void) { return 1; }
extern inline int copied(int x) { return x + 1; }
int copied(int x) { return x + 2; }
extern inline __attribute__((always_inline)) int always(int x) { return x + 3; }
int (*volatile p)(void) = everywhere;
implicit(a) { return a; }
main()
{
    int always_int = 5;
#ifdef __STDC_VERSION__
    puts("no");
#endif
#ifdef __GNUC_GNU_INLINE__
    puts("GNU's inline");
#endif
    printf("%d %d %d %d\n", p(), copied(1), always(always_int), implicit(4));
    return 0;
}
