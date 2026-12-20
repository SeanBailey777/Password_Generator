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
