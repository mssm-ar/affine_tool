#!/usr/bin/env python3
"""
Trace through the exact execution of the given program to verify the output.
"""

import sys
from io import StringIO

# Set up the input
input_data = """7
4
5 5 5 5
3
2 2 0
0
3
2 5 7
6
1 2 3 3 2 1
10
27 27 34 32 2 31 23 56 52 4
5
1822 1799 57 23 55"""

sys.stdin = StringIO(input_data)

# Now run the exact program
import sys
input = sys.stdin.readline
print('__DBG_0__', repr(input) if isinstance(input, (int, float, str, bool, type(None))) else type(input).__name__)

def inp():
    return int(input())

def inlt():
    return list(map(int, input().split()))

def insr():
    s = input()
    return list(s[:len(s) - 1])

def invr():
    return map(int, input().split())

def solve():
    n = inp()
    print('__DBG_1__', repr(n) if isinstance(n, (int, float, str, bool, type(None))) else type(n).__name__, repr(input) if isinstance(input, (int, float, str, bool, type(None))) else type(input).__name__)
    arr = inlt()
    sor = 0
    print('__DBG_2__', repr(sor) if isinstance(sor, (int, float, str, bool, type(None))) else type(sor).__name__)
    ans = n
    st = set()
    print('__DBG_3__', repr(ans) if isinstance(ans, (int, float, str, bool, type(None))) else type(ans).__name__, repr(arr) if isinstance(arr, (int, float, str, bool, type(None))) else type(arr).__name__)
    for a in arr:
        sor ^= a
        print('__DBG_4__', repr(input) if isinstance(input, (int, float, str, bool, type(None))) else type(input).__name__)
        if sor in st or sor == 0:
            ans -= 1
            st.clear()
            sor = 0
            print('__DBG_5__', repr(ans) if isinstance(ans, (int, float, str, bool, type(None))) else type(ans).__name__, repr(sor) if isinstance(sor, (int, float, str, bool, type(None))) else type(sor).__name__)
        st.add(sor)
    print(ans)

for _ in range(inp()):
    solve()
