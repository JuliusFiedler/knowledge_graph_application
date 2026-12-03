"""build and load the pyirk modules for the applicability check (FNL graph + toy object)"""

import pathlib

import pyirk as p
from stafo import statement_to_kg as s2k

import config as c


def _needs_build(md_path: pathlib.Path, out_dir: pathlib.Path) -> bool:
    """True if there is no generated module yet or the FNL source is newer than it"""
    out = out_dir / "output.py"
    return not out.exists() or out.stat().st_mtime < md_path.stat().st_mtime


def _convert(md_path: pathlib.Path, out_dir: pathlib.Path, load_irk_modules: list, mod_uri: str) -> pathlib.Path:
    """convert an FNL markdown file with stafo into `out_dir/output.py`; returns its path"""
    out_dir.mkdir(parents=True, exist_ok=True)
    cm = s2k.ConversionManager(str(md_path), load_irk_modules=load_irk_modules, output_dir=str(out_dir), mod_uri=mod_uri)
    return pathlib.Path(cm.run())


def _register_uri(uri: str, path: pathlib.Path):
    """make a generated module findable by `load_mod_from_uri` (it is not part of an irk package)"""
    if not p.aux.STATES.available_modules_detected:
        p.aux.load_module_configs_from_general_config()
    p.aux.AVAILABLE_MODULES[uri] = str(path)


def load_graph(rebuild: bool = False):
    """build (if outdated) and load the FNL module and the toy module. Returns (fnl_mod, toy_mod)."""
    # reuse already loaded modules: reloading OCSE would rerun its `apply_theorems_to_systems()` over all items
    # (including FNL items, some of which have no R4) and fail
    p.ds.reuse_loaded_module = True

    fnl_path = c.fnl_out_dir / "output.py"
    if rebuild or _needs_build(c.fnl_md_path, c.fnl_out_dir):
        fnl_path = _convert(c.fnl_md_path, c.fnl_out_dir, c.ocse_load_dicts, c.fnl_uri)
    # default modname ("output"): `load_mod_from_uri` (used by stafo and by the toy module) looks it up under that name
    fnl_mod = p.irkloader.load_mod_from_path(str(fnl_path), prefix="fnl")
    _register_uri(c.fnl_uri, fnl_path)

    toy_path = c.toy_out_dir / "output.py"
    # the toy depends on the FNL keys, so it is rebuilt whenever the FNL was rebuilt
    if rebuild or _needs_build(c.toy_md_path, c.toy_out_dir) or toy_path.stat().st_mtime < fnl_path.stat().st_mtime:
        fnl_load_dict = {"uri": c.fnl_uri, "prefix": "fnl", "module_name": c.fnl_uri.split("/")[-1]}
        toy_path = _convert(c.toy_md_path, c.toy_out_dir, c.ocse_load_dicts + [fnl_load_dict], c.toy_uri)
    # own modname: the generated file is also named output.py
    toy_mod = p.irkloader.load_mod_from_path(str(toy_path), prefix="toy", modname="toy")

    return fnl_mod, toy_mod
