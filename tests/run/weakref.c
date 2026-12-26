// A weakref is another name for something that needn't be there, even when it's declared too.
#include <pthread.h>
#include <stdio.h>
static int maybe(pthread_t, void **) __attribute__((weakref("not_there_at_all")));
static __typeof(puts) say __attribute__((weakref("puts")));
static int nowhere __attribute__((weakref("not_there_either")));
extern int not_there_at_all(pthread_t, void **); extern int not_there_either; int here = 4; static int h2 __attribute__((weakref("here")));
int main(void) { if (say) say("weak"); printf("%d %d %d\n", maybe != 0, &nowhere != 0, h2 + (&h2 == &here)); return 0; }
