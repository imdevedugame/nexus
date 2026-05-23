import ast
import os
from nexusgraph.core.graph import NodeEntity

class PythonParserVisitor(ast.NodeVisitor):
    def __init__(self, engine, filepath):
        self.engine = engine
        self.filepath = filepath
        self.node_stack = []

    def process(self):
        with open(self.filepath, 'r') as f:
            code = f.read()
        try:
            tree = ast.parse(code)
            module_name = os.path.basename(self.filepath)
            module_node = NodeEntity('Module', module_name, self.filepath, tree)
            self.engine.add_node(module_node)
            self.node_stack.append(module_node)
            self.visit(tree)
            self.node_stack.pop()
        except Exception as e:
            pass

    def visit_ClassDef(self, node):
        class_node = NodeEntity('ClassDef', node.name, self.filepath, node)
        self.engine.add_node(class_node)
        if self.node_stack:
            self.engine.add_edge(self.node_stack[-1].id, class_node.id, 'CONTAINS')
        self.node_stack.append(class_node)
        self.generic_visit(node)
        self.node_stack.pop()

    def visit_FunctionDef(self, node):
        func_node = NodeEntity('FunctionDef', node.name, self.filepath, node)
        self.engine.add_node(func_node)
        if self.node_stack:
            self.engine.add_edge(self.node_stack[-1].id, func_node.id, 'CONTAINS')
        self.node_stack.append(func_node)
        self.generic_visit(node)
        self.node_stack.pop()
        
    def visit_Call(self, node):
        called_name = None
        if isinstance(node.func, ast.Name):
            called_name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            called_name = node.func.attr
            
        if called_name and self.node_stack:
            caller_node = self.node_stack[-1]
            if caller_node.node_type in ('FunctionDef', 'ClassDef', 'Module'):
                ref_node = NodeEntity('CallReference', called_name, self.filepath, None)
                self.engine.add_node(ref_node)
                self.engine.add_edge(caller_node.id, ref_node.id, 'CALLS')
                
        self.generic_visit(node)

def ingest_directory(engine, directory):
    for root, _, files in os.walk(directory):
        for file in files:
            if file.endswith('.py') and 'venv' not in root:
                filepath = os.path.join(root, file)
                visitor = PythonParserVisitor(engine, filepath)
                visitor.process()
                
    call_refs = [data['entity'] for n, data in engine.g.nodes(data=True) if data['entity'].node_type == 'CallReference']
    func_defs = {data['entity'].name: data['entity'] for n, data in engine.g.nodes(data=True) if data['entity'].node_type in ('FunctionDef', 'ClassDef')}
    
    for ref in call_refs:
        if ref.name in func_defs:
            target = func_defs[ref.name]
            callers = [u for u, v, d in engine.g.in_edges(ref.id, data=True) if d.get('type') == 'CALLS']
            for caller_id in callers:
                engine.add_edge(caller_id, target.id, 'CALLS')