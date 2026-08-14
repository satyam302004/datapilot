# Development Workstation --- Single Source of Truth

**Owner:** Satyam Parmar\
**OS:** Windows 11\
**Workspace Root:** `D:\Programming`

> Flow first. Structure second. Memory last.

------------------------------------------------------------------------

# 1. Workspace Structure

Everything lives under one root.

``` text
D:\Programming
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ _envs
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ py-base
Ã¢â€â€š   Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ py-ml
Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ collage_practical
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ AgenticAI
Ã¢â€â€š   Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬ CD
Ã¢â€â€š   Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ PDF
Ã¢â€â€Ã¢â€â‚¬Ã¢â€â‚¬ Projects
```

## Purpose of each folder

  Folder                Purpose
  --------------------- -----------------------------------------
  `_envs`               Python virtual environments
  `collage_practical`   College practicals organized by subject
  `Projects`            Long-term portfolio projects

### Rules

-   One subject = one folder.
-   Projects stay self-contained.
-   No dates or semesters in folder names.
-   Git history replaces version numbers.

------------------------------------------------------------------------

# 2. Bootstrap Commands (Brand-New Windows)

Copy-paste in order, from CMD:

``` cmd
winget install Git.Git
winget install Microsoft.VisualStudioCode
winget install Python.Python.3.12
winget install OpenJS.NodeJS.LTS
winget install Docker.DockerDesktop
winget install astral-sh.uv
winget install MSYS2.MSYS2
```

Then open **MSYS2 UCRT64** terminal and update + install toolchain:

``` bash
pacman -Syu
pacman -S mingw-w64-ucrt-x86_64-gcc gdb flex bison make
```

------------------------------------------------------------------------

# 3. Fresh VS Code Reset

Close VS Code.

Open CMD.

``` cmd
rmdir /s /q "%APPDATA%\Code"
rmdir /s /q "%USERPROFILE%\.vscode"
```

Reinstall VS Code.

**Do not enable Settings Sync** until everything is configured.

------------------------------------------------------------------------

# 4. Essential VS Code Extensions

Install only these.

## Install all at once

``` bash
code --install-extension ms-python.python --force
code --install-extension ms-toolsai.jupyter --force
code --install-extension ms-vscode.cpptools --force
code --install-extension ms-vscode.cpptools-extension-pack --force
code --install-extension charliermarsh.ruff --force
code --install-extension mechatroner.rainbow-csv --force
code --install-extension wholroyd.jinja --force
code --install-extension dbaeumer.vscode-eslint --force
code --install-extension esbenp.prettier-vscode --force
code --install-extension bradlc.vscode-tailwindcss --force
code --install-extension Prisma.prisma --force
code --install-extension ms-playwright.playwright --force
code --install-extension ritwickdey.LiveServer --force
code --install-extension qwtel.sqlite-viewer --force
code --install-extension eamodio.gitlens --force
code --install-extension yzhang.markdown-all-in-one --force
code --install-extension PKief.material-icon-theme --force
code --install-extension ms-azuretools.vscode-docker --force
```

## Why each exists

  Stack               Extension
  ------------------- ----------------------
  Python              Python
  AI                  Jupyter
  Compiler Design     C/C++
  Flex/Bison          C/C++ Extension Pack
  Python formatting   Ruff
  CSV                 Rainbow CSV
  Templates           Jinja
  JS lint             ESLint
  Formatting          Prettier
  Tailwind            Tailwind CSS
  Prisma              Prisma
  Testing             Playwright
  Static websites     Live Server
  SQLite              SQLite Viewer
  Git                 GitLens
  Documentation       Markdown All in One
  Icons               Material Icon Theme
  Containers          Docker

------------------------------------------------------------------------

# 5. VS Code Settings

Open **Preferences Ã¢â€ â€™ Open User Settings (JSON)** and paste:

``` json
{
    "workbench.iconTheme": "material-icon-theme",
    "terminal.integrated.defaultProfile.windows": "MSYS2 UCRT64",
    "terminal.integrated.profiles.windows": {
        "MSYS2 UCRT64": {
            "path": "C:\\msys64\\msys2_shell.cmd",
            "args": ["-ucrt64"],
            "icon": "terminal-bash"
        }
    },
    "C_Cpp.default.compilerPath": "C:\\msys64\\ucrt64\\bin\\gcc.exe",
    "python.defaultInterpreterPath": "D:\\Programming\\_envs\\py-base\\Scripts\\python.exe",
    "files.associations": {
        "*.l": "cpp",
        "*.y": "cpp"
    },
    "editor.formatOnSave": true,
    "[python]": {
        "editor.defaultFormatter": "charliermarsh.ruff"
    },
    "[javascript]": {
        "editor.defaultFormatter": "esbenp.prettier-vscode"
    },
    "[typescript]": {
        "editor.defaultFormatter": "esbenp.prettier-vscode"
    },
    "[javascriptreact]": {
        "editor.defaultFormatter": "esbenp.prettier-vscode"
    },
    "[typescriptreact]": {
        "editor.defaultFormatter": "esbenp.prettier-vscode"
    },
    "files.eol": "\n"
}
```

------------------------------------------------------------------------

# 6. Terminal Profiles

  Terminal       Purpose
  -------------- -------------------------------
  CMD            Python, Git, Windows commands
  PowerShell     Automation
  MSYS2 UCRT64   GCC, G++, GDB, Flex, Bison

Switch terminal with **Ctrl + Shift + P** Ã¢â€ â€™ **Terminal: Select Default
Profile**.

------------------------------------------------------------------------

# 7. Create Python Environments (uv)

Run once, before any project work. Requires `uv` (installed in the
bootstrap step).

``` cmd
uv venv D:\Programming\_envs\py-base --python 3.12
uv venv D:\Programming\_envs\py-ml --python 3.12
uv pip install --python D:\Programming\_envs\py-ml\Scripts\python.exe jupyter ipykernel numpy pandas matplotlib
```

`py-base` stays minimal. `py-ml` carries the ML stack.

------------------------------------------------------------------------

# 8. Python Workflow

Keep global Python clean.

Never install project libraries globally.

## Base environment

``` cmd
D:
cd D:\Programming
.\_envs\py-base\Scripts\activate
```

## ML environment

``` cmd
D:
cd D:\Programming
.\_envs\py-ml\Scripts\activate
```

Switch interpreter inside VS Code using **Python: Select Interpreter**.

------------------------------------------------------------------------

# 9. C/C++ Workflow

Compiler:

-   MSYS2 UCRT64
-   GCC
-   G++
-   GDB

Verify:

``` bash
gcc --version
g++ --version
```

Never use Code Runner.

------------------------------------------------------------------------

# 10. Compiler Design Workflow

Project location:

``` text
D:\Programming\collage_practical\CD
```

Typical commands:

``` bash
cd /d/Programming/collage_practical/CD/Satyam_Parmar_23BTAI36

flex token.l
gcc lex.yy.c -o lexer
./lexer.exe < input.c
```

Keep:

-   `token.l`
-   `input.c`

Generated:

-   `lex.yy.c`
-   `lexer.exe`

------------------------------------------------------------------------

# 11. Project Workflows

## AgenticAI

-   Python
-   Jupyter
-   LangChain

Use `py-ml`.

## React / TypeScript

``` bash
npm install
npm run dev
```

Formatting:

-   Prettier
-   ESLint

## Prisma Projects

``` bash
npx prisma generate
npx prisma migrate dev
```

## Playwright

``` bash
npx playwright test
```

## Static HTML Projects

Use Live Server.

Right-click Ã¢â€ â€™ **Open with Live Server**.

------------------------------------------------------------------------

# 12. SQLite

Open directly inside VS Code.

Supported files:

-   `dev.db`
-   `visitors.db`
-   `autodev.db`

Right-click Ã¢â€ â€™ **Open Database**.

------------------------------------------------------------------------

# 13. Docker

Useful for future deployments.

``` bash
docker compose up
docker ps
docker compose down
```

------------------------------------------------------------------------

# 14. Git Rules

Projects should contain:

-   README
-   `.gitignore`
-   meaningful commits

Never commit:

-   `.env`
-   API keys
-   certificates
-   model weights
-   downloaded datasets

------------------------------------------------------------------------

# 15. Quick Health Check

Run after reinstalling.

  Check    Command
  -------- --------------------
  Python   `python --version`
  Pip      `pip --version`
  GCC      `gcc --version`
  G++      `g++ --version`
  Git      `git --version`
  Node     `node -v`
  npm      `npm -v`
  Docker   `docker --version`

------------------------------------------------------------------------

# 16. What NOT to Install

Avoid unless there's a clear need.

-   Ã¢ÂÅ’ Code Runner

Reason:

-   hides compiler errors
-   bypasses build tasks
-   creates inconsistent workflows

Install only after understanding why.

------------------------------------------------------------------------

# 17. Rebuild Checklist (10 Minutes)

After a fresh Windows install:

-   [ ] Install Git
-   [ ] Install Python
-   [ ] Install Node.js
-   [ ] Install Docker
-   [ ] Install VS Code
-   [ ] Install MSYS2
-   [ ] MSYS2 packages: `pacman -Syu` then `pacman -S mingw-w64-ucrt-x86_64-gcc gdb flex bison make`
-   [ ] Install uv
-   [ ] Create `py-base` and `py-ml` (section 7 commands)
-   [ ] Install ML packages into `py-ml`
-   [ ] Keep Settings Sync off until setup is complete
-   [ ] Install the 18 extensions
-   [ ] Paste `settings.json`
-   [ ] Verify GCC and Python
-   [ ] Select `py-base` / `py-ml`
-   [ ] Clone projects into `D:\Programming\Projects`

------------------------------------------------------------------------

# Why this setup works

This guide combines:

-   Workspace philosophy
-   Folder organization
-   VS Code reset process
-   Essential extensions
-   Optimized settings
-   Python workflow
-   C/C++ workflow
-   Project-specific workflows
-   Docker
-   Git rules
-   A complete rebuild checklist

It is designed so you can rebuild your entire development workstation
quickly and consistently.
