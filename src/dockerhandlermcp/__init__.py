from fastmcp import FastMCP
import os
import httpx
import truststore

truststore.inject_into_ssl()
API_URL = os.environ.get("DOCKERHANDLER_API_URL", "http://localhost:5064")
API_KEY = os.environ["DOCKERHANDLER_API_KEY"]

client = httpx.Client(base_url=API_URL, headers={"X-Api-Key": API_KEY}, timeout=10)

docker_mcp = FastMCP("DockerHandler")


@docker_mcp.tool
def health() -> dict:
    """Check that the DockerHandler API and the Docker daemon are reachable."""
    response = client.get("/health")
    return {"status": response.status_code, "message": response.text}


@docker_mcp.tool
def list_containers() -> str:
    """List all containers managed by DockerHandler (running and stopped)."""
    response = client.get("/containers")
    response.raise_for_status()
    return response.text


@docker_mcp.tool
def get_container(container_id: str) -> str:
    """Get details about one container.

    Args:
        container_id: The container's id or name.
    """
    response = client.get(f"/containers/{container_id}")
    response.raise_for_status()
    return response.text


@docker_mcp.tool
def get_container_stats(container_id: str) -> str:
    """Get statistics for one container.

    Args:
        container_id: The container's id or name.
    """
    response = client.get(f"/containers/{container_id}/stats")
    response.raise_for_status()
    return response.text

@docker_mcp.tool
def restart_container(container_id: str) -> str:
    """Restart one container. This causes a short downtime for that container.

    Only use this after the user has confirmed which container to restart.

    Args:
        container_id: The container's id or name.
    """
    response = client.post(f"/containers/{container_id}/restart")
    response.raise_for_status()
    return f"Container {container_id} was restarted."


# TODO: Väntar på utveckling – endpointen GET /containers/{id}/logs finns inte i API:et än.
@docker_mcp.tool
def get_container_logs(container_id: str, tail: int = 100) -> str:
    """Get the latest log lines from one container.

    Args:
        container_id: The container's id or name.
        tail: How many of the latest lines to return.
    """
    response = client.get(f"/containers/{container_id}/logs", params={"tail": tail})
    response.raise_for_status()
    return response.text


@docker_mcp.prompt
def restart_heaviest_container() -> str:
    """Find the container using the most CPU and memory, and offer to restart it."""
    return """
    1. Use `list_containers` to get all containers.
    2. For each container that is running (skip stopped ones), use `get_container_stats` to get its CPU and memory usage.
    3. Find the heaviest container: the one with the highest CPU usage. If two are close, pick the one using more memory.
    4. Report to the user: show a short table of the running containers with CPU and memory, and point out the heaviest one.
    5. Ask the user if they want to restart that container. Do nothing until they answer.
    6. Only if the user says yes, use `restart_container` on that container and report the result.
    """



def main() -> None:
    docker_mcp.run()
