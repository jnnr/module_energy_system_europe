"""Construct the techs available at each node.

Availability is decided per shape (via the shape_class of each tech in the config)
and then mapped to nodes. A node offers a tech if any of its shapes allows it.
"""
import logging

import geopandas as gpd
import pandas as pd

logger = logging.getLogger(__name__)


def _as_list(value) -> list:
    return [value] if isinstance(value, str) else list(value)


def construct_shapes_techs(shapes: pd.DataFrame, techs_config: dict) -> pd.DataFrame:
    """Cartesian product of shapes and techs, restricted to matching shape classes."""
    allowed = pd.DataFrame(
        [
            (tech, shape_class)
            for tech, settings in techs_config.items()
            for shape_class in _as_list(settings["shape_class"])
        ],
        columns=["techs", "shape_class"],
    )
    shapes_techs = shapes[["shape_id", "shape_class"]].merge(allowed, on="shape_class")
    return shapes_techs[["shape_id", "techs"]].sort_values(["shape_id", "techs"]).reset_index(drop=True)


def map_shapes_techs_to_nodes(shapes_techs: pd.DataFrame, map_shapes_to_nodes: pd.DataFrame) -> pd.DataFrame:
    """Map shape-level availability to nodes and drop duplicates."""
    unmapped = set(shapes_techs["shape_id"]) - set(map_shapes_to_nodes["shape_id"])
    if unmapped:
        raise ValueError(f"Shapes are not mapped to nodes: {unmapped}")
    nodes_techs = (
        shapes_techs
        .merge(map_shapes_to_nodes[["shape_id", "nodes"]], on="shape_id")
        [["nodes", "techs"]]
        .drop_duplicates()
        .sort_values(["nodes", "techs"])
        .reset_index(drop=True)
    )
    return nodes_techs


if __name__ == "__main__":
    logging.basicConfig(filename=snakemake.log[0], filemode="w", level=logging.INFO)
    techs_config = snakemake.params.techs

    shapes = gpd.read_parquet(snakemake.input.shapes)
    map_shapes_to_nodes = pd.read_parquet(snakemake.input.map_shapes_to_nodes)

    shapes_techs = construct_shapes_techs(shapes, techs_config)
    techs = map_shapes_techs_to_nodes(shapes_techs, map_shapes_to_nodes)

    unused = set(techs_config) - set(techs["techs"])
    if unused:
        logger.warning(f"Techs are not available at any node: {sorted(unused)}")
    logger.info(f"{len(techs)} (nodes, techs) pairs for {techs['nodes'].nunique()} nodes and {techs['techs'].nunique()} techs.")

    shapes_techs.to_parquet(snakemake.output.shapes_techs, index=False)
    techs.to_parquet(snakemake.output.techs, index=False)
