def add_two(value: int) -> int:
    """Return the integer two greater than value."""
    return value + 2


if __name__ == "__main__":
    assert add_two(0) == 2
    assert add_two(-2) == 0
    assert add_two(40) == 42
    assert add_two(1) == 3
