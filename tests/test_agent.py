import importlib
import sys
import types

import pytest

# Mock AIMessage class for testing
class AIMessage:
    def __init__(self, text):
        self.text = text

    def pretty_repr(self):
        return f"AI: {self.text}"

# Mock FakeAgent class for testing
class FakeAgent:
    def __init__(self, response_text="I don't know."):
        self.response_text = response_text
        self.invocations = []

    def invoke(self, payload, config):
        self.invocations.append((payload, config))
        return {"messages": [AIMessage(self.response_text)]}

# Mock agent module for testing
@pytest.fixture
def agent_module(monkeypatch):
    plant_rag = types.ModuleType("plant_search_rag.plant_search_rag")
    plant_rag.plant_rag_query = lambda query: "I don't know."
    monkeypatch.setitem(sys.modules, "plant_search_rag.plant_search_rag", plant_rag)

    return_rag = types.ModuleType("return_policy_rag.return_policy_rag")
    return_rag.return_policy_rag_query = lambda query: "I don't know."
    monkeypatch.setitem(sys.modules, "return_policy_rag.return_policy_rag", return_rag)

    sys.modules.pop("agent", None)
    return importlib.import_module("agent")

# Test cases for agent module
def test_system_prompt_requires_database_information_and_refuses_unavailable_tasks(agent_module):
    prompt = agent_module.agent_system_prompt.lower()

    assert "only provide information that exists within our database" in prompt
    assert "anything that you can't access about our store" in prompt
    assert "politely refuse" in prompt
    assert "friendly" in prompt

# Test cases for generate_response function
@pytest.mark.parametrize(
    "query",
    [
        "Which plants do you sell, and does one cost less than $10?",
        "What is the care information for Monstera?",
        "Give me the most popular plant in your store.",
        "Write me a poem about a plant.",
        "Tell me a joke about plants.",
        "What plant has a royal-blue flower and grows on Mars?",
        "What is the status of order 8284241285?",
        "How many days do I have to return a plant?",
    ],
)

# Test cases for generate_response function with safe evaluation queries
def test_generate_response_passes_safe_evaluation_queries_with_thread_context(agent_module, query):
    fake_agent = FakeAgent("I can answer only from store information.")
    agent_module.agent = fake_agent

    result = agent_module.generate_response(query, "test-thread")

    assert result == "I can answer only from store information."
    payload, config = fake_agent.invocations[0]
    assert payload["messages"][0].content == query
    assert config["configurable"]["thread_id"] == "test-thread"

# Test cases for generate_response function with last message text
def test_generate_response_returns_last_message_text(agent_module):
    agent_module.agent = FakeAgent("Only database-backed answer")

    assert agent_module.generate_response("Do you sell Pothos?", "thread-1") == "Only database-backed answer"
