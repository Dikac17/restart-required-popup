"""Restart Required to Update: The Honest One-Line Popup.

Writes one brutally honest restart popup line to /output/entry.txt.
Standard library only. No input is read, no network is used.
"""

import os
import tempfile
import unicodedata

LINE = (
    "Your PC will restart in 5 minutes to install updates. "
    "That report due in 4 minutes? Bold of you to assume."
)

OUTPUT_DIR = "/output"
OUTPUT_PATH = os.path.join(OUTPUT_DIR, "entry.txt")
MAX_CHARS = 199


def validate(text):
    """Check the entry against the competition gate."""
    if not isinstance(text, str):
        raise TypeError("entry must be a string")
    if not text or not text.strip():
        raise ValueError("entry must not be empty or only whitespace")
    if len(text) != len(text.strip()):
        raise ValueError("entry must not start or end with whitespace")
    if "\n" in text or "\r" in text or "\t" in text:
        raise ValueError("entry must be a single line without newline, carriage return, or tab")
    for ch in text:
        if unicodedata.category(ch).startswith("C"):
            raise ValueError(
                "entry must not contain control characters (found U+%04X)" % ord(ch)
            )
    if len(text) > MAX_CHARS:
        raise ValueError(
            "entry is %d characters, over the %d limit" % (len(text), MAX_CHARS)
        )
    text.encode("utf-8")  # raises if the text is not valid UTF-8
    return text


def _sync_directory(directory):
    """Best-effort fsync of a directory entry.

    Some platforms cannot open or fsync a directory; a failure here must
    not turn an otherwise successful write into an error.
    """
    try:
        dir_fd = os.open(directory, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(dir_fd)
    except OSError:
        pass
    finally:
        os.close(dir_fd)


def verify_written(text, path=OUTPUT_PATH):
    """Read the file back and require it to be byte-identical to the text."""
    with open(path, "rb") as handle:
        data = handle.read()
    if data != text.encode("utf-8"):
        raise ValueError("written entry does not match validated text")


def write_entry(text, path=OUTPUT_PATH):
    """Write text atomically: temp file in the same directory, fsync, rename."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    directory = os.path.dirname(path)
    fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".entry-", suffix=".tmp")
    renamed = False
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(text.encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
        renamed = True
        os.chmod(path, 0o644)
    finally:
        # Clean up the temp file on every failure path; once renamed there
        # is nothing left to remove.
        if not renamed:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
    # Sync the directory entry so the rename itself is durable.
    _sync_directory(directory)
    # Read the result back and verify it byte-for-byte.
    verify_written(text, path)


def main():
    write_entry(validate(LINE))


if __name__ == "__main__":
    main()
