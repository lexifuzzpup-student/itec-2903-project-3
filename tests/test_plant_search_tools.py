from unittest.mock import Mock

import tools.plant_search_tools as plant_search_module


class Response:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self.json_data = payload

    def json(self):
        return self.json_data


def test_search_plants_by_name_calls_partial_name_endpoint(monkeypatch):
    get = Mock(return_value=Response(200, [{"name": "Bird of Paradise"}]))
    monkeypatch.setattr(plant_search_module.requests, "get", get)

    result = plant_search_module.search_plants_by_name.invoke({"plant_name": "bird"})

    get.assert_called_once_with("https://plant-store.test/search/name", {"name": "bird"})
    assert result == [{"name": "Bird of Paradise"}]


def test_search_plants_by_name_returns_error_string(monkeypatch):
    monkeypatch.setattr(plant_search_module.requests, "get", Mock(return_value=Response(500, {})))

    result = plant_search_module.search_plants_by_name.invoke({"plant_name": "missing"})

    assert result == "Error calling plant price search API"


def test_search_plants_by_price_passes_optional_range(monkeypatch):
    get = Mock(return_value=Response(200, [{"name": "Pothos", "price": 12}]))
    monkeypatch.setattr(plant_search_module.requests, "get", get)

    query = {"min_price": 10, "max_price": 15}
    result = plant_search_module.search_plants_by_price.invoke({"query": query})

    get.assert_called_once_with("https://plant-store.test/search/price", query)
    assert result == [{"name": "Pothos", "price": 12}]


def test_search_plants_by_price_returns_error_string(monkeypatch):
    monkeypatch.setattr(plant_search_module.requests, "get", Mock(return_value=Response(503, {})))

    result = plant_search_module.search_plants_by_price.invoke({"query": {"max_price": 20}})

    assert result == "Error calling plant price search API"
