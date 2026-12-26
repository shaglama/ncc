/* npkcee: -D_FORTIFY_SOURCE=2 -w */
// The C library checks the lengths in functions that are inline here and call the real ones by the same name.
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>
#include <wchar.h>
#include <poll.h>
#include <sys/socket.h>
#include <stdarg.h>
#include <ctype.h>
static int va(char *b, const char *f, ...) { va_list a; va_start(a, f); int n = vsprintf(b, f, a); va_end(a); return n; }
__attribute__((noinline)) char *cp(char *d, const char *s) { return strcpy(d, s); }
__attribute__((noinline)) char *cat(char *d, const char *s) { strcat(d, s); strncat(d, s, 2); return stpcpy(d + strlen(d), s); }
__attribute__((noinline)) void mv(char *d, const char *s, size_t n) { memmove(d, s, n); memcpy(d + 1, s, n); memset(d, 'x', n / 2); strncpy(d + n, s, n); }
int main(int argc, char **argv)
{
    char b[64], c[200] = "";
    puts(cp(b, "one")); cat(b, "two"); puts(b); mv(b, "abcdefgh", 6); b[12] = 0; puts(b);
    char *h = malloc(32); puts(cp(h, "heap")); sprintf(h, "%d", argc); puts(h); snprintf(h, 32, "%s!", b); puts(h);
    va(c, "%d-%s", 5, "five"); puts(c);
    int p[2]; pipe(p); write(p[1], "hello\nyou\n", 10); ssize_t n = read(p[0], b, sizeof b); printf("%zd\n", n);
    write(p[1], "line\nmore\n", 10); FILE *f = fdopen(p[0], "r"); puts(fgets(b, sizeof b, f)); printf("%zu\n", fread(b, 1, 5, f));
    printf("%d %d\n", btowc('A'), btowc(200)); wchar_t w[10]; wcscpy(w, L"wide"); wmemcpy(w + 1, L"abc", 3); printf("%ls %zu\n", w, mbstowcs(w, "xyz", 10));
    struct pollfd q = { 0, 0, 0 }; printf("%d\n", poll(&q, 1, 0)); getcwd(c, sizeof c); printf("%d\n", c[0] == '/');
    char *(*fp)(char *, const char *) = strcpy; puts(fp(b, "pointer")); printf("%d %d\n", atoi("12"), (int)strtol("34", 0, 10)); printf("%c\n", toupper('a'));
    return 0;
}
