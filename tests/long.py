#!/usr/bin/env python3
"""Programs as other programs write them: thousands of cases, of `else if`, of terms, of things.
npkcee has to take them, get them right (each one's answer is 0) and not need a time that grows with
the square of their length.

    long.py [how many [seconds each]]
"""
import os, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def programs(n):
    out = {}
    few = min(n, 3900)                                  # what's a tree and not a list has a limit
    out["cases"] = 'int f(int x){switch(x){'+''.join(f'case {i}:\n' for i in range(n))+' return 1; default: return 0;}} int main(void){return f(%d)+f(-1)-1;}'%(n-1)
    out["elseif"] = 'int f(int x){'+'else '.join(f'if(x=={i}) return {i%100};\n' for i in range(n))+' else return 5; return 9;} int main(void){return f(%d)-%d;}'%(n-1,(n-1)%100)
    out["sum"] = 'int f(int x){return '+'+'.join(f'(x^{i})\n' for i in range(few))+';} int main(void){return f(0)-%d;}'%(few*(few-1)//2)
    out["csum"] = 'int f(void){return '+'+'.join(f'{i}\n' for i in range(n))+';} int main(void){return f()-%d;}'%(n*(n-1)//2)
    out["ands"] = 'int f(int x){return '+'&&'.join(f'x!={i}\n' for i in range(few))+';} int main(void){return f(%d)+f(-1)-1;}'%(few-1)
    out["commas"] = 'int g; int main(void){ '+','.join(f'g+={i%3}\n' for i in range(few))+'; return g-%d;}'%sum(i%3 for i in range(few))
    out["string"] = 'char s[]='+'\n'.join('"abc"' for i in range(n))+'; int main(void){return sizeof s-1!=%d;}'%(3*n)
    out["init"] = 'int a[]={'+','.join(str(i) for i in range(n))+'}; int main(void){return a[%d]-%d;}'%(n-1,n-1)
    out["ternary"] = 'int f(int x){return '+':'.join(f'x=={i}?{i%100}\n' for i in range(few))+':7;} int main(void){return f(%d)-%d;}'%(few-1,(few-1)%100)
    out["shifts"] = 'int main(void){return (0'+''.join('\n|0' for i in range(n))+');}'
    out["ppif"] = '#if '+'+'.join('1' for i in range(n))+f' != {n}\n#error no\n#endif\nint main(void){{return 0;}}'
    out["stmts"] = 'int main(void){int x=0;'+'x++;\n'*n+f'return x-{n};}}'
    out["decls"] = '\n'.join(f'int v{i};' for i in range(n))+'\nint main(void){return v%d;}'%(n-1)
    out["members"] = 'struct S{'+'\n'.join(f'int v{i};' for i in range(n))+'} s;\nint main(void){return s.v%d;}'%(n-1)
    out["enum"] = 'enum E{'+',\n'.join(f'v{i}' for i in range(n))+'};\nint main(void){return v%d-%d;}'%(n-1,n-1)
    out["labels"] = 'int main(void){goto l0;'+'\n'.join(f'l{i}: ;' for i in range(n))+'\nreturn 0;}'
    out["args"] = 'int f(int n,...){return n;} int main(void){return f(0'+''.join(f',{i}\n' for i in range(n))+');}'
    out["macro"] = '#define A0 1\n'+'\n'.join(f'#define A{i+1} A{i}' for i in range(n))+f'\nint main(void){{return A{n}-1;}}'
    out["strings"] = 'char *a[]={'+',\n'.join(f'"s{i}"' for i in range(n))+'}; int main(void){return a[7][1]-55;}'
    out["structs"] = 'struct p{int a;char*b;short c[2];} a[]={'+',\n'.join('{%d,"x%d",{%d,%d}}'%(i,i,i%7,i%9) for i in range(n))+'}; int main(void){return a[8].c[0]-1;}'
    out["desig"] = 'int a[]={'+',\n'.join(f'[{n-1-i}]={i}' for i in range(n))+'}; int main(void){return a[%d];}'%(n-1)
    out["funcs"] = '\n'.join(f'int f{i}(int x){{return x+{i};}}' for i in range(n))+'int main(void){return f3(1)-4;}'
    out["statics"] = '\n'.join(f'static int f{i}(int x){{return x+{i};}}' for i in range(n))+'int main(void){return f3(1)-4;}'
    out["locals"] = 'int main(void){'+'\n'.join(f'int v{i}={i%5};' for i in range(n))+'return v5;}'
    out["macros"] = '\n'.join(f'#define M{i} {i}' for i in range(n))+'\nint a[]={'+',\n'.join(f'M{i}' for i in range(n))+'}; int main(void){return a[3]-M3;}'
    out["ifdefs"] = '\n'.join(f'#ifdef M{i}\nint x{i};\n#endif' for i in range(n))+'\nint main(void){return 0;}'
    out["gotos"] = 'int f(int x){switch(x){'+'\n'.join(f'case {i*3}: goto l{i};' for i in range(n))+'}\n return 1;'+'\n'.join(f'l{i}: x+={i};' for i in range(n))+' return x;} int main(void){return f(1)-1;}'
    out["varargs"] = '#define E(...) __VA_ARGS__\nint a[]={E('+',\n'.join(str(i) for i in range(n))+')}; int main(void){return a[3]-3;}'
    out["records"] = '\n'.join(f'struct s{i}{{int a; struct s{i} *n;}};' for i in range(n))+'struct s5 x; int main(void){return x.a;}'
    out["calls"] = 'int g(int x){return x;} int main(void){int s=0;'+'\n'.join(f's+=g({i%3});' for i in range(n))+f'return s-{sum(i%3 for i in range(n))};}}'
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 20
    wrong = 0
    with tempfile.TemporaryDirectory() as room:
        all_of_them = programs(n)
        for name, text in all_of_them.items():
            path = f"{room}/{name}.c"
            open(path, "w").write(text)
            begin = time.time()
            r = subprocess.run([f"{ROOT}/build/npkcee", "-w", path, "-o", f"{room}/{name}"], capture_output=True, text=True)
            took = time.time() - begin
            if r.returncode != 0:
                said = r.stderr[:300]
            else:
                code = subprocess.run([f"{room}/{name}"]).returncode
                said = "" if code == 0 else f"it answers {code}"
                if not said and took > limit:
                    said = f"it takes {took:.0f} seconds"
            if said:
                wrong += 1
                print(f"{name}: {said}")
    print(f"{len(all_of_them)} long programs, with {n} of something: {wrong} wrong")
    return wrong > 0


sys.exit(main())
