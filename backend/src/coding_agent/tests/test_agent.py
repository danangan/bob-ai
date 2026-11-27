import pytest

def add(a, b): return a + b

def test_something():

    result = add(1,1)

    assert result == 2
