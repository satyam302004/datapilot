# Development Workstation README (Session 2)

## Philosophy

-   One tool = one purpose.
-   Understand before installing.
-   Remove only after verifying the replacement.
-   All development lives under `D:\Programming`.

## Workspace

``` text
D:\Programming
├── _envs
│   ├── py-base
│   └── py-ml
└── Work
    └── Exploration
        ├── Study-DSA
        ├── Compiler-Design
        │   └── Lab-1
        ├── Python
        ├── Machine-Learning
        ├── Web
        └── Research
```

## Python

-   Keep global Python minimal.
-   Use `py-base` and `py-ml`.
-   Never install project libraries globally.

Activation:

``` cmd
D:
cd D:\Programming
.\_envs\py-base\Scripts\activate
```

## C / C++

Toolchain: - MSYS2 UCRT64 - GCC/G++ 16.1 - GDB

`C:\msys64\ucrt64\bin` is on the user PATH, so GCC works from any
terminal. Flex/Bison live in `C:\msys64\usr\bin` (MSYS packages).

Workflow: - Build: Ctrl+Shift+B - Debug: F5 - Run without Debugging:
Ctrl+F5

Do **not** use Code Runner.

## Compiler Design

Use **MSYS2 UCRT64** only.

Project:

`D:\Programming\Work\Exploration\Compiler-Design\Lab-1`

Typical workflow:

``` bash
cd /d/Programming/Work/Exploration/Compiler-Design/Lab-1
flex lexical-analyzer-1.l
gcc lex.yy.c -o lexical-analyzer-1
./lexical-analyzer-1 < sample-input-1
```

Keep: - lexical-analyzer-1.l - sample-input-1

Generated: - lex.yy.c - executable

## Terminals

-   CMD → Python, Git, Windows commands
-   PowerShell → Windows automation (later)
-   MSYS2 UCRT64 → C, C++, GCC, GDB, Flex, Bison

## VS Code

Keep: - Python - Jupyter - C/C++ - C/C++ Extension Pack

Avoid: - Code Runner

## Machine Rules

1.  One compiler: MSYS2 UCRT64.
2.  One Python ecosystem: CPython + venv.
3.  All work belongs under `D:\Programming`.
4.  Install only with a clear purpose.
5.  Remove only after understanding.

## Next

-   Optional clean global Python reinstall.
-   Fresh DBMS setup.
-   DSA in C++.
-   Python for AI/ML.
-   Compiler Design concepts later.
