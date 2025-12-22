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

# Install with dev dependencies for testing
uv sync --all-extras
```

## Usage

### Running the Server

```bash
# Run with stdio transport (default, for local MCP clients)
uv run mcp-sequential-thinking

# Or using the FastMCP CLI
uv run fastmcp run src/mcp_sequential_thinking/server.py:mcp

# Run with HTTP transport for remote access
uv run fastmcp run src/mcp_sequential_thinking/server.py:mcp --transport http --port 8000
```

### Claude Desktop Configuration

Add to your Claude Desktop config (`~/.config/claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "sequential-thinking": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/mcp-sequential-thinking", "mcp-sequential-thinking"]
    }
  }
}
```

### Programmatic Usage

```python
from mcp_sequential_thinking import create_server, ThoughtManager, InMemoryThoughtChainStore

# Create a server with custom configuration
store = InMemoryThoughtChainStore()
server = create_server(name="My Thinking Server", store=store)

# Run the server
server.run()
```

## Development

### Running Tests

```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run with coverage
uv run pytest --cov=mcp_sequential_thinking

# Run specific test file
uv run pytest tests/test_thought_manager.py -v
```

### Code Quality

The project follows Python best practices including:

- **SOLID Principles**: Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion
- **Type Hints**: Full type annotations throughout
- **Pydantic Models**: Validated data structures
- **Async/Await**: Non-blocking I/O operations
- **Dependency Injection**: Flexible component composition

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

## Use Cases

### 1. Complex Code Architecture Decisions

When designing a new system architecture, the AI can use sequential thinking to:

```
Chain: "Microservices vs Monolith Decision"
├── Step 1: Analyze current team size and expertise
├── Step 2: Evaluate scalability requirements
├── Step 3: Consider deployment complexity
├── Step 4: Assess cost implications
├── Hypothesis: "Microservices better for this use case"
├── Step 5: Identify potential challenges
└── Verify: Hypothesis confirmed with evidence
```

**Example prompt:** *"Help me decide between microservices and monolith for our e-commerce platform"*

---

### 2. Debugging Complex Issues

Break down debugging into systematic steps:

```
Chain: "Memory Leak Investigation"
├── Step 1: Identify symptoms (high memory usage over time)
├── Step 2: Review recent code changes
├── Step 3: Analyze heap dumps
│   └── Branch: "Investigate connection pool"
├── Step 4: Narrow down to specific module
├── Hypothesis: "Unclosed database connections"
├── Step 5: Write test to reproduce
└── Verify: Hypothesis confirmed - fix applied
```

**Example prompt:** *"Our Node.js app is leaking memory in production, help me investigate"*

---

### 3. Algorithm Design and Optimization

Step through algorithm development methodically:

```
Chain: "Search Algorithm Optimization"
├── Step 1: Define problem constraints (1M records, <100ms)
├── Step 2: Evaluate brute force approach - O(n)
├── Step 3: Consider binary search - O(log n)
│   └── Branch: "What if data is unsorted?"
├── Step 4: Explore hash-based approach - O(1)
├── Hypothesis: "Hash map with caching optimal"
├── Step 5: Analyze memory trade-offs
├── Revise Step 4: Add LRU eviction for memory bounds
└── Verify: Benchmarks confirm 50ms average
```

**Example prompt:** *"Design an efficient search for our product catalog with autocomplete"*

---

### 4. Security Vulnerability Assessment

Systematic security analysis:

```
Chain: "API Security Audit"
├── Step 1: Map all API endpoints
├── Step 2: Check authentication mechanisms
├── Step 3: Analyze authorization logic
├── Hypothesis: "IDOR vulnerability in /users/{id}"
├── Step 4: Test hypothesis with different user contexts
├── Step 5: Review rate limiting
│   └── Branch: "Check for enumeration attacks"
├── Verify: IDOR confirmed - recommend fix
└── Step 6: Document findings and remediation
```

**Example prompt:** *"Audit our REST API for security vulnerabilities"*

---

### 5. Database Schema Design

Iterative schema refinement:

```
Chain: "E-commerce Database Schema"
├── Step 1: Identify core entities (User, Product, Order)
├── Step 2: Define relationships
├── Step 3: Normalize to 3NF
├── Hypothesis: "Denormalize order_items for read performance"
├── Step 4: Consider query patterns
│   └── Branch: "Evaluate NoSQL for product catalog"
├── Revise Step 3: Add strategic denormalization
├── Step 5: Plan indexing strategy
└── Verify: Query benchmarks meet SLA
```

**Example prompt:** *"Design a database schema for a multi-vendor marketplace"*

---

### 6. Code Review and Refactoring

Structured code improvement:

```
Chain: "Legacy Code Refactoring"
├── Step 1: Understand current functionality
├── Step 2: Identify code smells (God class, 2000 lines)
├── Step 3: Map dependencies
├── Hypothesis: "Extract 3 service classes"
├── Step 4: Plan incremental refactoring steps
│   └── Branch: "Consider strangler fig pattern"
├── Step 5: Write tests for current behavior
├── Step 6: Execute refactoring with test coverage
└── Verify: All tests pass, complexity reduced 60%
```

**Example prompt:** *"Help me refactor this 2000-line UserService class"*

---

### 7. Technical Decision Documentation

Create auditable decision records:

```
Chain: "Frontend Framework Selection"
├── Step 1: Define requirements (SSR, TypeScript, team skills)
├── Step 2: Evaluate React/Next.js
├── Step 3: Evaluate Vue/Nuxt
├── Step 4: Evaluate Svelte/SvelteKit
│   └── Branch: "Consider learning curve impact"
├── Hypothesis: "Next.js best fits requirements"
├── Step 5: Prototype critical features in Next.js
├── Step 6: Gather team feedback
└── Verify: Team consensus achieved, Next.js selected
```

**Example prompt:** *"Help us choose a frontend framework for our dashboard"*

---

### 8. Incident Response and RCA

Root cause analysis workflow:

```
Chain: "Production Outage RCA"
├── Step 1: Document timeline of events
├── Step 2: Identify affected systems
├── Step 3: Analyze logs and metrics
├── Hypothesis: "Database connection pool exhausted"
├── Step 4: Correlate with recent deployments
│   └── Branch: "Check for query performance regression"
├── Step 5: Identify contributing factors
├── Verify: Connection leak in new feature confirmed
└── Step 6: Document preventive measures
```

**Example prompt:** *"Help me conduct an RCA for last night's outage"*

---

## How It Works

1. **AI creates a thought chain** when tackling a complex problem
2. **Each reasoning step is recorded** with timestamps and metadata
3. **Thoughts can be revised** as understanding deepens
4. **Branches explore alternatives** without losing the main thread
5. **Hypotheses are proposed and verified** with evidence
6. **Complete audit trail** available for review and learning

## License

MIT
