# ~/services/custom-docker-mcp/server.py
from mcp.server.fastmcp import FastMCP
import docker

# Initialize
mcp = FastMCP("Midna Docker Control")
d_client = docker.from_env()

@mcp.tool()
def list_containers() -> str:
    """Lists all running containers with status and ID."""
    try:
        containers = d_client.containers.list(all=True)
        if not containers:
            return "No containers found."
        
        report = []
        for c in containers:
            # Get the first name (usually the correct one)
            name = c.name
            status = c.status
            img = c.image.tags[0] if c.image.tags else "unknown-image"
            report.append(f"[{status.upper()}] {name} (ID: {c.short_id}) - {img}")
            
        return "\n".join(report)
    except Exception as e:
        return f"Error listing containers: {str(e)}"

@mcp.tool()
def get_logs(container_name: str, lines: int = 50) -> str:
    """Reads the last N lines of logs from a container."""
    try:
        container = d_client.containers.get(container_name)
        return container.logs(tail=lines).decode('utf-8', errors='replace')
    except Exception as e:
        return f"Error reading logs: {str(e)}"

@mcp.tool()
def inspect_container(container_name: str) -> str:
    """Returns specific config details (Env, Mounts, Network) for a container."""
    try:
        c = d_client.containers.get(container_name)
        attrs = c.attrs
        # Filter output to avoid token limits - just get the useful stuff
        summary = {
            "Image": attrs['Config']['Image'],
            "Env": attrs['Config']['Env'],
            "Mounts": [m['Source'] + " -> " + m['Destination'] for m in attrs['Mounts']],
            "Network": list(attrs['NetworkSettings']['Networks'].keys())
        }
        return str(summary)
    except Exception as e:
        return f"Error: {e}"

@mcp.tool()
def get_container_stats(container_name: str) -> str:
    """Returns current CPU and Memory usage for a container."""
    try:
        c = d_client.containers.get(container_name)
        stats = c.stats(stream=False)

        # extract memory
        mem_usage = stats['memory_stats']['usage'] / (1024 * 1024)
        mem_limit = stats['memory_stats']['limit'] / (1024 * 1024)

        # calculate cpu (simplified for brevity)
        cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - stats['precpu_stats']['cpu_usage']['total_usage']
        system_delta = stats['cpu_stats']['system_cpu_usage'] - stats['precpu_stats']['system_cpu_usage']
        cpu_percent = (cpu_delta / system_delta) * 100.0 * len(stats['cpu_stats']['cpu_usage']['percpu_usage']) if system_delta > 0 else 0.0

        return f"CPU: {cpu_percent:.2f}% | RAM: {mem_usage:.2f}MB / {mem_limit:.2f}MB"
    except Exception as e:
        return f"Error: {e}"

@mcp.tool()
def list_services() -> str:
    """Lists Docker Swarm services and their replica counts."""
    try:
        services = d_client.services.list()
        report = []
        for s in services:
            name = s.name
            mode = s.attrs['Spec']['Mode']
            replicas = mode.get('Replicated', {}).get('Replicas', 'global')
            report.append(f"Service: {name} | Replicas: {replicas}")
        return "\n".join(report)
    except Exception as e:
        return f"Error (Are you in Swarm mode?): {e}"

@mcp.tool()
def restart_container(container_name: str) -> str:
    """Restarts a container by name or ID. Use this if a service is stuck or unresponsive."""
    try:
        # Get the container object
        container = d_client.containers.get(container_name)
        
        # specific string to return if we are about to do something dangerous
        if "db" in container.name or "postgres" in container.name:
            # Optional safety valve: remove this if you trust yourself
            # return f"SKIPPED: Safety lock prevented restarting database '{container.name}'."
            pass

        # Perform the restart
        container.restart()
        return f"✅ Successfully restarted container: {container.name}"
        
    except docker.errors.NotFound:
        return f"❌ Error: Container '{container_name}' not found."
    except Exception as e:
        return f"❌ Error restarting {container_name}: {str(e)}"

@mcp.tool()
def restart_swarm_service(service_name: str) -> str:
    """Restarts a Docker Swarm Service (force update). Use this for 'prod' services."""
    try:
        service = d_client.services.get(service_name)
        # This is the Python equivalent of 'docker service update --force <name>'
        service.update(force_update=True)
        return f"✅ Triggered rolling restart for Swarm Service: {service_name}"
    except docker.errors.NotFound:
        return f"❌ Service '{service_name}' not found. (Did you mean restart_container?)"
    except Exception as e:
        return f"❌ Error updating service: {str(e)}"

if __name__ == "__main__":
    mcp.run()