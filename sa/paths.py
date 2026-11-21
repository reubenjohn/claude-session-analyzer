"""Home printed as ``~`` (UX_PRINCIPLES 3: output never prints the home
directory): a path under it, a project directory name that encodes it, and
free text naming either; ``unhome`` reverses a printed label, so it still
works as a pin."""
import re
from pathlib import Path

HOME_NOTE = "~: your home; a project is its directory, every character but a letter or digit as -"


def tilde(path: Path) -> str:
    """A path under home as ``~/...``: output never prints the home directory."""
    home, text = str(Path.home()), str(path)
    return "~" + text[len(home):] if text == home or text.startswith(home + "/") else text


def _encoded_home() -> str:
    """Home as Claude Code encodes it in a project directory name: every
    character but a letter or digit as ``-``."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(Path.home()))


def home(value: str) -> str:
    """A project name or root-relative locator that starts with the encoded
    home directory, that prefix printed as ``~``; ``unhome`` reverses it, so
    a printed label still works as a pin."""
    prefix = _encoded_home()
    return "~" + value[len(prefix):] if value == prefix or value.startswith(prefix + "-") else value


def unhome(value: str) -> str:
    return _encoded_home() + value[1:] if value == "~" or value.startswith("~-") else value


def home_text(text: str) -> str:
    """Free text (a refusal naming present values) with the encoded home
    prefix and the home path printed as ``~`` where a word starts with them:
    inside another path (``/tmp/x/-home-me-y``) they are no home, and the
    path prints whole, so it pastes."""
    for prefix in (_encoded_home(), str(Path.home())):
        text = re.sub(WORD + re.escape(prefix) + r"(?![A-Za-z0-9])", "~", text)
    return text


WORD = r"(?<![\w./~-])"  # a word's start: not within a path or a name
