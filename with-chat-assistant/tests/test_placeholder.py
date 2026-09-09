"""Pierwszy test istnieje po to, żeby pipeline testowy działał od tury zerowej."""

import wfeed_chat


def test_package_imports():
    assert wfeed_chat.__version__
