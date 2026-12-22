"""The rules: may this caller open a thing with this label? Plain functions, without a network and without a clock."""
from larkspur.security.context import CallerContext
from larkspur.security.labels import Label


def why_not(who: CallerContext, label: Label | None) -> str | None:
    """The reason for a no, or None for a yes. It never says whether the thing exists."""
    if who.purpose and who.purpose not in who.cleared_for:
        return f"you aren't cleared for the purpose {who.purpose!r}"
    if label is None:
        return "this address isn't on our map"
    if label.sensitivity == "open" or label.side == who.side:
        return None
    if who.side != "advisor":
        return "this belongs to the other side of the deal"
    if label.sensitivity == "internal":
        return None
    if label.sensitivity == "clean-team" and who.purpose in label.purposes:
        return None
    return f"this is for the clean team; it needs a purpose, one of: {', '.join(label.purposes)}"
