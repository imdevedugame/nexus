import networkx as nx

class GraphAnalyzer:
    def __init__(self, engine):
        self.engine = engine
        self.g = engine.g

    def get_blast_radius(self, node_id):
        try:
            # descendants shows all nodes connected downstream
            descendants = nx.descendants(self.g, node_id)
            return [self.g.nodes[n]['entity'] for n in descendants]
        except nx.NetworkXError:
            return []

    def get_node_health(self, node_id):
        if node_id not in self.g:
            return {"score": 100, "status": "green", "insight": "Healthy"}
            
        entity = self.g.nodes[node_id]['entity']
        in_deg = self.g.in_degree(node_id)
        out_deg = self.g.out_degree(node_id)
        
        score = 100
        insight = "Node appears healthy and well-isolated."
        
        # Deduct for high coupling (God Object trait)
        if in_deg + out_deg > 15:
            score -= 40
            insight = f"Critical Tech Debt! This node is a God Object with {in_deg+out_deg} connections. AI highly recommends splitting."
        elif in_deg + out_deg > 7:
            score -= 20
            insight = f"Warning: High coupling detected ({in_deg+out_deg} connections). Consider refactoring."
            
        # Deduct for long blast radius
        radius = len(self.get_blast_radius(node_id))
        if radius > 10:
            score -= 20
            insight += f" High blast radius ({radius} downstream nodes)."
            
        score = max(0, score)
        if score > 80:
            status = "green"
        elif score > 50:
            status = "yellow"
        else:
            status = "red"
            
        return {"score": score, "status": status, "insight": insight}

    def detect_circular_dependencies(self):
        try:
            cycles = list(nx.simple_cycles(self.g))
            # Filter out self-loops (length 1) caused by recursive or ambiguous calls
            return [c for c in cycles if len(c) > 1]
        except:
            return []
            
    def get_god_objects(self, threshold=5):
        gods = []
        for n in self.g.nodes():
            deg = self.g.degree(n)
            if deg > threshold:
                gods.append((self.g.nodes[n]['entity'], deg))
        return sorted(gods, key=lambda x: x[1], reverse=True)
