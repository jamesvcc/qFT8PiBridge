# Check ST7789 addressing and viewport calculations.
"""Regression: align the ST7789 viewport with the Mini PiTFT controller mode."""
import ast
from pathlib import Path
tree = ast.parse(Path('qft8_hardware.py').read_text())
cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'TftDisplay')
init = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == '__init__')
commands = [n for n in ast.walk(init) if isinstance(n, ast.Call) and ast.unparse(n.func) == 'self.command']
assert any(len(n.args) == 2 and isinstance(n.args[0], ast.Constant) and n.args[0].value == 0x36
           and isinstance(n.args[1], ast.Constant) and n.args[1].value == b'\xc0' for n in commands)
print('PASS: Mini PiTFT MADCTL matches the row-80 viewport.')
