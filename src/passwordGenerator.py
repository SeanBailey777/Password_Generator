# Author: Sean Bailey
# 210216
# linux$ uv run pyinstaller ./src/passwordGenerator.py -F
# windows> uv run pyinstaller .\src\passwordGenerator.py --onefile

import math
import string
import sys
import random
from datetime import datetime
import secrets
import asyncio
from config import ConfigError, loadConfig
from loadingAnimation import LoadingAnimation

class PasswordGenerator:
    characters = string.ascii_letters + string.digits
    charset = characters
    maxGeneratingInterval = 100

    def __init__(self, config) -> None:
        self.config = config
    
    async def asyncioSleepMilliseconds(self, milliseconds):
        await asyncio.sleep(milliseconds / 1000)

    def sleepMilliseconds(self, milliseconds):
        asyncio.run(self.asyncioSleepMilliseconds(milliseconds))

    def getSecretChar(self):
        return secrets.choice(self.charset)

    def parseInput(self, inputStr):
        inputStr = inputStr.strip()
        lengthStr = inputStr
        charset = self.characters
        if lengthStr.endswith("?"):
            # set() removes repeats: a repeated character would make the entropy number too high.
            charset = "".join(set(charset + self.config.specialCharacters))
            lengthStr = lengthStr[:-1]
        if lengthStr == "":
            return self.config.defaultLength, charset
        try:
            length = int(lengthStr)
        except ValueError:
            raise ValueError(f"{inputStr!r} is not a whole number") from None
        if length < 1:
            raise ValueError(f"length must be 1 or more, got {length}")
        return length, charset

    def generatePassword(self, length):
        animation = LoadingAnimation()
        animation.start()
        try:
            return "".join(self.getSecretChar() for x in range(length))
        finally:
            # The spinner thread is not a daemon: a skipped stop() keeps the process alive.
            animation.stop()

    def printEntropy(self, length):
        bitsPerChar = math.log2(len(self.charset))
        bits = length * bitsPerChar
        print("Entropy:", math.floor(bits), "bits")
        if bits >= self.config.recommendedEntropyBits:
            return
        minLength = math.ceil(self.config.recommendedEntropyBits / bitsPerChar)
        print("Warning: under", self.config.recommendedEntropyBits, "bits. Use", minLength, "or more characters.")

    def run(self):
        while True:
            try:
                inputStr = input(
                    f"""(number = length, default to {self.config.defaultLength}, will include special characters if end with '?'. ^c to exit)\nInput a number and an optional '?': """
                )
                length, self.charset = self.parseInput(inputStr)
                randomString = self.generatePassword(length)
                self.printEntropy(length)
                print("\n", randomString, "\n")
            except EOFError:
                # Ctrl-D, or piped input ran out: input() would raise again on every loop.
                print()
                return
            except ValueError as e:
                print("Invalid input:", e, "\n")
            except Exception as e:
                print("An error occurred:", e, "\n")


def main():
    try:
        config = loadConfig()
    except ConfigError as e:
        print("Config error:", e)
        if sys.stdin.isatty():
            # The window of a double-clicked .exe closes when the program ends.
            input("\nPress Enter to close.")
        sys.exit(1)
    try:
        generator = PasswordGenerator(config)
        generator.run()
    except Exception as e:
        print("Error: ", e)


if __name__ == "__main__":
    main()
