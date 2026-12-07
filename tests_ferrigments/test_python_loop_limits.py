import ast
from pathlib import Path

import pytest

import ferrigments
from ferrigments import RegexBudgetExceeded, _loop_limits, lex
from ferrigments.lexers import get_lexer_by_name


@pytest.mark.parametrize('budget', [None, 100_000])
def test_loop_limit_raises_the_highlighting_error(monkeypatch, budget):
    monkeypatch.setattr(_loop_limits, '_MAX_LOOP_STEPS', 2)
    with pytest.raises(RegexBudgetExceeded, match='Python loop iteration limit exhausted'):
        list(lex('a + b\n', get_lexer_by_name('python'), budget=budget))


def test_while_loops_spend_a_step_before_running_the_body():
    for path in Path(ferrigments.__file__).parent.rglob('*.py'):
        tree = ast.parse(path.read_bytes(), str(path))
        parents = {child: parent for parent in ast.walk(tree)
                   for child in ast.iter_child_nodes(parent)}
        for loop in (node for node in ast.walk(tree) if isinstance(node, ast.While)):
            location = f'{path}:{loop.lineno}'
            first = loop.body[0]
            assert isinstance(first, ast.Expr), location
            step = first.value
            assert isinstance(step, ast.Call), location
            assert isinstance(step.func, ast.Name) and step.func.id == 'next', location
            assert len(step.args) == 1 and isinstance(step.args[0], ast.Name), location

            counter = step.args[0].id
            scope = parents[loop]
            while not isinstance(scope, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef)):
                scope = parents[scope]
            assert any(
                isinstance(node, ast.Assign)
                and node.lineno < loop.lineno
                and any(isinstance(target, ast.Name) and target.id == counter for target in node.targets)
                and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name)
                and node.value.func.id == '_loop_steps'
                for node in ast.walk(scope)
            ), location
