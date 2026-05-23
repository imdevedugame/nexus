import json

def generate_html(engine, output_path="dashboard.html"):
    nodes = []
    edges = []
    
    for n, data in engine.g.nodes(data=True):
        entity = data['entity']
        color = "#97C2FC"
        if entity.node_type == "Module":
            color = "#FF6B6B"
        elif entity.node_type == "ClassDef":
            color = "#4ECDC4"
        elif entity.node_type == "FunctionDef":
            color = "#FFE66D"
            
        nodes.append({
            "id": entity.id,
            "label": entity.name,
            "group": entity.node_type,
            "title": f"{entity.node_type}: {entity.name}\\nFile: {entity.file_path}",
            "color": color
        })
        
    for u, v, data in engine.g.edges(data=True):
        edges.append({
            "from": u,
            "to": v,
            "label": data.get('type', ''),
            "arrows": "to"
        })

    html_content = f"""<!DOCTYPE html>
<html>
<head>
    <title>NexusGraph Hologram V3</title>
    <script type="text/javascript" src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
    <style type="text/css">
        body {{ margin: 0; padding: 0; background-color: #1a1a2e; color: #fff; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }}
        #mynetwork {{ width: 100vw; height: 100vh; border: none; }}
        #panel {{ position: absolute; top: 20px; left: 20px; z-index: 10; background: rgba(0,0,0,0.7); padding: 20px; border-radius: 10px; backdrop-filter: blur(5px); }}
        h2 {{ margin-top: 0; color: #4ECDC4; }}
        .legend {{ display: flex; align-items: center; margin-bottom: 5px; font-size: 14px; }}
        .color-box {{ width: 15px; height: 15px; border-radius: 3px; margin-right: 10px; }}
    </style>
</head>
<body>
    <div id="panel">
        <h2>NexusGraph V3</h2>
        <p>Interactive Architecture Hologram</p>
        <div class="legend"><div class="color-box" style="background: #FF6B6B;"></div> Modules (Files)</div>
        <div class="legend"><div class="color-box" style="background: #4ECDC4;"></div> Classes</div>
        <div class="legend"><div class="color-box" style="background: #FFE66D;"></div> Functions</div>
    </div>
    <div id="mynetwork"></div>
    <script type="text/javascript">
        var nodes = new vis.DataSet({json.dumps(nodes)});
        var edges = new vis.DataSet({json.dumps(edges)});
        var container = document.getElementById('mynetwork');
        var data = {{ nodes: nodes, edges: edges }};
        var options = {{
            nodes: {{ shape: 'dot', size: 16, font: {{ color: '#fff', size: 12, face: 'Tahoma' }} }},
            edges: {{ color: 'rgba(255,255,255,0.2)' }},
            physics: {{ stabilization: false, barnesHut: {{ gravitationalConstant: -3000, centralGravity: 0.3, springLength: 95 }} }}
        }};
        var network = new vis.Network(container, data, options);
    </script>
</body>
</html>"""
    
    with open(output_path, 'w') as f:
        f.write(html_content)
    print(f"Hologram written successfully to {output_path}")
