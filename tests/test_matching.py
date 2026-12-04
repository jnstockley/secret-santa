import pytest


def test_parse_households_normalizes_email_addresses(app):
    assert app.parse_households(
        '[[" Alice@example.test ", "BOB@example.test"], ["Carol@example.test"]]'
    ) == {
        "alice@example.test": 0,
        "bob@example.test": 0,
        "carol@example.test": 1,
    }


@pytest.mark.parametrize("value", ["", "  ", "[]"])
def test_parse_households_accepts_empty_configuration(app, value):
    assert app.parse_households(value) == {}


@pytest.mark.parametrize(
    "value", ['{"alice@example.test": 1}', "[[]]", '[[" "]]', "[[1]]"]
)
def test_parse_households_rejects_invalid_groups(app, value):
    with pytest.raises(app.DrawError, match="HOUSEHOLDS must be a JSON list"):
        app.parse_households(value)


def test_find_assignments_revisits_multiple_prior_pairings(app):
    assert app.find_assignments([0, 1, 2], {0: [1, 2], 1: [2, 0], 2: [1]}) == {
        0: 2,
        1: 0,
        2: 1,
    }


def test_find_assignments_rejects_conflicting_choices(app):
    with pytest.raises(app.DrawError, match="No valid Secret Santa draw"):
        app.find_assignments([0, 1, 2], {0: [2], 1: [2], 2: [0, 1]})
