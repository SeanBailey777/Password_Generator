# Author: Sean Bailey
# 210216
# linux$ pyinstaller ./passwordGenerator.py -F --dist ./
# windows> pyinstaller .\src\passwordGenerator.py --onefile --distpath .\

import math
import string
import random
from datetime import datetime
import secrets
import asyncio
from loadingAnimation import LoadingAnimation

class PasswordGenerator:
    characters = string.ascii_letters + string.digits
    charset = characters
    maxGeneratingInterval = 100
    defaultLen = "128"
    # The Python secrets docs say 256 bits "is believed" sufficient (as of 2015).
    recommendedEntropyBits = 256

    def __init__(self) -> None:
        pass
    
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
            charset += string.punctuation
            lengthStr = lengthStr[:-1]
        if lengthStr == "":
            lengthStr = self.defaultLen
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
        if bits >= self.recommendedEntropyBits:
            return
        minLength = math.ceil(self.recommendedEntropyBits / bitsPerChar)
        print("Warning: under", self.recommendedEntropyBits, "bits. Use", minLength, "or more characters.")

    def run(self):
        while True:
            try:
                inputStr = input(
                    """(number = length, default to 128, will include special characters if end with '?'. ^c to exit)\nInput a number and an optional '?': """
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
        generator = PasswordGenerator()
        generator.run()
    except Exception as e:
        print("Error: ", e)


if __name__ == "__main__":
    main()
