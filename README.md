# Password_Generator

## run it
Clone or pull `main`, and run the file for your system from the repo root:

```shell
linux$ ./passwordGenerator
windows> .\passwordGenerator.exe
```

GitHub builds both files after each code change on `main` (see `.github/workflows/build.yml`).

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

The new file goes to `dist/`. Git ignores that folder, so a local build never overwrites the files that GitHub builds.

## False positive
Windows defender may block the compiled binary, execute action restore in the Windows defender.