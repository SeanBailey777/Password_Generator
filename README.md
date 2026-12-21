# Password_Generator

## run it
Clone or pull `main`, and run the file for your system from the repo root:

```shell
linux$ ./passwordGenerator
windows> .\passwordGenerator.exe
```

GitHub builds both files after each code change on `main` (see `.github/workflows/build.yml`).

## requirement to compile:
python3, pip, pyinstaller

## compile to binary

```shell

linux$ pyinstaller ./src/passwordGenerator.py -F
windows> pyinstaller .\src\passwordGenerator.py --onefile
```

The new file goes to `dist/`. Git ignores that folder, so a local build never overwrites the files that GitHub builds.

## False positive
Windows defender may block the compiled binary, execute action restore in the Windows defender.