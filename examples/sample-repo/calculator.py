"""Tiny sample module for the 30-second agent-kit demo."""


def add(a: int, b: int) -> int:
    return a + b


def safe_divide(a: float, b: float) -> float:
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b
