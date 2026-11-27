import pandas as pd
import geopandas as gpd
from pathlib import Path
import logging


logger = logging.getLogger(__name__)


def techs_by_shape_class(techs: dict, shape_class: str) -> list[str]:
    def _as_list(value):
        return [value] if isinstance(value, str) else list(value)
    return [tech for tech, settings in techs.items() if shape_class in _as_list(settings["shape_class"])]


class ShapeTechMatcher:
    def __init__(self, shapes: gpd.GeoDataFrame, techs_land: list[str], techs_maritime: list[str]):
        self.shapes = shapes
        self.techs = dict(
            land=techs_land,
            maritime=techs_maritime,
        )

    def shape_matches_tech(self, shape_id, tech):
        shape_class = self.shapes.loc[self.shapes["shape_id"] == shape_id, "shape_class"]
        assert len(shape_class) == 1
        shape_class = shape_class.iloc[0]
        matches = tech in self.techs[shape_class]
        return matches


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


def prepare_powerplants(df, techs_land, techs_maritime, map_shapes_to_nodes, rename_columns, destination):
    # rename variables
    df = df.rename(columns=rename_columns)
    
    # select shape_class that matches for tech
    if not df.empty:
        matcher = ShapeTechMatcher(shapes, techs_land, techs_maritime)
        condition = df.apply(lambda row: matcher.shape_matches_tech(row["shape_id"], row["techs"]), axis=1)
        df = df.loc[condition]

    # map shapes to nodes
    mapping = dict(map_shapes_to_nodes.set_index("shape_id")["nodes"])
    df = map_values(df, mapping, column="shape_id")
    df = df.rename(columns={"shape_id": "nodes"})

    df = df.loc[:, ["nodes"] + list(rename_columns.values())]
    df = df.reset_index(drop=True)

    # groupby and sum total capacities
    df = df.groupby(["nodes", "techs"], as_index=False).sum()

    df.to_parquet(destination, index=False)


if __name__ == "__main__":
    df = pd.read_parquet(snakemake.input.data)
    techs_land = techs_by_shape_class(snakemake.config["techs"], "land")
    techs_maritime = techs_by_shape_class(snakemake.config["techs"], "maritime")
    shapes = gpd.read_parquet(snakemake.input.shapes)
    map_shapes_to_nodes = pd.read_parquet(snakemake.input.map_shapes_to_nodes)
    rename_columns = snakemake.config["powerplants"]["rename_columns"]

    prepare_powerplants(
        df,
        techs_land=techs_land,
        techs_maritime=techs_maritime,
        map_shapes_to_nodes=map_shapes_to_nodes,
        rename_columns=rename_columns,
        destination=snakemake.output[0],
    )
