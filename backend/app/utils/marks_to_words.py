"""Number-to-words converter for Indian English.

Converts marks to words for the front-page marks grid,
e.g. 42 → "Forty-two", 99.5 → "Ninety-nine and a half".
"""


_ONES = [
    "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
    "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
    "Seventeen", "Eighteen", "Nineteen",
]

_TENS = [
    "", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety",
]


def _int_to_words(n: int) -> str:
    if n < 0:
        return "Minus " + _int_to_words(-n)
    if n == 0:
        return "Zero"
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + ("-" + _ONES[n % 10].lower() if n % 10 else "")
    if n < 1000:
        rest = _int_to_words(n % 100)
        return _ONES[n // 100] + " Hundred" + (" and " + rest if n % 100 else "")
    if n < 100000:
        # Indian numbering: thousands up to 99
        rest = _int_to_words(n % 1000)
        return _int_to_words(n // 1000) + " Thousand" + (", " + rest if n % 1000 else "")
    return str(n)  # Fallback for very large numbers


def marks_to_words(value: float) -> str:
    """Convert a marks value to Indian English words.
    
    Half-mark increments are common in Indian exams:
      42   → "Forty-two"
      99.5 → "Ninety-nine and a half"
      0.5  → "Half"
      0    → "Zero"
    """
    if value < 0:
        return "Minus " + marks_to_words(-value)

    integer_part = int(value)
    decimal_part = round(value - integer_part, 1)

    if decimal_part == 0.0:
        return _int_to_words(integer_part)
    elif decimal_part == 0.5:
        if integer_part == 0:
            return "Half"
        return _int_to_words(integer_part) + " and a half"
    else:
        # For non-0.5 decimals, show as "X point Y"
        return f"{_int_to_words(integer_part)} point {str(decimal_part)[2:]}"
