import pathlib

cwd = pathlib.Path(__file__).parent
stafo_dir = cwd.parent / "stafo"

# FNL sources
fnl_md_path = stafo_dir / "data" / "nichtlinear" / "processed" / "formalized_statements_nl.md"
toy_md_path = cwd / "toy_object_cube.md"

# generated pyirk modules; stafo always writes `output.py`, so each module gets its own directory
build_dir = cwd / "build"
fnl_out_dir = build_dir / "fnl"
toy_out_dir = build_dir / "toy"

fnl_uri = "irk:/auto_import_formalized_statements_nl"
toy_uri = "irk:/toy_cube"

# OCSE modules the FNL builds on
ocse_load_dicts = [
    {"uri": "irk:/ocse/0.2/control_theory", "prefix": "ct", "module_name": "control_theory"},
    {"uri": "irk:/ocse/0.2/math", "prefix": "ma", "module_name": "math"},
]
