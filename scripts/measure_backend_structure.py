"""Mede estrutura Python sem importar a aplicação ou acessar dados pessoais.

Execute na raiz: python scripts/measure_backend_structure.py > estrutura.json
Linhas físicas incluem comentários e linhas vazias. O tamanho de uma função
vai de def/async def ao último nó, incluindo funções aninhadas e sem decoradores.
"""

import ast
import json
from pathlib import Path


def measure_file(path):
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    functions = []

    def visit(node, parents=()):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append({
                "name": ".".join((*parents, node.name)),
                "line": node.lineno,
                "physical_lines": node.end_lineno - node.lineno + 1,
                "parameters": len(node.args.posonlyargs) + len(node.args.args)
                + len(node.args.kwonlyargs) + bool(node.args.vararg)
                + bool(node.args.kwarg),
            })
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            parents = (*parents, node.name)
        for child in ast.iter_child_nodes(node):
            visit(child, parents)

    visit(tree)
    return {
        "path": path.as_posix(),
        "physical_lines": len(source.splitlines()),
        "classes": sum(isinstance(node, ast.ClassDef) for node in ast.walk(tree)),
        "functions": functions,
    }


if __name__ == "__main__":
    groups = {}
    for name, root in [("production", "backend/src"),
                       ("tests", "backend/tests"),
                       ("migrations", "backend/alembic")]:
        files = [measure_file(path) for path in sorted(Path(root).rglob("*.py"))]
        functions = [function for file in files for function in file["functions"]]
        groups[name] = {
            "summary": {
                "files": len(files),
                "physical_lines": sum(file["physical_lines"] for file in files),
                "classes": sum(file["classes"] for file in files),
                "functions": len(functions),
                "functions_over_50_lines": sum(f["physical_lines"] > 50 for f in functions),
                "functions_over_100_lines": sum(f["physical_lines"] > 100 for f in functions),
            },
            "files": files,
        }
    print(json.dumps(groups, ensure_ascii=False, indent=2))
