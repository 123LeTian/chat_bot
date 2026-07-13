from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def isolate_application_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep default tests on the isolated test environment regardless of the host shell."""

    monkeypatch.setenv("APP_ENV", "test")
