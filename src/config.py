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
