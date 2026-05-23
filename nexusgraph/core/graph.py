import networkx as nx
import uuid

class NodeEntity:

    def __init__(self, node_type, name, file_path=None, ast_node=None):
        self.id = str(uuid.uuid4())
        self.node_type = node_type
        self.name = name
        self.file_path = file_path
        self.ast_node = ast_node

    def __repr__(self):
        return f'<{self.node_type}: {self.name}>'

class NexusGraphEngine:

    def __init__(self):
        self.g = nx.MultiDiGraph()
        self.nodes_index = {}

    def add_node(self, node_entity):
        self.nodes_index[node_entity.id] = node_entity
        self.g.add_node(node_entity.id, entity=node_entity)
        return node_entity

    def add_edge(self, source_id, target_id, edge_type):
        self.g.add_edge(source_id, target_id, type=edge_type)

    def find_nodes_by_name(self, name):
        return [data['entity'] for (n, data) in self.g.nodes(data=True) if data['entity'].name == name]

    def get_stats(self):
        return {'num_nodes': self.g.number_of_nodes(), 'num_edges': self.g.number_of_edges()}