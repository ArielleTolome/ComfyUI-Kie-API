"""ComfyUI-Kie-API package entry.

Import is deferred so unit tests that only need kie_api.* helpers can collect
without loading the full ComfyUI node graph.
"""

def _load():
    try:
        from .nodes import NODE_CLASS_MAPPINGS as base_m
        from .nodes import NODE_DISPLAY_NAME_MAPPINGS as base_d
        from .nodes_market import NODE_CLASS_MAPPINGS as market_m
        from .nodes_market import NODE_DISPLAY_NAME_MAPPINGS as market_d
    except ImportError:
        from nodes import NODE_CLASS_MAPPINGS as base_m
        from nodes import NODE_DISPLAY_NAME_MAPPINGS as base_d
        from nodes_market import NODE_CLASS_MAPPINGS as market_m
        from nodes_market import NODE_DISPLAY_NAME_MAPPINGS as market_d
    return {**base_m, **market_m}, {**base_d, **market_d}


def __getattr__(name):
    if name in ("NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"):
        mappings, display = _load()
        globals()["NODE_CLASS_MAPPINGS"] = mappings
        globals()["NODE_DISPLAY_NAME_MAPPINGS"] = display
        return globals()[name]
    raise AttributeError(name)


# ComfyUI imports these names at load time — populate eagerly when possible.
try:
    NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS = _load()
except Exception:
    # Leave unset; ComfyUI load path will raise a clearer error if broken.
    pass

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
