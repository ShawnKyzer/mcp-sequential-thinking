# MCP Sequential Thinking Server - Architecture Design

## Overview

An MCP server implementation that provides a tool for dynamic and reflective problem-solving through a structured thinking process.

### Features

- **Break down complex problems into manageable steps**
- **Revise and refine thoughts as understanding deepens**
- **Branch into alternative paths of reasoning**
- **Adjust the total number of thoughts dynamically**
- **Generate and verify solution hypotheses**

---

## Technical Stack

The MCP Sequential Thinking Server is built with **FastMCP** and **Python**, using **uv** for package management. It provides structured, step-by-step reasoning capabilities to AI assistants.

## Core Concepts

### What is Sequential Thinking?

Sequential thinking is a cognitive approach where complex problems are decomposed into ordered steps. Each step builds upon previous conclusions, creating a chain of reasoning that leads to well-founded solutions.

### Key Components

1. **FastMCP Server** - The MCP server framework handling protocol communication
2. **Thought Manager** - Core logic for managing thought sequences
3. **Thought Store** - Persistence layer for thought chains
4. **Tools** - MCP tools exposed to AI clients

---

## Sequence Diagrams

### 1. Server Initialization

```mermaid
sequenceDiagram
    participant User as User/Client
    participant MCP as MCP Client (Claude, etc.)
    participant Server as FastMCP Server
    participant TM as Thought Manager
    participant Store as Thought Store

    User->>MCP: Start conversation
    MCP->>Server: Initialize connection (stdio/SSE)
    Server->>Server: Load FastMCP configuration
    Server->>TM: Initialize Thought Manager
    TM->>Store: Initialize storage (memory/file)
    Store-->>TM: Storage ready
    TM-->>Server: Manager ready
    Server-->>MCP: Connection established
    Server-->>MCP: List available tools
    Note over MCP,Server: Tools: create_thought_chain, add_thought, get_chain, summarize_chain
```

**Description:** This diagram shows the initialization flow when an MCP client connects to the Sequential Thinking Server. The server initializes its components and advertises available tools to the client.

---

### 2. Creating a New Thought Chain

```mermaid
sequenceDiagram
    participant MCP as MCP Client
    participant Server as FastMCP Server
    participant TM as Thought Manager
    participant Store as Thought Store

    MCP->>Server: call_tool("create_thought_chain", {topic, context})
    Server->>TM: create_chain(topic, context)
    TM->>TM: Generate unique chain_id
    TM->>TM: Initialize chain metadata
    TM->>Store: save_chain(chain_id, metadata)
    Store-->>TM: Chain persisted
    TM-->>Server: Return chain_id, status
    Server-->>MCP: Tool result: {chain_id, topic, created_at}
    Note over MCP: Client can now add thoughts to this chain
```

**Description:** When the AI needs to start a new reasoning process, it creates a thought chain with a topic and optional context. The server generates a unique identifier and initializes the chain for subsequent thoughts.

---

### 3. Adding Sequential Thoughts

```mermaid
sequenceDiagram
    participant MCP as MCP Client
    participant Server as FastMCP Server
    participant TM as Thought Manager
    participant Store as Thought Store

    MCP->>Server: call_tool("add_thought", {chain_id, thought, step_number})
    Server->>TM: add_thought(chain_id, thought, step_number)
    TM->>Store: get_chain(chain_id)
    Store-->>TM: Return chain data
    
    alt Chain exists
        TM->>TM: Validate step_number sequence
        TM->>TM: Create thought object with metadata
        TM->>Store: append_thought(chain_id, thought_obj)
        Store-->>TM: Thought saved
        TM-->>Server: Return updated chain status
        Server-->>MCP: Tool result: {success, total_steps, last_thought}
    else Chain not found
        TM-->>Server: Error: Chain not found
        Server-->>MCP: Tool error: Invalid chain_id
    end
```

**Description:** This is the core operation where thoughts are added sequentially to an existing chain. Each thought has a step number, content, and timestamp. The server validates the sequence and maintains chain integrity.

---

### 4. Retrieving a Thought Chain

```mermaid
sequenceDiagram
    participant MCP as MCP Client
    participant Server as FastMCP Server
    participant TM as Thought Manager
    participant Store as Thought Store

    MCP->>Server: call_tool("get_chain", {chain_id, include_metadata})
    Server->>TM: get_chain(chain_id, include_metadata)
    TM->>Store: fetch_chain(chain_id)
    Store-->>TM: Return chain data
    
    alt include_metadata = true
        TM->>TM: Format with full metadata
        TM-->>Server: {chain_id, topic, thoughts[], metadata}
    else include_metadata = false
        TM->>TM: Format thoughts only
        TM-->>Server: {chain_id, thoughts[]}
    end
    
    Server-->>MCP: Tool result: Chain data
```

**Description:** Retrieves an existing thought chain for review or continuation. The client can optionally include metadata like timestamps and context.

---

### 5. Summarizing a Thought Chain

```mermaid
sequenceDiagram
    participant MCP as MCP Client
    participant Server as FastMCP Server
    participant TM as Thought Manager
    participant Store as Thought Store

    MCP->>Server: call_tool("summarize_chain", {chain_id})
    Server->>TM: summarize_chain(chain_id)
    TM->>Store: fetch_chain(chain_id)
    Store-->>TM: Return chain data
    TM->>TM: Extract key conclusions from each step
    TM->>TM: Build structured summary
    TM-->>Server: Return summary object
    Server-->>MCP: Tool result: {topic, step_count, key_points[], conclusion}
    Note over MCP: AI can use summary for final response
```

**Description:** Generates a structured summary of the entire thought chain, extracting key points and conclusions. This helps the AI formulate a coherent final response based on the sequential reasoning.

---

### 6. Branching Thoughts (Advanced)

```mermaid
sequenceDiagram
    participant MCP as MCP Client
    participant Server as FastMCP Server
    participant TM as Thought Manager
    participant Store as Thought Store

    MCP->>Server: call_tool("branch_chain", {chain_id, branch_from_step, branch_name})
    Server->>TM: branch_chain(chain_id, branch_from_step, branch_name)
    TM->>Store: get_chain(chain_id)
    Store-->>TM: Return chain data
    TM->>TM: Copy thoughts up to branch_from_step
    TM->>TM: Generate new branch_chain_id
    TM->>Store: save_chain(branch_chain_id, branched_data)
    Store-->>TM: Branch persisted
    TM->>Store: update_chain_metadata(chain_id, {branches: [branch_chain_id]})
    Store-->>TM: Metadata updated
    TM-->>Server: Return branch info
    Server-->>MCP: Tool result: {branch_chain_id, parent_chain_id, branched_from_step}
    Note over MCP: Enables exploring alternative reasoning paths
```

**Description:** Advanced feature allowing the AI to explore alternative reasoning paths by branching from a specific step. This is useful for comparing different approaches to a problem.

---

### 7. Revising and Refining Thoughts

```mermaid
sequenceDiagram
    participant MCP as MCP Client
    participant Server as FastMCP Server
    participant TM as Thought Manager
    participant Store as Thought Store

    MCP->>Server: call_tool("revise_thought", {chain_id, step_number, revised_thought})
    Server->>TM: revise_thought(chain_id, step_number, revised_thought)
    TM->>Store: get_chain(chain_id)
    Store-->>TM: Return chain data
    
    alt Step exists
        TM->>TM: Preserve original thought in revision history
        TM->>TM: Update thought content
        TM->>TM: Increment revision_count
        TM->>Store: update_thought(chain_id, step_number, updated_thought)
        Store-->>TM: Thought updated
        TM-->>Server: Return revision status
        Server-->>MCP: Tool result: {success, step_number, revision_count}
    else Step not found
        TM-->>Server: Error: Step not found
        Server-->>MCP: Tool error: Invalid step_number
    end
```

**Description:** Enables refining thoughts as understanding deepens. The original thought is preserved in revision history, allowing the AI to track how its reasoning evolved.

---

### 8. Adjusting Thoughts Dynamically (Delete)

```mermaid
sequenceDiagram
    participant MCP as MCP Client
    participant Server as FastMCP Server
    participant TM as Thought Manager
    participant Store as Thought Store

    MCP->>Server: call_tool("delete_thought", {chain_id, step_number})
    Server->>TM: delete_thought(chain_id, step_number)
    TM->>Store: get_chain(chain_id)
    Store-->>TM: Return chain data
    
    alt Step exists
        TM->>TM: Remove thought at step_number
        TM->>TM: Optionally renumber subsequent steps
        TM->>Store: save_chain(chain_id, updated_chain)
        Store-->>TM: Chain updated
        TM-->>Server: Return updated chain status
        Server-->>MCP: Tool result: {success, new_total_steps}
    else Step not found
        TM-->>Server: Error: Step not found
        Server-->>MCP: Tool error: Invalid step_number
    end
```

**Description:** Allows dynamic adjustment of the thought chain by removing thoughts that are no longer relevant or were incorrect. This supports the iterative nature of problem-solving.

---

### 9. Hypothesis Generation and Verification

```mermaid
sequenceDiagram
    participant MCP as MCP Client
    participant Server as FastMCP Server
    participant TM as Thought Manager
    participant Store as Thought Store

    Note over MCP,Store: Phase 1: Generate Hypothesis
    MCP->>Server: call_tool("add_hypothesis", {chain_id, hypothesis, based_on_steps})
    Server->>TM: add_hypothesis(chain_id, hypothesis, based_on_steps)
    TM->>TM: Generate hypothesis_id
    TM->>TM: Link hypothesis to referenced steps
    TM->>Store: save_hypothesis(chain_id, hypothesis_obj)
    Store-->>TM: Hypothesis saved
    TM-->>Server: Return hypothesis info
    Server-->>MCP: Tool result: {hypothesis_id, status: "pending"}

    Note over MCP,Store: Phase 2: Verify Hypothesis
    MCP->>Server: call_tool("verify_hypothesis", {chain_id, hypothesis_id, verified, evidence})
    Server->>TM: verify_hypothesis(chain_id, hypothesis_id, verified, evidence)
    TM->>Store: get_hypothesis(chain_id, hypothesis_id)
    Store-->>TM: Return hypothesis
    TM->>TM: Update status to verified/rejected
    TM->>TM: Attach evidence
    TM->>Store: update_hypothesis(chain_id, hypothesis_id, updated)
    Store-->>TM: Hypothesis updated
    TM-->>Server: Return verification result
    Server-->>MCP: Tool result: {hypothesis_id, status, evidence}
```

**Description:** Supports the scientific method within reasoning chains. The AI can propose hypotheses based on earlier thoughts, then verify or reject them with evidence. This creates a structured approach to solution validation.

---

### 10. Complete Reasoning Flow

```mermaid
sequenceDiagram
    participant User as User
    participant AI as AI Assistant
    participant MCP as MCP Client
    participant Server as Sequential Thinking Server

    User->>AI: "Help me design a database schema"
    AI->>MCP: Need structured reasoning
    MCP->>Server: create_thought_chain({topic: "Database Schema Design"})
    Server-->>MCP: {chain_id: "abc123"}
    
    loop For each reasoning step
        AI->>AI: Formulate next thought
        MCP->>Server: add_thought({chain_id, thought, step})
        Server-->>MCP: {success: true}
    end
    
    MCP->>Server: summarize_chain({chain_id: "abc123"})
    Server-->>MCP: {summary, key_points, conclusion}
    
    AI->>User: Structured response based on reasoning chain
    Note over User,Server: Complete audit trail of reasoning available
```

**Description:** End-to-end flow showing how a user request triggers sequential thinking. The AI creates a chain, adds thoughts iteratively, then summarizes to form a coherent response.

---

## Project Structure

```
mcp-sequential-thinking/
├── pyproject.toml          # Project config with uv
├── README.md               # Project documentation
├── src/
│   └── mcp_sequential_thinking/
│       ├── __init__.py
│       ├── server.py       # FastMCP server entry point
│       ├── thought_manager.py  # Core thought chain logic
│       ├── models.py       # Pydantic models
│       └── store/
│           ├── __init__.py
│           ├── base.py     # Abstract store interface
│           └── memory.py   # In-memory implementation
├── tests/
│   ├── __init__.py
│   ├── test_server.py
│   └── test_thought_manager.py
└── design/
    └── ARCHITECTURE.md     # This file
```

---

## Tools Summary

| Tool | Description | Parameters |
|------|-------------|------------|
| `create_thought_chain` | Start a new reasoning chain | `topic`, `context?` |
| `add_thought` | Add a thought to existing chain | `chain_id`, `thought`, `step_number?` |
| `revise_thought` | Update an existing thought | `chain_id`, `step_number`, `revised_thought` |
| `delete_thought` | Remove a thought from chain | `chain_id`, `step_number` |
| `get_chain` | Retrieve a thought chain | `chain_id`, `include_metadata?` |
| `summarize_chain` | Get summary of reasoning | `chain_id` |
| `branch_chain` | Create alternative path | `chain_id`, `branch_from_step`, `branch_name?` |
| `add_hypothesis` | Propose a solution hypothesis | `chain_id`, `hypothesis`, `based_on_steps?` |
| `verify_hypothesis` | Mark hypothesis verified/rejected | `chain_id`, `hypothesis_id`, `verified`, `evidence?` |
| `list_chains` | List all active chains | `limit?`, `offset?` |

---

## Next Steps

After design approval:
1. Initialize project with `uv init`
2. Set up FastMCP server skeleton
3. Implement core thought management logic
4. Add persistence layer
5. Write tests
6. Create documentation

