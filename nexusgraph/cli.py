import click
from colorama import Fore, Style, init
from nexusgraph.core.graph import NexusGraphEngine
from nexusgraph.core.analyzer import GraphAnalyzer
from nexusgraph.ingestors.python_parser import ingest_directory
from nexusgraph.emitters.python_emitter import emit_graph
from nexusgraph.emitters.html_visualizer import generate_html
from nexusgraph.ai.agent_api import AgentAPI
import os

init(autoreset=True)

@click.group()
def cli():
    """NexusGraph Enterprise CLI V4 (Studio Edition)"""
    pass

@cli.command()
@click.argument('directory', default='.')
def ingest(directory):
    print(f"{Fore.CYAN}Starting NexusGraph Ingestion for: {directory}...")
    engine = NexusGraphEngine()
    ingest_directory(engine, directory)
    stats = engine.get_stats()
    print(f"{Fore.GREEN}Ingestion Complete!")
    print(f"{Fore.YELLOW}Nodes: {stats['num_nodes']}")
    print(f"{Fore.YELLOW}Edges: {stats['num_edges']}")

@cli.command()
@click.argument('directory', default='.')
def health(directory):
    engine = NexusGraphEngine()
    ingest_directory(engine, directory)
    analyzer = GraphAnalyzer(engine)
    print(f"{Fore.CYAN}--- Architectural Health Report ---")
    cycles = analyzer.detect_circular_dependencies()
    if cycles:
        print(f"{Fore.RED}[WARNING] Detected {len(cycles)} circular dependencies!")
    else:
        print(f"{Fore.GREEN}[OK] No circular dependencies detected.")
        
    gods = analyzer.get_god_objects(threshold=10)
    if gods:
        print(f"{Fore.RED}[WARNING] Detected {len(gods)} potential God Objects:")
    else:
        print(f"{Fore.GREEN}[OK] Codebase is well-decoupled.")

@cli.command()
@click.argument('func_name')
@click.argument('directory', default='.')
def impact(func_name, directory):
    engine = NexusGraphEngine()
    ingest_directory(engine, directory)
    analyzer = GraphAnalyzer(engine)
    nodes = engine.find_nodes_by_name(func_name)
    if not nodes:
        print(f"{Fore.RED}Node '{func_name}' not found.")
        return
    target_id = nodes[0].id
    radius = analyzer.get_blast_radius(target_id)
    print(f"{Fore.CYAN}Blast Radius for '{func_name}':")
    if not radius:
        print(f"{Fore.GREEN}Low Impact (0 descendants)")
    else:
        print(f"{Fore.RED}High Impact! Affects {len(radius)} downstream entities.")

@cli.command()
@click.argument('directory', default='.')
def visualize(directory):
    engine = NexusGraphEngine()
    ingest_directory(engine, directory)
    out_path = os.path.join(directory, "nexus_hologram.html")
    generate_html(engine, out_path)
    print(f"{Fore.GREEN}Visualization ready at: {out_path}")

@cli.command()
@click.argument('directory', default='.')
@click.option('--port', default=5000)
def serve(directory, port):
    """Start NexusGraph Studio Web Server"""
    from nexusgraph.server.app import create_app
    print(f"{Fore.CYAN}Starting NexusGraph Studio V4 on http://localhost:{port}...")
    app = create_app(directory)
    # import webbrowser
    # webbrowser.open(f"http://localhost:{port}")
    app.run(host='0.0.0.0', port=port, debug=False)

if __name__ == '__main__':
    cli()