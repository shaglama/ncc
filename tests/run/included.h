#ifndef INCLUDED_H
#define INCLUDED_H
int CAT(incl, uded) = __INCLUDE_LEVEL__; included++;
#define CAT(a, b) again_ ## b
#endif
