# DockerHandlerMCP

An [MCP](https://modelcontextprotocol.io) server that lets Claude (or any MCP client) monitor and manage Docker containers through my [DockerHandler](https://github.com/OssyCA/DockerHandler) API.

You can ask questions like _"which containers are running?"_ or _"which container uses the most CPU?"_ in plain language. Claude answers by calling the API for you.

```
Claude  ──stdio──▶  DockerHandlerMCP (Python)  ──HTTPS + API key──▶  DockerHandler API (.NET 10)  ──▶  Docker
```

The MCP server is a thin layer. It translates tool calls into HTTP requests and adds no Docker logic of its own. Authentication, rate limiting and the rule that only containers labeled `managed-by=docker-controller` are visible all live in the API.

## Features

### Tools

| Tool                  | Endpoint                        | What it does                                            |
| --------------------- | ------------------------------- | ------------------------------------------------------- |
| `health`              | `GET /health`                   | Checks that the API and the Docker daemon are reachable |
| `list_containers`     | `GET /containers`               | Lists all managed containers, running and stopped       |
| `get_container`       | `GET /containers/{id}`          | Shows details for one container                         |
| `get_container_stats` | `GET /containers/{id}/stats`    | Shows CPU and memory usage for one container            |
| `restart_container`   | `POST /containers/{id}/restart` | Restarts a container (only after the user confirms)     |

### Prompts

| Prompt                       | What it does                                                                                                                                             |
| ---------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `restart_heaviest_container` | Finds the running container using the most CPU and memory, shows a summary table and offers to restart it. Nothing is restarted until the user confirms. |

In Claude Code, prompts show up as slash commands: `/mcp__dockerhandler__restart_heaviest_container`.

## Tech stack

- Python 3.15, managed with [uv](https://docs.astral.sh/uv/)
- [FastMCP](https://gofastmcp.com) for the MCP server
- [httpx](https://www.python-httpx.org) as the HTTP client
- [truststore](https://github.com/sethmlarson/truststore), so Python trusts the OS certificate store (this makes the local .NET dev certificate work over HTTPS)

## Getting started

### Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- A running [DockerHandler](https://github.com/OssyCA/DockerHandler) API
- Docker Desktop

### Configuration

All configuration is read from environment variables. Nothing is hardcoded.

| Variable                | Required | Default                                    |
| ----------------------- | -------- | ------------------------------------------ |
| `DOCKERHANDLER_API_KEY` | Yes      | – (the server refuses to start without it) |
| `DOCKERHANDLER_API_URL` | No       | `http://localhost:5064`                    |

On Windows you can set them for your user without the key ending up in your shell history:

```powershell
[Environment]::SetEnvironmentVariable("DOCKERHANDLER_API_KEY", (Read-Host "Key"), "User")
[Environment]::SetEnvironmentVariable("DOCKERHANDLER_API_URL", "https://localhost:7065", "User")
```

Restart your editor or terminal afterwards so it picks up the new variables.

### Run it manually

```
uv run dockerhandlermcp
```

The server talks over stdio, so it waits silently for a client. Stop it with `Ctrl+C`.

### Add it to Claude Code

```
claude mcp add dockerhandler -- uv --directory <path-to-repo> run dockerhandlermcp
```

> **Windows/PowerShell:** PowerShell drops the `--`, so run `claude.cmd mcp add ...` instead.

Open a new session and run `/mcp`. `dockerhandler` should show as connected.

### Add it to Claude Desktop

Open **Settings → Developer → Edit Config** and add:

```json
{
  "mcpServers": {
    "dockerhandler": {
      "command": "uv",
      "args": [
        "--directory",
        "C:\\path\\to\\DockerHandlerMCP",
        "run",
        "dockerhandlermcp"
      ]
    }
  }
}
```

Then quit and restart Claude Desktop.

## Trying it out

The API only shows containers with the label `managed-by=docker-controller`. To get some test data:

```powershell
docker run -d --name test-nginx --label managed-by=docker-controller nginx
docker run -d --name test-cpu   --label managed-by=docker-controller alpine sh -c "while true; do :; done"
```

Then ask Claude _"which containers are running?"_ or run the `restart_heaviest_container` prompt.

Clean up afterwards (`test-cpu` uses a full CPU core):

```powershell
docker rm -f test-nginx test-cpu
```

## Design choices

- **Fail fast on missing config.** A missing API key stops the server at startup, not on the first tool call.
- **One tool, one job.** Small tools with clear docstrings. The docstring is what the model reads when it picks a tool.
- **Confirm before changing anything.** Tools that change state say in their description that the user must confirm first.
- **No `verify=False`.** HTTPS certificates are always validated, through the OS certificate store.

## Roadmap

- [ ] Clear error messages for 400/401/404/409/429 (ProblemDetails, `Retry-After`)
- [ ] `list_images`, `start_container`, `stop_container`
- [ ] Tests
- [ ] Remote access over HTTP transport (behind Caddy with OAuth), so it can be used from the Claude mobile app

test
