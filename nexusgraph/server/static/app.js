document.addEventListener('DOMContentLoaded', async () => {
    const res = await fetch('/api/graph');
    const graphData = await res.json();
    
    document.getElementById('stats-panel').innerHTML = `
        <strong>${graphData.stats.num_nodes}</strong> Nodes<br>
        <strong>${graphData.stats.num_edges}</strong> Edges
    `;

    const nodes = graphData.nodes.map(n => ({
        id: n.id, name: n.label, group: n.group, file: n.file_path, health: n.health_status,
        val: n.group === 'Module' ? 10 : (n.group === 'ClassDef' ? 5 : 2)
    }));

    const links = graphData.edges.map(e => ({
        source: e.from, target: e.to, type: e.label
    }));

    const container = document.getElementById('network-canvas');
    let swarmState = {}; // { "Agent1": { current_node, status, color } }

    const Graph = ForceGraph3D()(container)
        .graphData({ nodes, links })
        .nodeThreeObject(node => {
            // Draw a sphere
            const sphere = new THREE.Mesh(
                new THREE.SphereGeometry(Math.cbrt(node.val) * 2),
                new THREE.MeshLambertMaterial({ 
                    color: getNodeColor(node),
                    transparent: true,
                    opacity: 0.8
                })
            );
            
            // Draw text label on top
            const sprite = new SpriteText(node.name);
            sprite.color = '#fff';
            sprite.textHeight = 2;
            sprite.position.y = 8;
            
            const group = new THREE.Group();
            group.add(sphere);
            group.add(sprite);
            return group;
        })
        .nodeColor(node => getNodeColor(node))
        .linkColor(link => {
            let activeColor = getLinkColorForAgent(link);
            if (activeColor) return activeColor;
            return link.type === 'CALLS' ? 'rgba(59, 130, 246, 0.3)' : 'rgba(255,255,255,0.1)';
        })
        .linkWidth(link => getLinkColorForAgent(link) ? 2 : 0.5)
        .linkDirectionalParticles(link => {
            if (getLinkColorForAgent(link)) return 4;
            return link.type === 'CALLS' ? 1 : 0;
        })
        .linkDirectionalParticleWidth(link => getLinkColorForAgent(link) ? 3 : 1.5)
        .linkDirectionalParticleColor(link => {
            let activeColor = getLinkColorForAgent(link);
            if (activeColor) return activeColor;
            return '#3b82f6';
        });

    function getNodeColor(node) {
        // Check if any agent is at this node
        for (let agentName in swarmState) {
            let agent = swarmState[agentName];
            if (agent.current_node === node.id) {
                if (agent.status === 'EDITING') return agent.color; // Usually yellow
                if (agent.status === 'SUCCESS') return '#10b981';
                if (agent.status === 'ERROR') return '#ef4444';
                if (agent.status === 'ANALYZING') return '#3b82f6';
            }
        }
        if (node.health === 'red') return '#ef4444';
        if (node.health === 'yellow') return '#f59e0b';
        if (node.health === 'green') return '#10b981';
        return '#ffffff';
    }

    function getLinkColorForAgent(link) {
        for (let agentName in swarmState) {
            let agent = swarmState[agentName];
            if (agent.current_node === link.target.id || agent.current_node === link.source.id) {
                return agent.color;
            }
        }
        return null;
    }

    async function handleNodeClick(node) {
        const distance = 40;
        const distRatio = 1 + distance/Math.hypot(node.x, node.y, node.z);
        Graph.cameraPosition(
            { x: node.x * distRatio, y: node.y * distRatio, z: node.z * distRatio },
            node, 1500
        );

        const nodeRes = await fetch(`/api/node/${node.id}`);
        const nodeData = await nodeRes.json();
        
        document.getElementById('panel-title').innerText = nodeData.name;
        document.getElementById('panel-badge').innerText = nodeData.type;
        document.getElementById('panel-meta').innerText = `File: ${nodeData.file}`;
        document.getElementById('panel-impact').innerText = `Impact Radius: ${nodeData.impact_size} downstream nodes`;
        
        const healthScore = document.getElementById('panel-health-score');
        const hScore = nodeData.health_score !== undefined ? nodeData.health_score : 100;
        healthScore.innerText = `${hScore}%`;
        healthScore.className = `health-score ${hScore > 80 ? 'green' : (hScore > 50 ? 'yellow' : 'red')}`;
        
        document.getElementById('panel-insight').innerText = nodeData.ai_insight || "Healthy";
        document.getElementById('panel-code').innerText = nodeData.code || "// No source code available";
        
        document.getElementById('context-panel').classList.add('active');
    }

    Graph.onNodeClick(handleNodeClick);
    Graph.onBackgroundClick(() => {
        document.getElementById('context-panel').classList.remove('active');
    });

    // Swarm Orchestrator Logic
    document.getElementById('spawn-btn').addEventListener('click', async () => {
        const name = document.getElementById('agent-name').value;
        const type = document.getElementById('agent-type').value;
        if (!name) return alert("Enter Agent Name");
        
        await fetch('/api/agents/spawn', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({name, type})
        });
        document.getElementById('agent-name').value = '';
    });

    const terminalPrompt = document.getElementById('terminal-prompt');
    terminalPrompt.addEventListener('keypress', async (e) => {
        if (e.key === 'Enter') {
            const prompt = terminalPrompt.value;
            terminalPrompt.value = '';
            await fetch('/api/terminal/send', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({prompt})
            });
        }
    });

    const searchBtn = document.getElementById('search-btn');
    const searchInput = document.getElementById('node-search');
    function performSearch() {
        const term = searchInput.value.toLowerCase();
        if (!term) return;
        const foundNode = nodes.find(n => n.name.toLowerCase().includes(term));
        if (foundNode) handleNodeClick(foundNode);
        else alert("Node not found!");
    }
    searchBtn.addEventListener('click', performSearch);
    searchInput.addEventListener('keypress', (e) => { if (e.key === 'Enter') performSearch(); });
    
    window.addEventListener('resize', () => {
        Graph.width(window.innerWidth).height(window.innerHeight);
    });

    // SSE Event Source
    const eventSource = new EventSource('/api/events');
    
    eventSource.addEventListener('roster_update', (e) => {
        swarmState = JSON.parse(e.data);
        renderRoster();
    });
    
    eventSource.addEventListener('tracker_update', (e) => {
        swarmState = JSON.parse(e.data);
        renderRoster();
        // Force re-render graph
        Graph.nodeThreeObject(Graph.nodeThreeObject())
             .linkColor(Graph.linkColor())
             .linkWidth(Graph.linkWidth())
             .linkDirectionalParticles(Graph.linkDirectionalParticles())
             .linkDirectionalParticleColor(Graph.linkDirectionalParticleColor());
    });
    
    eventSource.addEventListener('agent_thinking', (e) => {
        const data = JSON.parse(e.data);
        const statusBadge = document.getElementById(`hud-status-${data.agent}`);
        if (statusBadge) {
            statusBadge.className = `hud-status ${data.status}`;
            statusBadge.innerText = data.status === 'thinking' ? '🧠 Thinking...' : (data.status === 'executing' ? '⚡ Executing' : 'Idle');
        }
    });
    
    eventSource.addEventListener('terminal_log', (e) => {
        const data = JSON.parse(e.data);
        
        // Append to main terminal
        const logBox = document.getElementById('terminal-log');
        const div = document.createElement('div');
        div.className = 'log-line';
        div.innerHTML = `<span style="color:${data.color}; font-weight:bold;">[${data.agent}]</span> ${data.message}`;
        logBox.appendChild(div);
        logBox.scrollTo({ top: logBox.scrollHeight, behavior: 'smooth' });
        
        // Append to specific agent HUD if it exists and is not SYSTEM
        if (data.agent !== 'SYSTEM' && data.agent !== 'USER') {
            const hudLog = document.getElementById(`hud-log-${data.agent}`);
            if (hudLog) {
                const hudDiv = document.createElement('div');
                hudDiv.className = 'hud-log-line';
                hudDiv.innerText = data.message;
                hudLog.appendChild(hudDiv);
                hudLog.scrollTo({ top: hudLog.scrollHeight, behavior: 'smooth' });
            }
        }
    });

    function renderRoster() {
        const list = document.getElementById('agent-list');
        const hudContainer = document.getElementById('agent-huds-container');
        
        list.innerHTML = '';
        
        for (let name in swarmState) {
            let agent = swarmState[name];
            
            // Render Roster Item
            list.innerHTML += `
                <div class="agent-item">
                    <div class="agent-color" style="background:${agent.color};"></div>
                    <div class="agent-info">
                        <div class="agent-name">${agent.name} (${agent.type})</div>
                        <div class="agent-status">${agent.status}</div>
                    </div>
                </div>
            `;
            
            // Render Mind-Reading HUD
            if (!document.getElementById(`hud-${agent.name}`)) {
                const hud = document.createElement('div');
                hud.id = `hud-${agent.name}`;
                hud.className = 'agent-hud glass';
                hud.innerHTML = `
                    <div class="hud-header">
                        <div class="hud-title"><div class="hud-color-dot" style="background:${agent.color};"></div>${agent.name} (Mind Reader)</div>
                        <div class="hud-status" id="hud-status-${agent.name}">IDLE</div>
                    </div>
                    <div class="hud-log" id="hud-log-${agent.name}">
                        <div style="color:#666;">// Neural link established...</div>
                    </div>
                `;
                hudContainer.appendChild(hud);
            }
        }
    }

    // Language Localization
    let currentLang = 'en';
    const langToggleBtn = document.getElementById('lang-toggle');
    langToggleBtn.addEventListener('click', () => {
        currentLang = currentLang === 'en' ? 'id' : 'en';
        langToggleBtn.innerText = currentLang.toUpperCase();
        applyLanguage(currentLang);
    });

    function applyLanguage(lang) {
        document.querySelectorAll('.trans').forEach(el => {
            el.innerText = el.getAttribute('data-' + lang);
        });
        document.querySelectorAll('input[placeholder]').forEach(el => {
            const attr = el.getAttribute('data-' + lang);
            if (attr) el.placeholder = attr;
        });
    }
});
