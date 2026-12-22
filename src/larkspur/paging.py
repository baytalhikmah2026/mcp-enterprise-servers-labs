"""Long lists and long texts, one page at a time."""
import base64
import binascii


def encode_cursor(position: int) -> str:
    """A bookmark for the caller to hand back. What is inside is our business, not theirs."""
    return base64.urlsafe_b64encode(f"after:{position}".encode()).decode()


def decode_cursor(cursor: str) -> int:
    """The position inside one of our bookmarks; ValueError if it isn't ours."""
    try:
        label, _, position = base64.urlsafe_b64decode(cursor.encode()).decode().partition(":")
    except (binascii.Error, UnicodeError):
        raise ValueError("not a cursor") from None
    if label != "after" or not position.isdecimal():
        raise ValueError("not a cursor")
    return int(position)


def one_page(items: list, cursor: str | None, size: int) -> tuple[list, str | None]:
    """The page after `cursor` (the first page without one), and the cursor for the next page or None."""
    start = decode_cursor(cursor) if cursor else 0
    end = start + size
    return items[start:end], encode_cursor(end) if end < len(items) else None


def split_parts(text: str, size: int) -> list[str]:
    """Cut a long text into parts of at most about `size` characters, always at the end of a line."""
    parts, part = [], ""
    for line in text.splitlines(keepends=True):
        if part and len(part) + len(line) > size:
            parts.append(part)
            part = ""
        part += line
    return [*parts, part]
