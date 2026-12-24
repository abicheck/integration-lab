import pytest

import expect


@pytest.mark.parametrize("triple, bad", [
    (["v", "BREAKING", "BREAKING"], []), (["v", "", "BREAKING"], ["v"]), (["v", "a", "a|b"], []),
    (["v", "", "*"], ["v"]), (["v", "x", "*"], []),
])
def test_triples(triple, bad):
    assert expect.mismatches(triple) == bad


@pytest.mark.parametrize("args", [[], ["name", "actual"]])
def test_an_incomplete_call_is_an_error(args):
    with pytest.raises(SystemExit):
        expect.mismatches(args)
