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

- [ ] 6. Commit and push this branch. The "Actions" tab on GitHub must show two green build jobs.
- [ ] 7. Merge the branch into `main`. GitHub builds again and commits both files.
- [ ] 8. Run `git pull` on `main`. Both files are then in the repo root.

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

Items 1 to 5 are done (2026-12-20). Nothing is committed or pushed.

- Test 1: the PyInstaller command built `dist/passwordGenerator` (11,229,480 bytes). It showed `Entropy: 119 bits` for `20`. The output for `0`, `abc`, `?`, and an empty line was also right, with `EXIT=0`.
- Test 2 found an error in the first version of the workflow: "mapping values are not allowed here", line 38. The colon in `"Entropy: 119 bits"` is not allowed in a one-line `run:`, so that step now uses `run: |`. After the fix, a check against the public workflow schema (https://github.com/SchemaStore/schemastore, `src/schemas/json/github-workflow.json`) showed `schema errors: 0`.
- Test 3: the commit steps ran in a throwaway copy and ended with `ALL TESTS PASSED` and `EXIT=0`. `main` moved during that test, and the push still worked. The Linux file has mode `100755`. The second run printed "The files did not change."
- Test 4: `git status` shows only the files from this plan, plus `secure-random-handoff.md`.
- One addition to the plan: `branches: ["**"]`. Without it, each tag push also starts a build. Source: https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow, "Path filters are not evaluated for pushes of tags."
- Not tested here: the Windows build and the two `git config` lines. The settings on this computer block `git config` for Claude, so test 3 set the same name with environment variables. The two lines come from https://github.com/actions/checkout, "Push a commit using the built-in token".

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
