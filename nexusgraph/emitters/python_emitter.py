import ast

def emit_graph(engine):
    modules = [data['entity'] for (n, data) in engine.g.nodes(data=True) if data['entity'].node_type == 'Module']
    for module in modules:
        try:
            code = ast.unparse(module.ast_node)
            with open(module.file_path, 'w') as f:
                f.write(code)
        except Exception as e:
            print(f'Failed to emit {module.file_path}: {e}')