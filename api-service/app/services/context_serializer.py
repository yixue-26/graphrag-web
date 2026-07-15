"""Serialize graphrag context data (dict[str, DataFrame]) to JSON-safe records."""

from typing import Any

import pandas as pd


def serialize_context(context: Any) -> dict[str, list[dict]]:
    """Convert a graphrag context payload into a JSON-serializable dict.

    graphrag returns context as ``dict[str, pd.DataFrame]`` (occasionally a
    list of DataFrames). Each DataFrame is flattened to ``list[dict]`` via
    ``to_dict(orient="records")``. Non-DataFrame values are passed through
    only if already JSON-safe; otherwise their string form is used.
    """
    out: dict[str, list[dict]] = {}
    if not isinstance(context, dict):
        return out

    for key, value in context.items():
        if isinstance(value, pd.DataFrame):
            out[key] = value.to_dict(orient="records")
        elif isinstance(value, list) and value and isinstance(value[0], pd.DataFrame):
            out[key] = [row for df in value for row in df.to_dict(orient="records")]
        else:
            # Lossy fallback for unexpected types.
            try:
                import json

                json.dumps(value)
                out[key] = value  # type: ignore[assignment]
            except (TypeError, ValueError):
                out[key] = [{"value": str(value)}]
    return out
