import os
import sys
import types

os.environ.setdefault("AGENT_LLM_MODEL", "test-agent-model")
os.environ.setdefault("RAG_LLM_MODEL", "test-rag-model")
os.environ.setdefault("EMBEDDING_MODEL", "test-embedding-model")
os.environ.setdefault("BASE_API_URL", "https://plant-store.test")
os.environ.setdefault("GEMINI_API_KEY", "test-api-key")


# These minimal implementations keep unit tests isolated from network and model services.
try:
    import dotenv  # noqa: F401
except ModuleNotFoundError:
    dotenv_module = types.ModuleType("dotenv")
    dotenv_module.load_dotenv = lambda *args, **kwargs: True
    sys.modules["dotenv"] = dotenv_module


try:
    import langchain  # noqa: F401
except ModuleNotFoundError:
    langchain_module = types.ModuleType("langchain")
    sys.modules["langchain"] = langchain_module

    agents_module = types.ModuleType("langchain.agents")
    agents_module.create_agent = lambda **kwargs: types.SimpleNamespace(invoke=lambda payload, config=None: {"messages": []})
    sys.modules["langchain.agents"] = agents_module

    messages_module = types.ModuleType("langchain.messages")

    class HumanMessage:
        def __init__(self, content):
            self.content = content

    messages_module.HumanMessage = HumanMessage
    sys.modules["langchain.messages"] = messages_module

    tools_module = types.ModuleType("langchain.tools")

    class StubTool:
        def __init__(self, function, description=None):
            self.function = function
            self.description = description
            self.__name__ = function.__name__

        def invoke(self, value):
            if isinstance(value, dict):
                return self.function(**value)
            return self.function(value)

        def __call__(self, *args, **kwargs):
            return self.function(*args, **kwargs)

    def tool(*args, **kwargs):
        description = kwargs.get("description")

        if args and callable(args[0]):
            return StubTool(args[0], description)

        return lambda function: StubTool(function, description)

    tools_module.tool = tool
    sys.modules["langchain.tools"] = tools_module


try:
    import langgraph  # noqa: F401
except ModuleNotFoundError:
    langgraph_module = types.ModuleType("langgraph")
    sys.modules["langgraph"] = langgraph_module

    checkpoint_module = types.ModuleType("langgraph.checkpoint")
    memory_module = types.ModuleType("langgraph.checkpoint.memory")

    class InMemorySaver:
        pass

    memory_module.InMemorySaver = InMemorySaver
    sys.modules["langgraph.checkpoint"] = checkpoint_module
    sys.modules["langgraph.checkpoint.memory"] = memory_module
