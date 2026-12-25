import pytest

from scripts.experimental_study import permutation_test, raw_difference, rows_from


def test_study_parsing_and_difference():
    content = b"treat,re78,marr,nodegree\n0,0,0,1\n1,10,1,0\n"
    rows = rows_from(content, "marr")
    assert len(rows) == 2
    assert raw_difference(rows) == 1
    assert permutation_test(rows, repeats=100) == {"two_sided_p": 1, "repeats": 100, "seed": 42}


def test_study_rejects_missing_arm_and_nonbinary_data():
    with pytest.raises(ValueError, match="Both treatment arms"):
        rows_from(b"treat,re78,marr,nodegree\n0,0,0,1\n", "marr")
    with pytest.raises(ValueError, match="binary"):
        rows_from(b"treat,re78,marr,nodegree\n0,0,2,1\n", "marr")
