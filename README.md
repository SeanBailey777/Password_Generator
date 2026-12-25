# Password_Generator

## run it
Clone or pull `main`, and run the file for your system from the repo root:

```shell
linux$ ./passwordGenerator
windows> .\passwordGenerator.exe
```

GitHub builds both files after each code change on `main` (see `.github/workflows/build.yml`).

## settings
`config.json` holds the settings. Keep it in the same folder as the program. The python script reads the one in the repo root.

| Setting | Meaning |
|---|---|
| `defaultLength` | The password length when you type no number. |
| `recommendedEntropyBits` | The program warns when a password has fewer bits. 256 "is believed" sufficient, as of 2015 ([Python docs](https://docs.python.org/3/library/secrets.html#how-many-bytes-should-tokens-use)). |
| `specialCharacters` | The characters that `?` adds. Write `"` as `\"`, and `\` as `\\`. |

A change works at the next start, without a new build. When `config.json` is missing or wrong, the program stops and shows a correct example.

## requirement to compile:
mise. It installs python and uv (see `mise.toml`), and uv installs pyinstaller (see `pyproject.toml` and `uv.lock`).

## compile to binary

```shell
mise install
uv sync
linux$ uv run pyinstaller ./src/passwordGenerator.py -F
windows> uv run pyinstaller .\src\passwordGenerator.py --onefile
```

Run these in a shell where mise is active, or start each command with `mise exec --`.

The new file goes to `dist/`. Copy `config.json` there before you run it. Git ignores that folder, so a local build never overwrites the files that GitHub builds.

## False positive
Windows defender may block the compiled binary, execute action restore in the Windows defender.