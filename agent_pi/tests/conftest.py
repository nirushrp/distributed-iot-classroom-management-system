import pytest
from datetime import datetime, timedelta

@pytest.fixture
def user_token():
    return "valid.user.token"

@pytest.fixture
def security_token():
    return "valid.security.token"

@pytest.fixture
def future_date():
    return (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
