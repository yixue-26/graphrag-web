"""Build a GraphRagConfig for a dataset WITHOUT changing the process cwd.

GraphRAG's high-level ``graphrag.config.load_config.load_config`` hard-codes
``set_cwd=True`` (it calls ``os.chdir(config_path.parent)``). Because the
current working directory is process-global, calling that concurrently for
different datasets corrupts relative-path resolution. We instead call the
underlying ``graphrag_common.config.load_config`` loader with
``set_cwd=False`` and pre-resolve every relative path in the dataset's
``settings.yaml`` to an absolute path under the dataset root.

The set of path-bearing keys is derived by reading the raw settings.yaml
(sources verified against the deployed operation-dulce/settings.yaml):
input_storage.base_dir, output_storage.base_dir, reporting.base_dir,
cache.storage.base_dir, vector_store.db_uri, and the per-search prompt paths.
"""

from pathlib import Path

import yaml
from graphrag.config.models.graph_rag_config import GraphRagConfig
from graphrag_common.config import load_config as raw_load_config

# Section -> list of keys holding relative prompt paths.
_PROMPT_KEYS: dict[str, list[str]] = {
    "local_search": ["prompt"],
    "global_search": ["map_prompt", "reduce_prompt", "knowledge_prompt"],
    "drift_search": ["prompt", "reduce_prompt"],
    "basic_search": ["prompt"],
}


def _abs(root: Path, value: str) -> str:
    """Resolve a possibly-relative path under root."""
    p = Path(value)
    if not p.is_absolute():
        p = root / p
    return str(p)


def _build_overrides(root: Path, raw: dict) -> dict:
    """Produce config overrides that absolutize every relative path."""
    overrides: dict = {}

    def _set(section: str, key: str, val: str) -> None:
        overrides.setdefault(section, {})[key] = _abs(root, val)

    for section in ("input_storage", "output_storage", "reporting"):
        base = (raw.get(section) or {}).get("base_dir")
        if isinstance(base, str) and base:
            _set(section, "base_dir", base)

    cache_storage = (raw.get("cache") or {}).get("storage") or {}
    if isinstance(cache_storage.get("base_dir"), str) and cache_storage["base_dir"]:
        overrides.setdefault("cache", {}).setdefault("storage", {})["base_dir"] = _abs(
            root, cache_storage["base_dir"]
        )

    vector_store = raw.get("vector_store") or {}
    if isinstance(vector_store.get("db_uri"), str) and vector_store["db_uri"]:
        overrides.setdefault("vector_store", {})["db_uri"] = _abs(root, vector_store["db_uri"])

    for section, keys in _PROMPT_KEYS.items():
        sec = raw.get(section) or {}
        for key in keys:
            val = sec.get(key)
            if isinstance(val, str) and val:
                _set(section, key, val)

    return overrides


def build_config(dataset_root: Path) -> GraphRagConfig:
    """Load a GraphRagConfig for the dataset at dataset_root without chdir."""
    dataset_root = Path(dataset_root).resolve()
    settings_file = dataset_root / "settings.yaml"
    if not settings_file.is_file():  # pragma: no cover - defensive
        raise FileNotFoundError(f"settings.yaml not found in {dataset_root}")

    raw = yaml.safe_load(settings_file.read_text(encoding="utf-8")) or {}
    overrides = _build_overrides(dataset_root, raw)

    return raw_load_config(
        config_initializer=GraphRagConfig,
        config_path=dataset_root,
        overrides=overrides,
        set_cwd=False,
    )
