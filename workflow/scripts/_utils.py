"""Helpers shared by the prepare scripts."""
import logging

import pandas as pd

logger = logging.getLogger(__name__)


def map_values(data: pd.Series | pd.DataFrame, mapping: dict, column=None) -> pd.Series | pd.DataFrame:
    data_mapped = data.copy()
    if column is not None:
        not_mapped = data_mapped.loc[~data_mapped[column].isin(mapping.keys()), column]
        if not_mapped.any():
            raise ValueError(f"Some values in column '{column}' are not present in the mapping: {not_mapped.unique()}")
        data_mapped[column] = data_mapped[column].replace(mapping)
    else:
        not_mapped = data_mapped[~data_mapped.isin(mapping.keys()).all(axis=1)]
        if not_mapped.any().any():
            raise ValueError(f"Some values in the data are not present in the mapping: {not_mapped.unique()}")
        data_mapped = data_mapped.replace(mapping)
    return data_mapped


def filter_by_shapes_techs(
    df: pd.DataFrame, shapes_techs: pd.DataFrame, map_shapes_to_nodes: pd.DataFrame
) -> pd.DataFrame:
    """Keep only rows whose (shape_id, techs) pair is available according to shapes_techs.

    Raises an error if the data contains shapes that are not in map_shapes_to_nodes.
    Logs the rows that are dropped because their tech is not available in their shape.
    """
    unknown_shapes = set(df["shape_id"]) - set(map_shapes_to_nodes["shape_id"])
    if unknown_shapes:
        raise ValueError(f"Data contains unknown shapes: {sorted(unknown_shapes)}")

    filtered = df.merge(shapes_techs[["shape_id", "techs"]], on=["shape_id", "techs"], how="inner")

    n_dropped = len(df) - len(filtered)
    if n_dropped:
        kept = set(zip(filtered["shape_id"], filtered["techs"]))
        dropped = df[[pair not in kept for pair in zip(df["shape_id"], df["techs"])]]
        logger.warning(
            f"Dropped {n_dropped} of {len(df)} rows whose tech is not available in their shape. "
            f"Rows per tech: {dropped['techs'].value_counts().to_dict()}"
        )
    return filtered
