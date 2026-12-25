// First values that don't fit what they're for.
struct p { int x, y; };
int a1[2] = { 1, 2, 3 };        //~ warning TYP-121
int a2[2] = { [2] = 1 };        //~ error TYP-123
int a3[2] = { [-1] = 1 };       //~ error TYP-*
int a4[2] = 3;                  //~ error TYP-125
int a5[] = { };
char a6[2] = "abc";             //~ warning TYP-120
char a7[3] = "abc";
struct p p1 = 3;                //~ error TYP-*
struct p p2 = { .z = 1 };       //~ error TYP-030
struct p p3 = { 1, 2, 3 };      //~ warning TYP-121
int i1 = { 1, 2 };              //~ warning TYP-121
int i2 = { };                   //~ warning TYP-124
int i3 = "abc";                 //~ error CEV-003 warning TYP-006
int *i4 = 5;                    //~ warning TYP-005
struct p p4 = { 1, .x = 2, .y = 3 };
struct { int a : 3; } b1 = { 9 }; //~ warning TYP-122
struct later l1 = { 1 };        //~ error TYP-142
int fine;
int beyond = 1e30;              //~ warning TYP-177
