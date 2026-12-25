# Settings in `config.json` instead of in the code

- Repo: `/home/user0/dev_env/Password_Generator`
- Branch: `feat/config-json`, made from `origin/main` at `c7b5cf4` ("build binaries from 6399d37…"). Line numbers in this section refer to that commit.
- Request (2026-12-25): "migrate inline harcoded config to python execution path/binary/exe file's ./config.json file, e.g. the default length. no action, plan first."
- Decisions (2026-12-25): one file in the repo root, and "Stop with an error, and print an example of what config.json should has".
- Status: plan approved on 2026-12-25 ("plan lgtm, proceed"). Items 1 to 5 are done.

## Goal

1. You change a setting in `config.json`, and the program uses it at the next start. No new build is necessary.
2. `passwordGenerator`, `passwordGenerator.exe`, and `src/passwordGenerator.py` read the same `config.json` in the repo root.
3. When `config.json` is missing or wrong, the program stops. It shows the path, the reason, and a correct example.

## What moves

| Setting | Replaces in `src/passwordGenerator.py` | Allowed values |
|---|---|---|
| `defaultLength` | `"64"` at line 18, and the fixed "64" in the prompt at line 73 | a whole number, 1 or more |
| `recommendedEntropyBits` | `256` at line 20 | a whole number, 1 or more |
| `specialCharacters` | `string.punctuation` at line 39 | text with 1 or more characters |

These values stay in the code:

- Letters and digits (`src/passwordGenerator.py:15`). A mistake there weakens every password.
- `maxGeneratingInterval` (`src/passwordGenerator.py:17`). Nothing uses it.
- The spinner characters and speed (`src/loadingAnimation.py:13` and `src/loadingAnimation.py:19`). They change only the look.

## What you see on an error

```
Config error: /home/user0/dev_env/Password_Generator/config.json: defaultLength must be a whole number of 1 or more, got "64"

Example of a correct config.json:
{
  "defaultLength": 64,
  "recommendedEntropyBits": 256,
  "specialCharacters": "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~"
}

Press Enter to close.
```

- The program makes no password, and it ends with exit code 1.
- "Press Enter to close." shows only in a terminal window. Without it, the window of a double-clicked `.exe` closes before you can read the error.
- The example values are in `src/config.py`, but only as text for this message. The program never uses them as settings.

## Checklist: Claude

- [x] 1. Create branch `feat/config-json` from `origin/main`, and write this plan.
- [x] 2. Add `config.json` and `src/config.py`.
- [x] 3. Change `src/passwordGenerator.py`, and keep its Windows line endings.
- [x] 4. Change `.github/workflows/build.yml:40-46` and `README.md`.
- [x] 5. Run the tests below.

## Checklist: Sean

- [ ] 6. Commit and push the branch. Both `build` jobs in the Actions tab must be green.
- [ ] 7. Merge into `main`. After the commit from GitHub's bot, run `git pull` on `main`.

## Tests on this computer

1. Try 26 missing or wrong `config.json` files, for example broken JSON, `0`, `"64"`, `64.5`, and `true`. Each one must show the path, the reason, and the example. Each one must end with exit code 1 and no password.
2. Save the printed example as `config.json`. The program must work with it.
3. Change each setting. The program must follow the change, also from another folder and through a symbolic link.
4. Use the new `config.json` with the 12 inputs from "Expected end-to-end output" (last section of this file). The output must be the same as today.
5. Run the workflow schema check. It must show `schema errors: 0`.

Tests 1 to 3 run on the Python script and on a local Linux build. The exact code below already passed all five tests in a temporary copy (2026-12-25). Step 5 repeats them on the real files.

## Unknown until it runs

- The Windows file. This computer cannot build it, so the push in step 6 tests it.
- "Press Enter to close." after a double-click on Windows. It works in a Linux terminal.

## Facts behind the design

1. **Folder.** A one-file build unpacks into a temporary folder, and `__file__` points there. So a built program must use the folder of `sys.executable`, which is the real file, even after a start through a symbolic link. Source: https://github.com/pyinstaller/pyinstaller/blob/v6.22.3/doc/runtime-information.rst?plain=1#L17-L22, and lines 150-162 of the same file.
2. **Encoding.** `json.loads` takes bytes and finds UTF-8 or UTF-16 itself, so a file from Windows Notepad works. Source: https://github.com/python/cpython/blob/v3.12.16/Lib/json/__init__.py#L244-L271, and line 341 of the same file.
3. **GitHub build.** The test starts the new program in `dist/` (`.github/workflows/build.yml:42`), and that folder has no `config.json`. Without the `cp` line, the test fails. The upload must then skip that copy, because the `commit` job unpacks the upload over the repo root (`.github/workflows/build.yml:59-61`). Source for the wildcard: https://github.com/actions/upload-artifact/blob/cf430e030ddbb5b0abf93d22962f4752f3646cd9/README.md?plain=1#L184-L196
4. **Line endings.** `src/passwordGenerator.py` has Windows line endings (`git ls-files --eol` shows `crlf`). The edit keeps them, so the diff shows only the changed lines.
5. **Repeated characters.** `src/passwordGenerator.py:61` calculates the entropy from the number of characters in the set. A repeated character, for example `"!!"`, would make that number too high. So the program removes repeats.

## Exact changes

### New file: `config.json`

```json
{
  "defaultLength": 64,
  "recommendedEntropyBits": 256,
  "specialCharacters": "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~"
}
```

### New file: `src/config.py`

```python
import json
import string
import sys
from pathlib import Path

# Only the error message shows these values. The program never uses them as settings.
exampleSettings = {
    "defaultLength": 64,
    "recommendedEntropyBits": 256,
    "specialCharacters": string.punctuation,
}


class ConfigError(Exception):
    pass


class Config:
    def __init__(self, settings) -> None:
        self.defaultLength = self.getWholeNumber(settings, "defaultLength")
        self.recommendedEntropyBits = self.getWholeNumber(settings, "recommendedEntropyBits")
        self.specialCharacters = self.getText(settings, "specialCharacters")

    def getSetting(self, settings, name):
        if name not in settings:
            raise ConfigError(f"{name} is missing")
        return settings[name]

    def getWholeNumber(self, settings, name):
        value = self.getSetting(settings, name)
        # Not isinstance(): JSON true becomes True, and Python counts True as the number 1.
        if type(value) is not int or value < 1:
            raise ConfigError(f"{name} must be a whole number of 1 or more, got {json.dumps(value)}")
        return value

    def getText(self, settings, name):
        value = self.getSetting(settings, name)
        if not isinstance(value, str) or value == "":
            raise ConfigError(f"{name} must be text with 1 or more characters, got {json.dumps(value)}")
        return value


def getConfigFolder():
    if getattr(sys, "frozen", False):
        # A built program unpacks into a temporary folder, and __file__ points there.
        return Path(sys.executable).parent
    # The script is in src/, and config.json is one folder above it.
    return Path(__file__).resolve().parent.parent


def readSettings(path):
    try:
        # json.loads detects the encoding of bytes, so a file from Windows Notepad works too.
        settings = json.loads(path.read_bytes())
    except OSError as e:
        raise ConfigError(e.strerror) from None
    except ValueError as e:
        raise ConfigError(f"not valid JSON: {e}") from None
    if not isinstance(settings, dict):
        raise ConfigError("the settings must be inside { }")
    return settings


def loadConfig():
    path = getConfigFolder() / "config.json"
    try:
        return Config(readSettings(path))
    except ConfigError as e:
        example = json.dumps(exampleSettings, indent=2)
        raise ConfigError(f"{path}: {e}\n\nExample of a correct {path.name}:\n{example}") from None
```

### `src/passwordGenerator.py`

The first change, in the build comments, adds the missing `uv run` from the uv section below.

```diff
@@ lines 3-4, build comments
-# linux$ pyinstaller ./src/passwordGenerator.py -F
-# windows> pyinstaller .\src\passwordGenerator.py --onefile
+# linux$ uv run pyinstaller ./src/passwordGenerator.py -F
+# windows> uv run pyinstaller .\src\passwordGenerator.py --onefile
@@ lines 6-12, imports
 import string
+import sys
 import random
 from datetime import datetime
 import secrets
 import asyncio
+from config import ConfigError, loadConfig
 from loadingAnimation import LoadingAnimation
@@ lines 17-23, class PasswordGenerator
     maxGeneratingInterval = 100
-    defaultLen = "64"
-    # The Python secrets docs say 256 bits "is believed" sufficient (as of 2015).
-    recommendedEntropyBits = 256
 
-    def __init__(self) -> None:
-        pass
+    def __init__(self, config) -> None:
+        self.config = config
@@ lines 38-42, parseInput
         if lengthStr.endswith("?"):
-            charset += string.punctuation
+            # set() removes repeats: a repeated character would make the entropy number too high.
+            charset = "".join(set(charset + self.config.specialCharacters))
             lengthStr = lengthStr[:-1]
         if lengthStr == "":
-            lengthStr = self.defaultLen
+            return self.config.defaultLength, charset
@@ lines 64-67, printEntropy
-        if bits >= self.recommendedEntropyBits:
+        if bits >= self.config.recommendedEntropyBits:
             return
-        minLength = math.ceil(self.recommendedEntropyBits / bitsPerChar)
-        print("Warning: under", self.recommendedEntropyBits, "bits. Use", minLength, "or more characters.")
+        minLength = math.ceil(self.config.recommendedEntropyBits / bitsPerChar)
+        print("Warning: under", self.config.recommendedEntropyBits, "bits. Use", minLength, "or more characters.")
@@ line 73, run
-                    """(number = length, default to 64, will include special characters if end with '?'. ^c to exit)\nInput a number and an optional '?': """
+                    f"""(number = length, default to {self.config.defaultLength}, will include special characters if end with '?'. ^c to exit)\nInput a number and an optional '?': """
@@ lines 89-94, main
     try:
-        generator = PasswordGenerator()
+        config = loadConfig()
+    except ConfigError as e:
+        print("Config error:", e)
+        if sys.stdin.isatty():
+            # The window of a double-clicked .exe closes when the program ends.
+            input("\nPress Enter to close.")
+        sys.exit(1)
+    try:
+        generator = PasswordGenerator(config)
         generator.run()
     except Exception as e:
         print("Error: ", e)
```

### `.github/workflows/build.yml`

The `paths` list stays the same. The built programs do not contain `config.json`, so a change in that file starts no build.

```diff
@@ lines 40-46
       - name: Run the new file once
         run: |
+          cp config.json dist/
           echo 20 | ./dist/passwordGenerator | grep "Entropy: 119 bits"
       - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
         with:
           name: ${{ matrix.os }}
-          path: dist/
+          # Not all of dist/: its config.json would overwrite the tracked file in the commit job.
+          path: dist/passwordGenerator*
```

### `README.md`

A new section goes between "run it" and "requirement to compile" (after line 11):

```markdown
## settings
`config.json` holds the settings. Keep it in the same folder as the program. The python script reads the one in the repo root.

| Setting | Meaning |
|---|---|
| `defaultLength` | The password length when you type no number. |
| `recommendedEntropyBits` | The program warns when a password has fewer bits. 256 "is believed" sufficient, as of 2015 ([Python docs](https://docs.python.org/3/library/secrets.html#how-many-bytes-should-tokens-use)). |
| `specialCharacters` | The characters that `?` adds. Write `"` as `\"`, and `\` as `\\`. |

A change works at the next start, without a new build. When `config.json` is missing or wrong, the program stops and shows a correct example.
```

The build section gets one more sentence after "The new file goes to `dist/`." (line 27): "Copy `config.json` there before you run it."

## Review

Items 1 to 5 are done (2026-12-25). Nothing is committed or pushed.

- Files: `config.json` and `src/config.py` are new. `src/passwordGenerator.py`, `.github/workflows/build.yml`, `README.md`, and this file have edits. `git ls-files --eol` still shows `crlf` for `src/passwordGenerator.py`.
- Tests 1 to 3: all 35 checks passed on the Python script. They also passed on `dist/passwordGenerator`, made with the build command from the workflow. 26 checks use missing or wrong files, and 9 use correct files.
- "Press Enter to close.": in a Linux terminal, `dist/passwordGenerator` stayed open after the error. After Enter, it ended with exit code 1.
- Test 4: the old script (`c7b5cf4`) and the new script gave the same output for the 12 inputs. Passwords are random, so the test compares only their length.
- Test 5: `schema errors: 0`. The two lines of the workflow test also ran here: `cp config.json dist/`, and then `echo 20 | ./dist/passwordGenerator | grep "Entropy: 119 bits"`. They printed `Entropy: 119 bits`.
- Until item 7 is done, `passwordGenerator` and `passwordGenerator.exe` in the repo root are the old programs. They ignore `config.json`.
- Not tested on this computer: the Windows file.

---

# Install PyInstaller with uv instead of pip

- Repo: `/home/user0/dev_env/Password_Generator`
- Branch: `feat/uv-sync`, made from `main` at `00c506c` ("build binaries from d791e52…"). Line numbers in this section refer to that commit.
- Request (2026-12-21): "I want to move from direct pip install each required packages, to mise install, then uv sync from pyproject.toml to install all required dependencies for this project. (or can mise install run a uv command to sync?)"
- Status: plan approved on 2026-12-21 ("plan lgtm"), with option 1 below.

## Facts

1. The program uses only the Python standard library (`src/passwordGenerator.py:6-12`, `src/loadingAnimation.py:1-3`). PyInstaller is the only package, and only the build needs it.
2. Today pip installs PyInstaller in the GitHub build (`.github/workflows/build.yml:35`), and `README.md:14` lists "python3, pip, pyinstaller".
3. uv was not installed here (`zsh: command not found: uv`). `mise latest uv` printed `0.14.0`. mise is `2026.12.14`.
4. `uv run` locks and syncs the project before it runs a command. With `--locked`, uv stops with an error when `uv.lock` is out of date. Source: https://github.com/astral-sh/uv/blob/0.14.0/docs/concepts/projects/sync.md#L9-L20
5. `uv.lock` is one cross-platform file, and it belongs in git. Source: https://github.com/astral-sh/uv/blob/0.14.0/docs/concepts/projects/layout.md#L89-L96
6. uv can choose a Python that it downloaded itself. `UV_PYTHON` set to mise's Python prevents that. Source: https://github.com/jdx/mise/blob/v2026.12.14/docs/lang/python.md#L182-L192
7. Without `[build-system]`, uv installs only the dependencies, not the project itself. PyInstaller reads the code from `src/`, as before. Source: https://github.com/astral-sh/uv/blob/0.14.0/docs/concepts/projects/config.md#L104-L107

## Options for "can `mise install` run `uv sync`?"

1. **Two plain commands (chosen):** `mise install`, then `uv sync`. Each tool does one job, and a failed sync stops with an error. The cost is one more command after a clone.
2. **A `postinstall` hook:** `[hooks] postinstall = "uv sync"` in `mise.toml`. `mise install` runs it even when no tool was missing (https://github.com/jdx/mise/blob/v2026.12.14/docs/hooks.md#L215-L216). A failed hook only prints a warning (same file, lines 58-59), and the hook also runs in the GitHub build.

## Checklist: Claude

- [x] 1. Make branch `feat/uv-sync` from the pulled `main`.
- [x] 2. Add `.venv/` to `.gitignore`.
- [x] 3. Run `mise use uv@0.14.0`. Then add `UV_PYTHON = { value = "{{ tools.python.path }}", tools = true }` under `[env]` in `mise.toml`.
- [x] 4. Run `mise exec -- uv init --bare`, `mise exec -- uv add --dev pyinstaller==6.22.3`, and `mise exec -- uv sync`. They make `pyproject.toml`, `uv.lock`, and `.venv`.
- [x] 5. In `.github/workflows/build.yml`, add `pyproject.toml` and `uv.lock` to `paths` (lines 7-10). Replace lines 35-36 with `mise exec -- uv sync --locked` and `mise exec -- uv run pyinstaller src/passwordGenerator.py --onefile`.
- [x] 6. Update the build steps in `README.md:13-22`.
- [x] 7. Run the tests below.

## Checklist: Sean

- [x] 8. Commit and push the branch. The two `build` jobs in the Actions tab must be green, Windows included.
- [x] 9. Merge into `main`. GitHub builds again and commits both files.

## Tests on this computer

1. `mise exec -- printenv UV_PYTHON` shows the mise Python, and `.venv/pyvenv.cfg` points to the same Python.
2. `uv.lock` pins `pyinstaller` 6.22.3 and also lists the packages that PyInstaller needs only on Windows.
3. `mise exec -- uv sync --locked` ends without an error. GitHub runs the same command.
4. `mise exec -- uv run pyinstaller src/passwordGenerator.py --onefile` builds `dist/passwordGenerator`. Then `echo 20 | ./dist/passwordGenerator` must show `Entropy: 119 bits`.
5. The workflow passes the schema check, and `git status` shows only the files from this plan.

## Unknown until it runs

- The Windows build with uv and `UV_PYTHON`. Only the branch push tests it.

## Review

Items 1 to 7 are done (2026-12-21). The user committed them in `5248021`.

- `mise use uv@0.14.0` printed "mise ✓ uv@0.14.0" and wrote `uv = "0.14.0"` to `mise.toml`. It made no `mise.lock`.
- Test 1: `mise exec -- printenv UV_PYTHON` printed `/home/user0/.local/share/mise/installs/python/3.12.16`. `.venv/pyvenv.cfg:1` is `home = /home/user0/.local/share/mise/installs/python/3.12.16/bin`. `uv add` printed "Using CPython 3.12.16 interpreter at: /home/user0/.local/share/mise/installs/python/3.12.16/bin/python".
- `uv init --bare` wrote `pyproject.toml` with `name = "password-generator"`, `version = "0.1.0"`, and `requires-python = ">=3.12"`. `uv add` added the `dev` group (`pyproject.toml:7-10`), printed "Resolved 9 packages", and installed 5 packages on Linux.
- Test 2: `uv.lock:60-61` pins `pyinstaller` `6.22.3`. `uv.lock:67` and `uv.lock:69` list `pefile` and `pywin32-ctypes` with `sys_platform == 'win32'`.
- Test 3: `mise exec -- uv sync --locked` printed "Resolved 9 packages in 0.85ms" and "Checked 5 packages in 0.11ms", with no error.
- Test 4: the build log shows "PyInstaller: 6.22.3", "Python environment: /home/user0/dev_env/Password_Generator/.venv", the mise `libpython3.12.so.1.0`, and "Build complete!". `echo 20 | ./dist/passwordGenerator` printed `Entropy: 119 bits`.
- Test 5: the schema check printed `schema errors: 0`, with `pyproject.toml` and `uv.lock` in the trigger paths. `git status` shows only the files from this plan, plus `secure-random-handoff.md`.
- Not changed: the comment at `src/passwordGenerator.py:3-4` still shows `pyinstaller` without `uv run`. It was not in the approved file list.
- Not tested on this computer: the Windows build with uv and `UV_PYTHON`.

Items 8 and 9 are done (2026-12-21). Pull request 1 is merged in `6399d37`. Then `github-actions[bot]` pushed `c7b5cf4` "build binaries from 6399d37…". The `commit` job starts only after both build jobs pass (`.github/workflows/build.yml:53`), so the Windows build with uv works.

---

# Ready-to-run files after `git clone` or `git pull`

- Repo: `/home/user0/dev_env/Password_Generator`
- Branch: `feat/clean-up-and-anymation-improvements`
- Base commit: `e235c07` ("removed old exe, updated mise, updated readme"). Line numbers in this section refer to that commit.
- Request (2026-12-20): "I still want to build it, so when I clone/pull it I have exe ready for me to use."
- Status: option 1 approved on 2026-12-20 ("sounds good to me, set up optino 1").

## Goal

After `git clone` or `git pull` on `main`, the repo root holds two files that match the source:

- `passwordGenerator` for Linux
- `passwordGenerator.exe` for Windows

## Facts

1. PyInstaller builds only for the system it runs on, so this Linux computer makes a Linux file and not an `.exe`. Source: https://pyinstaller.org/en/stable/usage.html, "Supporting Multiple Operating Systems": "you must install PyInstaller on each platform and bundle your app separately on each."
2. The local Linux build works. `passwordGenerator` (11,230,768 bytes, 2026-12-20 09:00) gave the right output for `20`, `0`, `abc`, `?`, and an empty line. It ended with `EXIT=0`.
3. The local Linux build also fits older Linux systems, because it needs only `GLIBC_2.17` or newer. GLIBC is the C library that Linux programs use. Check: `objdump -p` on `passwordGenerator`, `libpython3.12.so.1.0`, and `lib-dynload/*.so` from the mise Python 3.12.16.
4. GitHub blocks files larger than 100 MiB and recommends repos "ideally less than 1 GB". Source: https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github

## Options

1. **GitHub builds both files (recommended).** Each code change on `main` gives two new files, built from that exact source. The repo grows by about 20 MB per build, and you run `git pull` before your next push to `main`.
2. **You build by hand.** It needs no automation, and the Linux file is ready after one commit. You get no `.exe` without a Windows PC, and you must rebuild after each code change.

The 20 MB is 11,230,768 bytes (Linux file) plus 9,436,236 bytes (the old `.exe`, removed in `e235c07`). GitHub Releases do not fit the request, because a release file does not arrive with `git clone`.

## How option 1 works

1. A push that changes `src/`, `mise.toml`, or the workflow file starts one build on Linux and one on Windows.
2. Each system runs its new file once with the input `20` and checks for `Entropy: 119 bits`.
3. Only on `main`, a second job commits both files to the repo root. Other branches get the test but no commit, so branches never conflict on binary files.
4. The commit from GitHub starts no new build. Source: https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow: "if a workflow run pushes code using the repository's `GITHUB_TOKEN`, a new workflow will not run".
5. GitHub reads `mise.toml`, so it uses the same Python 3.12 builds as this computer. PyInstaller is pinned to `6.22.3`, the version on this computer.

## Safety choices

- Each action is pinned to a full commit SHA, so a moved tag cannot change the code that runs. Source: https://docs.github.com/en/actions/reference/security/secure-use, "Pin actions to a full-length commit SHA".
- The build job can only read the repo. Only the commit job can write to it.
- `jdx/mise-action` is the only action that GitHub did not make. The owner of mise publishes it, and this computer already runs mise.
- `ubuntu-22.04` is not used, because GitHub stops supporting it on April 17, 2027. Source: https://github.com/actions/runner-images/issues/14254

## Checklist: Claude

- [x] 1. Add `.github/workflows/build.yml` (full text below).
- [x] 2. Add `build/`, `dist/`, and `*.spec` to `.gitignore`. PyInstaller writes them again on each build.
- [x] 3. Update `README.md`: say which file to run, and remove `--distpath` from the build commands (`README.md:10-11`). A local test build then goes to `dist/` and cannot overwrite the committed files. Update the same commands in `src/passwordGenerator.py:3-4`.
- [x] 4. Move the untracked `passwordGenerator` in the repo root to the trash. If it stays, `git pull` on `main` stops, because git does not overwrite untracked files. Test 1 puts the same program in `dist/`.
- [x] 5. Run the tests below.

## Checklist: Sean

- [x] 6. Commit and push this branch. The "Actions" tab on GitHub must show two green build jobs.
- [x] 7. Merge the branch into `main`. GitHub builds again and commits both files.
- [x] 8. Run `git pull` on `main`. Both files are then in the repo root.

## Workflow file: `.github/workflows/build.yml`

```yaml
name: Build binaries

on:
  push:
    # Path filters do not apply to tag pushes, so this allows branch pushes only.
    branches: ["**"]
    paths:
      - src/**
      - mise.toml
      - .github/workflows/build.yml

permissions:
  contents: read

# A newer push cancels the older run, so an old build never replaces a newer one.
concurrency:
  group: build-${{ github.ref }}
  cancel-in-progress: true

jobs:
  build:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - uses: jdx/mise-action@409a78585f16b1cb5a75497118d8054c35839b01 # v5.6.2
        with:
          # The action's README says to turn the cache off in jobs that publish files.
          cache: false
      - run: mise exec -- python -m pip install pyinstaller==6.22.3
      - run: mise exec -- python -m PyInstaller src/passwordGenerator.py --onefile
      - name: Run the new file once
        run: |
          echo 20 | ./dist/passwordGenerator | grep "Entropy: 119 bits"
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: ${{ matrix.os }}
          path: dist/
          if-no-files-found: error
          retention-days: 1

  commit:
    # Only main stores the files, so branches never conflict on them.
    if: github.ref == 'refs/heads/main'
    needs: build
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with:
          merge-multiple: true
      - name: Commit the files
        run: |
          # The artifact upload resets every file to mode 644.
          chmod +x passwordGenerator
          git add passwordGenerator passwordGenerator.exe
          if git diff --cached --quiet; then
            echo "The files did not change."
            exit 0
          fi
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git commit -m "build binaries from $GITHUB_SHA"
          # main can move during the build, for example by a README change.
          git pull --rebase
          git push
```

## Tests on this computer

1. Run the PyInstaller command from the workflow. Then `echo 20 | ./dist/passwordGenerator` must show `Entropy: 119 bits`.
2. Parse the workflow file as YAML.
3. Run the git steps of the commit job in a throwaway copy with a local remote. The Linux file must have mode `100755`, which means "executable". A second run with the same files must end without an error.
4. `git status` must show only the files from this plan, plus `secure-random-handoff.md`.

## Unknown until it runs

- The Windows build. This computer cannot test it, so the first push tests it.
- Windows Defender. It may block the new `.exe`, as `README.md:14-15` already says.
- The cost. A public repo pays nothing. A private repo on GitHub Free has $12 of build time per month, at $0.006 (Linux) and $0.010 (Windows) per minute. Source: https://docs.github.com/en/billing/concepts/product-billing/github-actions

## Review

Items 1 to 5 are done (2026-12-20). The user committed them in `d791e52`.

- Test 1: the PyInstaller command built `dist/passwordGenerator` (11,229,480 bytes). It showed `Entropy: 119 bits` for `20`. The output for `0`, `abc`, `?`, and an empty line was also right, with `EXIT=0`.
- Test 2 found an error in the first version of the workflow: "mapping values are not allowed here", line 38. The colon in `"Entropy: 119 bits"` is not allowed in a one-line `run:`, so that step now uses `run: |`. After the fix, a check against the public workflow schema (https://github.com/SchemaStore/schemastore, `src/schemas/json/github-workflow.json`) showed `schema errors: 0`.
- Test 3: the commit steps ran in a throwaway copy and ended with `ALL TESTS PASSED` and `EXIT=0`. `main` moved during that test, and the push still worked. The Linux file has mode `100755`. The second run printed "The files did not change."
- Test 4: `git status` shows only the files from this plan, plus `secure-random-handoff.md`.
- One addition to the plan: `branches: ["**"]`. Without it, each tag push also starts a build. Source: https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow, "Path filters are not evaluated for pushes of tags."
- Not tested here: the Windows build and the two `git config` lines. The settings on this computer block `git config` for Claude, so test 3 set the same name with environment variables. The two lines come from https://github.com/actions/checkout, "Push a commit using the built-in token".

Items 6 and 7 are done (2026-12-20). Item 8 is done (2026-12-21): local `main` is at `00c506c`, and `ls -l` shows `passwordGenerator` (executable, 11,230,280 bytes) and `passwordGenerator.exe` (9,897,422 bytes) in the repo root.

- The user pushed the branch, merged it into `main` (fast-forward to `d791e52`), and pushed `main`.
- GitHub then pushed `00c506c` "build binaries from d791e52…" as `github-actions[bot]`: https://github.com/SeanBailey777/Password_Generator/commit/00c506cd202226f965ddb5578f59ea7bc8b47e27. Its commit time is 1 minute 40 seconds after the commit time of `d791e52`.
- The `commit` job starts only after both build jobs pass (`.github/workflows/build.yml:50`, `needs: build`). So the Windows build and its test passed too. The bot author name shows that the two `git config` lines worked.
- `git ls-tree -l origin/main`: `passwordGenerator` has mode `100755` (11,230,280 bytes). `passwordGenerator.exe` has mode `100644` (9,897,422 bytes).
- The GitHub-built Linux file ran on this computer and showed `Entropy: 119 bits` for `20`.
- Not checked: the build run on the branch, and the `.exe` on a Windows computer.

---

# Input check for the password length

- Repo: `/home/user0/dev_env/Password_Generator`
- Branch: `feat/clean-up-and-anymation-improvements`
- Base commit: `b345b6f` ("cleaned up"). Line numbers in "Problem" refer to `src/passwordGenerator.py` at that commit.
- Request (2026-10-26): "implement the input check improvement. I prefer guard clause with early exit."
- Status: plan approved in plan mode on 2026-10-26.

## Problem at `b345b6f`

1. Input `0` or `-5` prints an empty password and no error, because `range(length)` is empty (`src/passwordGenerator.py:45-46`).
2. Input `abc` raises in `int()` (`src/passwordGenerator.py:45`) after `animation.start()` (`src/passwordGenerator.py:38`). `animation.stop()` (`src/passwordGenerator.py:47`) never runs, so the spinner keeps printing.
3. Input `?` alone becomes `""`, and `int("")` raises (`src/passwordGenerator.py:42-45`). The prompt promises a default of 128 with special characters (`src/passwordGenerator.py:36`).
4. At the end of input, `except Exception` (`src/passwordGenerator.py:49`) catches `EOFError` and prompts again. With piped input this never ends.
5. Ctrl-C during a long generation skips `animation.stop()`. The spinner thread is not a daemon (`src/loadingAnimation.py:25`), so the process cannot exit.
6. No strength is shown.

## Decisions (approved)

1. Warn, do not block, below 256 bits. Source: https://docs.python.org/3/library/secrets.html, section "How many bytes should tokens use?": "As of 2015, it is believed that 32 bytes (256 bits) of randomness is sufficient". `/usr/lib/python3.14/secrets.py:31` has `DEFAULT_ENTROPY = 32` (bytes).
2. `?` counts only at the end. `?` alone means 128 characters plus `string.punctuation`.
3. Spaces around the input are ignored.
4. End of input exits the program.
5. The spinner always stops (`finally`), also on Ctrl-C.

## Checklist

- [x] 1. Add `import math` and the constant `recommendedEntropyBits = 256` with a why-comment.
- [x] 2. Add `parseInput(inputStr)` returning `(length, charset)`. Guard clauses raise `ValueError`. Messages quote the typed input.
- [x] 3. Add `generatePassword(length)`. The spinner stops in `finally`.
- [x] 4. Add `printEntropy(length)`. A guard clause returns early. Comma-style `print`, like `src/passwordGenerator.py:50`.
- [x] 5. Change `run()`: parse first; `except EOFError` prints a newline and returns; `except ValueError` prints `Invalid input: <reason>`; keep `except Exception`.
- [x] 6. Verify: end-to-end piped run matches the table below, with `EXIT=0`.
- [x] 7. Verify: `python3 -B -c` length and character assertions print `ok`.
- [x] 8. Verify: `git diff` touches only `src/passwordGenerator.py`; `git status` shows no `__pycache__`.

## Expected end-to-end output

Command, from the repo root:

```
printf '%s\n' 20 0 -5 abc 'abc?' '?' '1?2' 42 43 '39?' '40?' '' | timeout 10 python3 -B src/passwordGenerator.py ; echo "EXIT=$?"
```

| Input | Must show |
|---|---|
| `20` | `Entropy: 119 bits`, then `Warning: under 256 bits. Use 43 or more characters.` |
| `0` | `Invalid input: length must be 1 or more, got 0` |
| `-5` | `Invalid input: length must be 1 or more, got -5` |
| `abc` | `Invalid input: 'abc' is not a whole number` |
| `abc?` | `Invalid input: 'abc?' is not a whole number` |
| `?` | `Entropy: 838 bits`, no warning |
| `1?2` | `Invalid input: '1?2' is not a whole number` |
| `42` | `Entropy: 250 bits`, then the warning with `Use 43` |
| `43` | `Entropy: 256 bits`, no warning |
| `39?` | `Entropy: 255 bits`, then the warning with `Use 40` |
| `40?` | `Entropy: 262 bits`, no warning |
| empty line | `Entropy: 762 bits`, no warning |
| end | `EXIT=0`. `124` means a loop or the spinner did not stop. |

Math: bits = length × log2(charset size). log2(62) ≈ 5.9542 and log2(94) ≈ 6.5546. The display uses `math.floor`, so `39?` (255.63 bits) shows 255, not 256.

## Not in this change

1. Unused lines 7, 8, 10, 16, and 21-26 at `b345b6f` (the `random`, `datetime`, `asyncio` imports, `maxGeneratingInterval`, and the sleep helpers). The user kept them in `b345b6f`; deleting them is the user's decision.
2. Spinner internals (`src/loadingAnimation.py:28-32`): `stop()` does not wait for the thread, so a late `Loading x` frame can print after "Loading complete". This belongs to the animation work the branch is named for.
3. A maximum length: it needs a number from the user.

## Review

Done on 2026-10-26. Not committed.

- Code: only `src/passwordGenerator.py` changed. New `parseInput`, `generatePassword`, and `printEntropy`; `run()` calls them. New `import math` and `recommendedEntropyBits = 256`.
- Step 6, end to end: every row of the table matched, and the run ended with `EXIT=0`. The password for `20` had 20 characters.
- Step 7: the assertion check printed `ok`.
- Step 8: `git diff` changed only `src/passwordGenerator.py`. `git status` showed no `__pycache__`. Untracked: `secure-random-handoff.md` and `tasks/`.
- Extra, Ctrl-C during generation: two tests raised `KeyboardInterrupt` inside `generatePassword(...)`. One used a stub that raises after 1000 characters. The other used a real SIGINT that the process sent to itself after 1 second. Both printed "Loading complete", and `threading.active_count()` was 1 afterwards, so the spinner thread ended.
- Not possible in this sandbox: a Ctrl-C sent by `timeout -s INT`. Even `timeout -k 5 -s INT 2 python3 -c "import time; time.sleep(10)"` ended with `EXIT=137` and no traceback. Cause: Unknown — not in captured output. `/proc/self/status` shows `SigBlk: 0000000000000000` and `SigIgn: 0000000000000000`, so the shell does not block or ignore SIGINT.
- Manual check by the user: passed, reported on 2026-12-20. The user ran `python3 src/passwordGenerator.py`, typed `10000000000000000`, and pressed Ctrl-C during the generation. Output: "Loading complete", a `KeyboardInterrupt` traceback through `src/passwordGenerator.py:55`, and then the shell prompt.
