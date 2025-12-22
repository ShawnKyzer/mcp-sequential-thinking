# MCP Sequential Thinking Server

An MCP server implementation that provides a tool for dynamic and reflective problem-solving through a structured thinking process.

## Features

- Break down complex problems into manageable steps
- Revise and refine thoughts as understanding deepens
- Branch into alternative paths of reasoning
- Adjust the total number of thoughts dynamically
- Generate and verify solution hypotheses

## Technical Stack

- **FastMCP** - MCP server framework
- **Python** - Core language
- **uv** - Package management

## Available Tools

| Tool | Description |
|------|-------------|
| `create_thought_chain` | Start a new reasoning chain |
| `add_thought` | Add a thought to existing chain |
| `revise_thought` | Update an existing thought |
| `delete_thought` | Remove a thought from chain |
| `get_chain` | Retrieve a thought chain |
| `summarize_chain` | Get summary of reasoning |
| `branch_chain` | Create alternative reasoning path |
| `add_hypothesis` | Propose a solution hypothesis |
| `verify_hypothesis` | Mark hypothesis verified/rejected |
| `list_chains` | List all active chains |

## Installation

```bash
# Clone the repository
git clone https://github.com/ShawnKyzer/mcp-sequential-thinking.git
cd mcp-sequential-thinking

# Install dependencies with uv
uv sync
```

## Usage

```bash
# Run the server
uv run mcp-sequential-thinking
```

## Project Structure

```
mcp-sequential-thinking/
├── pyproject.toml
├── README.md
├── src/
│   └── mcp_sequential_thinking/
│       ├── __init__.py
│       ├── server.py
│       ├── thought_manager.py
│       ├── models.py
│       └── store/
│           ├── __init__.py
│           ├── base.py
│           └── memory.py
├── tests/
└── design/
    └── ARCHITECTURE.md
```

## License

MIT
