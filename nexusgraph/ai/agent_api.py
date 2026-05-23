import ast

class SecurityValidator(ast.NodeVisitor):
    """
    Validates AST nodes to prevent arbitrary code injection.
    Disallows imports, exec, eval, and other potentially dangerous calls.
    """
    def visit_Import(self, node):
        raise ValueError("Security Error: Import statements are not allowed.")

    def visit_ImportFrom(self, node):
        raise ValueError("Security Error: ImportFrom statements are not allowed.")

    def visit_Call(self, node):
        # Prevent calls to potentially dangerous built-ins or attributes
        if isinstance(node.func, ast.Name):
            if node.func.id in {'eval', 'exec', 'compile', 'globals', 'locals', 'getattr', 'setattr', 'delattr', 'open', 'input'}:
                raise ValueError(f"Security Error: Calling '{node.func.id}' is not allowed.")
        elif isinstance(node.func, ast.Attribute):
            if node.func.attr in {'system', 'popen', 'spawn', 'call', 'run'}:
                raise ValueError(f"Security Error: Calling '{node.func.attr}' is not allowed.")
        self.generic_visit(node)

class AgentAPI:

    def __init__(self, engine):
        self.engine = engine

    def get_summary(self):
        return self.engine.get_stats()

    def modify_function(self, func_name, new_code):
        nodes = self.engine.find_nodes_by_name(func_name)
        if not nodes:
            return (False, f'Function {func_name} not found')
        target = nodes[0]
        try:
            dummy = f'def dummy():\n'
            for line in new_code.strip().split('\n'):
                dummy += f'    {line}\n'
            new_ast = ast.parse(dummy).body[0].body
            
            validator = SecurityValidator()
            for node in new_ast:
                validator.visit(node)
                
            target.ast_node.body = new_ast
            return (True, f'Modified {func_name} successfully in Graph.')
        except ValueError as e:
            return (False, f"Security validation failed: {str(e)}")
        except Exception as e:
            return (False, str(e))