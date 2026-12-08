import ast
import io
import zipfile
from collections import defaultdict
from pathlib import PurePosixPath
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile

app = FastAPI(
    title="CodeLens Code Understanding Service",
    version="1.1.0",
    description="Parses Python projects, extracts symbols, and builds import dependency graphs.",
)

MAX_ZIP_SIZE = 20 * 1024 * 1024
MAX_TOTAL_SIZE = 50 * 1024 * 1024
MAX_FILES = 1000
MAX_PYTHON_FILES = 300


class ProjectVisitor(ast.NodeVisitor):
    """Collect functions, classes, imports, calls, and their enclosing scopes."""

    def __init__(self):
        self.imports = []
        self.functions = []
        self.classes = []
        self.calls = []
        self.scope_stack = []

    def visit_Import(self, node):
        for alias in node.names:
            self.imports.append({
                "module": alias.name,
                "name": None,
                "alias": alias.asname,
                "level": 0,
                "line": node.lineno,
            })
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        self.imports.append({
            "module": node.module,
            "name": [alias.name for alias in node.names],
            "aliases": [
                {"name": alias.name, "alias": alias.asname}
                for alias in node.names
            ],
            "level": node.level,
            "line": node.lineno,
        })
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        self._record_function(node, is_async=False)

    def visit_AsyncFunctionDef(self, node):
        self._record_function(node, is_async=True)

    def _record_function(self, node, is_async):
        parent = self.scope_stack[-1] if self.scope_stack else None
        self.functions.append({
            "name": node.name,
            "qualified_name": ".".join(self.scope_stack + [node.name]),
            "parent": parent,
            "line": node.lineno,
            "end_line": node.end_lineno,
            "is_async": is_async,
            "arguments": [arg.arg for arg in node.args.args],
            "decorators": [
                ast.unparse(decorator) for decorator in node.decorator_list
            ],
        })

        self.scope_stack.append(node.name)
        self.generic_visit(node)
        self.scope_stack.pop()

    def visit_ClassDef(self, node):
        parent = self.scope_stack[-1] if self.scope_stack else None
        self.classes.append({
            "name": node.name,
            "qualified_name": ".".join(self.scope_stack + [node.name]),
            "parent": parent,
            "line": node.lineno,
            "end_line": node.end_lineno,
            "bases": [ast.unparse(base) for base in node.bases],
            "methods": [
                child.name
                for child in node.body
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
            ],
        })

        self.scope_stack.append(node.name)
        self.generic_visit(node)
        self.scope_stack.pop()

    def visit_Call(self, node):
        try:
            call_name = ast.unparse(node.func)
        except Exception:
            call_name = "unknown"

        self.calls.append({
            "name": call_name,
            "line": node.lineno,
            "scope": ".".join(self.scope_stack) if self.scope_stack else None,
        })
        self.generic_visit(node)


def is_safe_zip_path(name: str) -> bool:
    normalized = name.replace("\\", "/")
    path = PurePosixPath(normalized)
    return (
        not path.is_absolute()
        and ".." not in path.parts
        and bool(path.parts)
        and not (len(normalized) >= 2 and normalized[1] == ":")
    )


def module_name_from_path(path: str) -> str:
    """Convert a path to a dotted module name."""
    parts = list(PurePosixPath(path).with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def build_module_index(python_paths: list) -> dict:
    """
    Map dotted module names to file paths.
    Keep all matches so duplicate module names are not silently overwritten.
    """
    index = defaultdict(list)
    for path in python_paths:
        name = module_name_from_path(path)
        if name:
            index[name].append(path)
    return dict(index)


def resolve_module(module: Optional[str], module_index: dict) -> Optional[str]:
    """Resolve a module name, including a unique match under a ZIP root folder."""
    if not module:
        return None

    target = module.strip(".")
    candidates = []

    for module_name, paths in module_index.items():
        if module_name == target or module_name.endswith("." + target):
            candidates.extend(paths)

    candidates = sorted(set(candidates))
    return candidates[0] if len(candidates) == 1 else None


def get_package_parts(file_path: str) -> list:
    """Return the package context used to resolve relative imports."""
    path = PurePosixPath(file_path)
    parts = list(path.with_suffix("").parts)

    if path.name == "__init__.py":
        return parts

    return parts[:-1]


def get_local_imports(file_path: str, imports: list, module_index: dict) -> list:
    """Resolve absolute and relative imports to files within this project."""
    dependencies = set()
    package_parts = get_package_parts(file_path)

    for item in imports:
        module = item["module"]
        level = item["level"]
        imported_names = item["name"] or []

        if level > 0:
            remove_count = level - 1
            if remove_count > len(package_parts):
                continue

            base_parts = package_parts[:len(package_parts) - remove_count]

            if module:
                base_parts.extend(module.split("."))

            base_module = ".".join(base_parts)

            # "from . import x" may refer to the package itself and/or child modules.
            if base_module:
                package_target = resolve_module(base_module, module_index)
                if package_target:
                    dependencies.add(package_target)

            for imported_name in imported_names:
                if imported_name == "*":
                    continue

                child_module = ".".join(
                    base_parts + imported_name.split(".")
                )
                child_target = resolve_module(child_module, module_index)
                if child_target:
                    dependencies.add(child_target)

        else:
            if module:
                target = resolve_module(module, module_index)
                if target:
                    dependencies.add(target)

                # "from package import submodule" can point to package.submodule.
                for imported_name in imported_names:
                    if imported_name == "*":
                        continue
                    child_target = resolve_module(
                        f"{module}.{imported_name}", module_index
                    )
                    if child_target:
                        dependencies.add(child_target)

    dependencies.discard(file_path)
    return sorted(dependencies)


def find_circular_dependencies(graph: dict) -> list:
    """Find strongly connected components using Tarjan's algorithm."""
    index = 0
    stack = []
    on_stack = set()
    indexes = {}
    low_links = {}
    cycles = []

    def strong_connect(node):
        nonlocal index

        indexes[node] = index
        low_links[node] = index
        index += 1
        stack.append(node)
        on_stack.add(node)

        for neighbor in graph.get(node, []):
            if neighbor not in indexes:
                strong_connect(neighbor)
                low_links[node] = min(low_links[node], low_links[neighbor])
            elif neighbor in on_stack:
                low_links[node] = min(low_links[node], indexes[neighbor])

        if low_links[node] == indexes[node]:
            component = []
            while stack:
                member = stack.pop()
                on_stack.remove(member)
                component.append(member)
                if member == node:
                    break

            if len(component) > 1:
                cycles.append(sorted(component))
            elif node in graph.get(node, []):
                cycles.append([node])

    for node in graph:
        if node not in indexes:
            strong_connect(node)

    return sorted(cycles)


def analyze_python_file(file_path: str, source: str) -> dict:
    try:
        tree = ast.parse(source, filename=file_path)
    except SyntaxError as exc:
        return {
            "path": file_path,
            "status": "syntax_error",
            "syntax_error": {
                "message": exc.msg,
                "line": exc.lineno,
                "offset": exc.offset,
            },
            "imports": [],
            "functions": [],
            "classes": [],
            "calls": [],
        }

    visitor = ProjectVisitor()
    visitor.visit(tree)

    return {
        "path": file_path,
        "status": "parsed",
        "syntax_error": None,
        "imports": visitor.imports,
        "functions": visitor.functions,
        "classes": visitor.classes,
        "calls": visitor.calls,
    }


@app.get("/")
def root():
    return {
        "service": "code-understanding",
        "version": "1.1.0",
        "description": "Python AST parsing, symbol extraction, and dependency graph generation",
        "endpoint": "POST /analyze",
    }


@app.get("/health")
def health():
    return {"status": "healthy", "service": "code-understanding"}


@app.post("/analyze")
async def analyze_project(file: UploadFile = File(...)):
    """Inspect a ZIP archive in memory. Uploaded Python code is never executed."""
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Please upload a .zip file.")

    archive_bytes = await file.read(MAX_ZIP_SIZE + 1)
    if len(archive_bytes) > MAX_ZIP_SIZE:
        raise HTTPException(status_code=413, detail="ZIP file exceeds the 20 MB upload limit.")
    if not archive_bytes:
        raise HTTPException(status_code=400, detail="The uploaded ZIP file is empty.")

    try:
        archive = zipfile.ZipFile(io.BytesIO(archive_bytes))
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Invalid or corrupted ZIP file.")

    python_sources = {}
    total_uncompressed_size = 0
    entries = archive.infolist()

    if len(entries) > MAX_FILES:
        raise HTTPException(status_code=413, detail=f"ZIP contains more than {MAX_FILES} entries.")

    for entry in entries:
        if entry.is_dir():
            continue

        if not is_safe_zip_path(entry.filename):
            raise HTTPException(
                status_code=400,
                detail=f"Unsafe path found in ZIP: {entry.filename}",
            )

        unix_mode = (entry.external_attr >> 16) & 0o170000
        if unix_mode == 0o120000:
            raise HTTPException(status_code=400, detail="Symbolic links are not allowed.")

        total_uncompressed_size += entry.file_size
        if total_uncompressed_size > MAX_TOTAL_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Uncompressed ZIP contents exceed 50 MB.",
            )

        if entry.filename.lower().endswith(".py"):
            if len(python_sources) >= MAX_PYTHON_FILES:
                raise HTTPException(
                    status_code=413,
                    detail=f"ZIP contains more than {MAX_PYTHON_FILES} Python files.",
                )

            try:
                content = archive.read(entry)
                source = content.decode("utf-8")
            except UnicodeDecodeError:
                source = content.decode("utf-8", errors="replace")
            except (OSError, RuntimeError, zipfile.BadZipFile):
                raise HTTPException(
                    status_code=400,
                    detail=f"Could not read {entry.filename}",
                )

            python_sources[entry.filename] = source

    archive.close()

    if not python_sources:
        raise HTTPException(status_code=400, detail="No Python (.py) files were found in the ZIP.")

    module_index = build_module_index(list(python_sources.keys()))
    file_results = [
        analyze_python_file(path, source)
        for path, source in python_sources.items()
    ]

    graph = {}
    for result in file_results:
        source_path = result["path"]
        if result["status"] == "syntax_error":
            graph[source_path] = []
        else:
            graph[source_path] = get_local_imports(
                source_path, result["imports"], module_index
            )

    edges = [
        {"source": source_path, "target": target_path}
        for source_path, targets in graph.items()
        for target_path in targets
    ]

    cycles = find_circular_dependencies(graph)
    syntax_errors = [
        {"file": result["path"], **result["syntax_error"]}
        for result in file_results
        if result["status"] == "syntax_error"
    ]

    return {
        "project": file.filename,
        "summary": {
            "total_python_files": len(python_sources),
            "successfully_parsed": sum(
                1 for result in file_results if result["status"] == "parsed"
            ),
            "syntax_error_count": len(syntax_errors),
            "dependency_count": len(edges),
            "circular_dependency_count": len(cycles),
        },
        "files": file_results,
        "dependency_graph": {
            "nodes": [{"id": path, "label": path} for path in python_sources],
            "edges": edges,
        },
        "circular_dependencies": cycles,
        "syntax_errors": syntax_errors,
    }
