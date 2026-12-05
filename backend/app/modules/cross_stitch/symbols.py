"""Chart symbols.

Symbols are ordinary characters drawn as embedded-font text (never pictures), so
apps such as Pattern Keeper can read them. Look-alikes are left out
(O/0/o/Q, I/l/1/i/j, x/X/×, and lower-case letters whose capital is already used).
"""

SYMBOLS: tuple[str, ...] = tuple(
    "+×/\\#%@&$?=<>~^*÷§¶±¥£©®ßµØ¤"  # 28 punctuation and Latin-1 signs
    "ABCDEFGHJKLMNPRSTUVWYZ"  # 22 capitals
    "23456789"  # 8 digits
    "abdefghkmnqrty"  # 14 lower case
)

MAX_COLOURS = 60
assert len(SYMBOLS) == len(set(SYMBOLS)) >= MAX_COLOURS


def assign_symbols(n: int) -> list[str]:
    if n > len(SYMBOLS):
        raise ValueError(f"At most {len(SYMBOLS)} colours have symbols; got {n}")
    return list(SYMBOLS[:n])
