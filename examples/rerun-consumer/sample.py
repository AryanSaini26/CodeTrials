import pytest


@pytest.fixture
def delivery(request):
    yield
    if request.node.execution_count == 1:
        raise RuntimeError("first cleanup did not complete")


def test_receipt(delivery, request):
    if request.node.execution_count == 1:
        pytest.skip("courier unavailable")
