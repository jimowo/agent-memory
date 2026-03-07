# Agent Memory

A comprehensive memory system implementation for AI agents, based on the research paper ["Rethinking Memory Mechanisms of Foundation Agents in the Second Half: A Survey"](https://arxiv.org/html/2602.06052v3).

## Features

### Core Memory System
- **5 Memory Types**: Sensory, Working, Episodic, Semantic, and Procedural memory
- **Hybrid Storage**: Vector similarity search (ChromaDB) + Graph relationships (NetworkX)
- **Flexible Embeddings**: sentence-transformers, OpenAI, or custom backends
- **Memory Operations**: Store, retrieve, update, compress, and forget
- **Cognitive Layer**: Working memory with capacity limits, sensory buffer for perceptual input

### AI Agents
- **MemoryAugmentedAgent**: Base agent with full memory integration
- **ConversationalAgent**: Personality and relationship memory
- **TaskAgent**: Planning and task execution
- **ToolAgent**: Function calling with automatic tool selection

### LLM Integration
- **Multiple Backends**: OpenAI, Anthropic Claude, Ollama (local)
- **Unified Interface**: Easy switching between providers
- **Async-First**: Built with async/await for performance
- **Type-Safe**: Full type annotations throughout

## Installation

```bash
# Core installation
pip install -e .

# With LLM support (recommended)
pip install -e ".[llm]"

# With development tools
pip install -e ".[all]"

# Individual providers
pip install -e ".[openai]"     # OpenAI API
pip install -e ".[anthropic]"  # Anthropic Claude
pip install -e ".[ollama]"     # Local Ollama
```

## Quick Start

### Basic Memory Usage

```python
import asyncio
from src.models.memory import Memory, MemoryType, Importance
from src.operations.manager import MemoryManager

async def main():
    # Initialize memory manager
    manager = MemoryManager()
    await manager.initialize()

    # Create and store a memory
    memory = Memory(
        id="mem_001",
        type=MemoryType.EPISODIC,
        content="User asked about Python async programming",
        importance=Importance.HIGH
    )
    await manager.store(memory)

    # Retrieve relevant memories
    results = await manager.retrieve("async functions", k=5)
    for result in results:
        print(f"{result.score:.3f}: {result.memory.content}")

    await manager.shutdown()

asyncio.run(main())
```

### Conversational Agent

```python
import asyncio
from src.agents.conversational_agent import ConversationalAgent
from src.llm.openai_client import OpenAIClient
from src.llm.base import LLMConfig

async def main():
    # Configure LLM
    llm_config = LLMConfig(
        model="gpt-4",
        api_key="your-api-key"
    )

    # Create agent
    agent = ConversationalAgent(
        name="Claire",
        personality="warm and friendly"
    )
    agent._llm = OpenAIClient(llm_config)

    await agent.initialize()

    # Chat
    greeting = await agent.greet("user123")
    print(f"Agent: {greeting}")

    response = await agent.chat("My name is Alice")
    print(f"Agent: {response}")

    # Agent remembers user preferences
    profile = await agent.get_user_profile("user123")
    print(f"Learned: {profile}")

    await agent.shutdown()

asyncio.run(main())
```

### Tool-Using Agent

```python
import asyncio
from src.agents.tool_agent import ToolAgent

# Define a tool
async def search_web(query: str) -> dict:
    """Search the web for information."""
    # Implementation here
    return {"results": [...]}

async def main():
    agent = ToolAgent()
    await agent.initialize()

    # Register tool
    agent.register_tool_from_function(
        func=search_web,
        description="Search the web"
    )

    # Agent will automatically use tools when needed
    result = await agent.process("Search for Python tutorials")

    await agent.shutdown()

asyncio.run(main())
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Agent Memory Architecture                │
├─────────────────────────────────────────────────────────────┤
│  Application Layer    │  Conversational | Task | Tool Agents │
├─────────────────────────────────────────────────────────────┤
│  Agent Layer          │  Memory-Augmented Agent (Base)       │
│                       │  LLM Integration (OpenAI/Claude/Ollama)│
├─────────────────────────────────────────────────────────────┤
│  Cognitive Layer      │  Sensory Buffer | Working Memory     │
│  Memory Handlers      │  Episodic | Semantic | Procedural     │
├─────────────────────────────────────────────────────────────┤
│  Operations Layer     │  Memory Manager | Compress | Forget  │
├─────────────────────────────────────────────────────────────┤
│  Storage Layer        │  Vector Store (ChromaDB)            │
│                       │  Graph Store (NetworkX)              │
└─────────────────────────────────────────────────────────────┘
```

## Components

### Memory Types

| Type | Description | Duration | Example |
|------|-------------|----------|---------|
| **Sensory** | Brief perceptual buffer | 2-5 seconds | Video frames, audio chunks |
| **Working** | Active information processing | Capacity limited | Current conversation context |
| **Episodic** | Specific experiences | Long-term | "User asked about X yesterday" |
| **Semantic** | General knowledge | Long-term | "Python uses async/await" |
| **Procedural** | Skills and patterns | Long-term | "Pattern: use async def" |

### LLM Clients

```python
from src.llm.openai_client import OpenAIClient
from src.llm.claude_client import ClaudeClient
from src.llm.ollama_client import OllamaClient
from src.llm.base import LLMConfig

# OpenAI
openai_client = OpenAIClient(LLMConfig(model="gpt-4"))

# Anthropic Claude
claude_client = ClaudeClient(LLMConfig(model="claude-3-5-sonnet-20241022"))

# Ollama (local)
ollama_client = OllamaClient(LLMConfig(
    model="llama2",
    base_url="http://localhost:11434"
))
```

### Agent Types

```python
from src.agents import (
    MemoryAugmentedAgent,
    ConversationalAgent,
    TaskAgent,
    ToolAgent,
)

# Base agent with memory
agent = MemoryAugmentedAgent()

# Conversational agent with personality
chatbot = ConversationalAgent(
    name="Claire",
    personality="warm and empathetic"
)

# Task execution agent
task_agent = TaskAgent(planning_enabled=True)

# Tool-using agent
tool_agent = ToolAgent(auto_tool_call=True)
tool_agent.register_tool_from_function(my_function)
```

## Examples

See the [examples/](examples/) directory:

| Example | Description |
|---------|-------------|
| [basic_usage.py](examples/basic_usage.py) | Core memory operations |
| [agent_demo.py](examples/agent_demo.py) | Simple memory-augmented agent |
| [conversational_agent_demo.py](examples/conversational_agent_demo.py) | Conversational agent with personality |
| [tool_agent_demo.py](examples/tool_agent_demo.py) | Tool-using agent with function calling |
| [complete_agent_demo.py](examples/complete_agent_demo.py) | All agent types demonstration |

## Configuration

```yaml
# config/memory_config.yaml
memory:
  stores:
    vector:
      type: chromadb
      path: ./data/vectors
    graph:
      type: networkx
      path: ./data/graphs

  capacities:
    sensory: 100
    working: 2000
    episodic: 10000
    semantic: 50000

  maintenance:
    auto_compress: true
    compression_threshold: 0.8
    auto_forget: true

llm:
  provider: openai  # openai, claude, ollama
  model: gpt-4
  temperature: 0.7
```

## Development

```bash
# Install with dev dependencies
pip install -e ".[all]"

# Run tests
pytest tests/ -v

# Format code
black src/ tests/

# Type checking
mypy src/
```

## Project Status

### Completed (Phase 1-3)

✅ **Phase 1**: Core Memory System
- Memory data models with all 5 types
- Vector storage (ChromaDB)
- Graph storage (NetworkX)
- Embedding encoder

✅ **Phase 2**: Memory Operations
- MemoryManager (central coordinator)
- Memory compression
- Multiple forgetting strategies
- Episodic/semantic/procedural handlers
- Working memory and sensory buffer

✅ **Phase 3**: AI Agents
- LLM client abstraction (OpenAI, Claude, Ollama)
- MemoryAugmentedAgent base class
- ConversationalAgent with personality
- TaskAgent with planning
- ToolAgent with function calling

### Roadmap

- [ ] Phase 4: Advanced agent features
  - Multi-agent memory systems
  - RL-based memory policies
  - Long-horizon task execution
- [ ] Phase 5: Evaluation
  - Memory quality benchmarks
  - Agent performance metrics
- [ ] Phase 6: Production features
  - Persistent sessions
  - Distributed memory
  - Memory encryption

## Documentation

- [CLAUDE.md](CLAUDE.md) - Implementation guide
- [docs/基础智能体记忆机制调查报告.md](docs/基础智能体记忆机制调查报告.md) - Research analysis (Chinese)

## References

- Paper: [Rethinking Memory Mechanisms of Foundation Agents](https://arxiv.org/html/2602.06052v3)
- ChromaDB: https://docs.trychroma.com/
- Sentence-Transformers: https://www.sbert.net/
- OpenAI API: https://platform.openai.com/docs/
- Anthropic Claude: https://docs.anthropic.com/

## License

MIT
