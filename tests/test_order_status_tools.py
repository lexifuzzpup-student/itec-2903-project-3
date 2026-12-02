from unittest.mock import Mock

import pytest

import tools.order_status_tools as order_status_module

# Mock response class for testing
class Response:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self.json_data = payload

    def json(self):
        return self.json_data

# Test cases for order status tool
def test_get_order_status_calls_ten_digit_order_endpoint(monkeypatch):
    get = Mock(return_value=Response(200, {"order_number": "8284241285", "status": "shipped"}))
    monkeypatch.setattr(order_status_module.requests, "get", get)

    result = order_status_module.get_order_status.invoke({"order_id": 8284241285})

    get.assert_called_once_with("https://plant-store.test/orders/status/8284241285")
    assert result == {"order_number": "8284241285", "status": "shipped"}

# Test cases for order status tool with invalid order IDs
@pytest.mark.parametrize("order_id", [999999999, 10000000000, -8284241285, "8284241285"])
def test_get_order_status_rejects_invalid_order_ids(order_id):
    with pytest.raises(ValueError, match="10-digit"):
        order_status_module.get_order_status.invoke({"order_id": order_id})

# Test cases for order status tool with failed API calls
def test_get_order_status_returns_error_for_failed_api_call(monkeypatch):
    monkeypatch.setattr(order_status_module.requests, "get", Mock(return_value=Response(404, {})))

    result = order_status_module.get_order_status.invoke({"order_id": 8284241285})

    assert result == {"error": "Error calling status API"}
