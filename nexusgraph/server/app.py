from flask import Flask, jsonify, request, Response
from flask_cors import CORS
from nexusgraph.core.graph import NexusGraphEngine
from nexusgraph.core.analyzer import GraphAnalyzer
from nexusgraph.ingestors.python_parser import ingest_directory
import ast
import threading
import time
import random
import queue
import json
import subprocess
import os

# Global Event Queue for Server-Sent Events (SSE)
sse_queues = []

def broadcast_event(event_type, data):
    msg = f"event: {event_type}\ndata: {json.dumps(data)}\n\n"
    for q in sse_queues:
        q.put(msg)

class AgentManager:
    def __init__(self, engine):
        self.engine = engine
        self.agents = {}
        self.agent_colors = ['#3b82f6', '#facc15', '#a855f7', '#ec4899', '#10b981']
        
    def spawn_agent(self, name, cli_type):
        if name in self.agents:
            return False
            
        color = self.agent_colors[len(self.agents) % len(self.agent_colors)]
        
        self.agents[name] = {
            "name": name,
            "type": cli_type,
            "color": color,
            "status": "IDLE",
            "current_node": None
        }
        
        broadcast_event("roster_update", self.agents)
        broadcast_event("terminal_log", {
            "agent": "SYSTEM",
            "color": "#888",
            "message": f"Agent {name} ({cli_type}) spawned successfully."
        })
        return True

    # Mock simulation loop removed to allow pure real CLI execution

def create_app(directory):
    app = Flask(__name__, static_folder='static')
    CORS(app)
    
    engine = NexusGraphEngine()
    ingest_directory(engine, directory)
    analyzer = GraphAnalyzer(engine)
    agent_manager = AgentManager(engine)

    @app.route('/')
    def index():
        return app.send_static_file('index.html')

    @app.route('/api/events')
    def sse_events():
        def stream():
            q = queue.Queue()
            sse_queues.append(q)
            try:
                yield f"event: roster_update\ndata: {json.dumps(agent_manager.agents)}\n\n"
                while True:
                    msg = q.get()
                    yield msg
            finally:
                sse_queues.remove(q)
        return Response(stream(), mimetype='text/event-stream')

    @app.route('/api/agents/spawn', methods=['POST'])
    def spawn_agent():
        data = request.json
        success = agent_manager.spawn_agent(data['name'], data['type'])
        return jsonify({"success": success})

    @app.route('/api/terminal/send', methods=['POST'])
    def send_prompt():
        data = request.json
        prompt = data.get('prompt', '')
        
        broadcast_event("terminal_log", {
            "agent": "USER",
            "color": "#fff",
            "message": prompt
        })
        
        if agent_manager.agents:
            # Pick the first active agent, or randomly
            worker = random.choice(list(agent_manager.agents.keys()))
            worker_data = agent_manager.agents[worker]
            color = worker_data["color"]
            cli_type = worker_data["type"]
            
            def execute_real_agent():
                env = os.environ.copy()
                agents_list = list(agent_manager.agents.values())
                
                def _run_cmd(worker_data, cmd_prompt, is_executor=False):
                    cli_type = worker_data["type"]
                    worker = worker_data["name"]
                    color = worker_data["color"]
                    
                    # Notify frontend that this agent is THINKING
                    broadcast_event("agent_thinking", {"agent": worker, "status": "thinking"})
                    
                    if cli_type == "claude":
                        cmd = ["/opt/homebrew/bin/claude", "-p", cmd_prompt]
                    else:
                        cmd = ["/Users/muhammadivanrafsanjani/.local/bin/agy", "-p", cmd_prompt]
                        if is_executor:
                            cmd.append("--dangerously-skip-permissions")
                    
                    output_buffer = []
                    try:
                        # Use engine's root directory as cwd so agents have workspace context
                        workspace_dir = getattr(agent_manager.engine, 'root_dir', os.getcwd())
                        
                        process = subprocess.Popen(
                            cmd, 
                            stdout=subprocess.PIPE, 
                            stderr=subprocess.STDOUT,
                            text=True,
                            env=env,
                            cwd=workspace_dir,
                            stdin=subprocess.DEVNULL
                        )
                        
                        first_line_received = False
                        
                        for line in iter(process.stdout.readline, ''):
                            if line.strip():
                                if not first_line_received:
                                    first_line_received = True
                                    broadcast_event("agent_thinking", {"agent": worker, "status": "executing"})
                                    
                                output_buffer.append(line.strip())
                                broadcast_event("terminal_log", {
                                    "agent": worker,
                                    "color": color,
                                    "message": line.strip()
                                })
                                
                        process.stdout.close()
                        process.wait()
                    except Exception as e:
                        broadcast_event("terminal_log", {
                            "agent": "SYSTEM",
                            "color": "#ef4444",
                            "message": f"Execution Error: {str(e)}"
                        })
                        
                    broadcast_event("agent_thinking", {"agent": worker, "status": "idle"})
                    return "\n".join(output_buffer)
                
                if len(agents_list) == 1:
                    _run_cmd(agents_list[0], prompt, is_executor=True)
                else:
                    # Synergy Orchestration (2+ agents)
                    agent1 = agents_list[0]
                    agent2 = agents_list[1]
                    
                    broadcast_event("terminal_log", {
                        "agent": "SYSTEM", 
                        "color": "#facc15", 
                        "message": f"Orchestrating Synergy Protocol: {agent1['name']} (Analyzer) & {agent2['name']} (Executor)..."
                    })
                    
                    a1_prompt = f"User request: {prompt}. Please briefly analyze the architecture and potential risks. Keep it very short (2 sentences max)."
                    a1_response = _run_cmd(agent1, a1_prompt)
                    
                    a2_prompt = f"User request: {prompt}.\n\nColleague's Analysis:\n{a1_response}\n\nPlease EXECUTE the necessary code changes based on this analysis immediately. Do not just analyze, write and apply the code."
                    _run_cmd(agent2, a2_prompt, is_executor=True)

            threading.Thread(target=execute_real_agent, daemon=True).start()
            
        return jsonify({"status": "sent"})

    @app.route('/api/graph')
    def get_graph():
        nodes = []
        edges = []
        for n, data in engine.g.nodes(data=True):
            entity = data['entity']
            if entity.node_type == 'CallReference': continue
            health = analyzer.get_node_health(entity.id)
            nodes.append({
                "id": entity.id, "label": entity.name, "group": entity.node_type,
                "file_path": entity.file_path, "health_status": health["status"]
            })
            
        for u, v, data in engine.g.edges(data=True):
            if engine.g.nodes[u]['entity'].node_type == 'CallReference' or engine.g.nodes[v]['entity'].node_type == 'CallReference':
                continue
            edges.append({ "from": u, "to": v, "label": data.get('type', '') })
        return jsonify({"nodes": nodes, "edges": edges, "stats": engine.get_stats()})

    @app.route('/api/node/<node_id>')
    def get_node(node_id):
        if node_id not in engine.nodes_index:
            return jsonify({"error": "Not found"}), 404
        entity = engine.nodes_index[node_id]
        code = ""
        if entity.ast_node:
            try: code = ast.unparse(entity.ast_node)
            except: pass
        radius = analyzer.get_blast_radius(node_id)
        health = analyzer.get_node_health(node_id)
        return jsonify({
            "id": entity.id, "name": entity.name, "type": entity.node_type,
            "file": entity.file_path, "code": code, "impact_size": len(radius),
            "health_score": health.get("score", 100), "ai_insight": health.get("insight", "Healthy")
        })

    return app
