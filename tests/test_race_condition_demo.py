
from simulations.race_condition_demo import (
    demonstrate_race_condition,
    demonstrate_protection,
)


def test_unprotected_counter():

    result = demonstrate_race_condition()

    assert result == 1


def test_protected_counter():

    result = demonstrate_protection()

    assert result == 2


def test_protection_preserves_all_updates():

    for _ in range(10):

        assert demonstrate_protection() == 2
