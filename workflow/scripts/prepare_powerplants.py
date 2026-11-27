import logging

import pandas as pd

from _utils import filter_by_shapes_techs, map_values


logger = logging.getLogger(__name__)


def prepare_powerplants(df, shapes_techs, map_shapes_to_nodes, rename_columns, destination):
    # rename variables
    df = df.rename(columns=rename_columns)

    # keep only techs that are available in the shape
    df = filter_by_shapes_techs(df, shapes_techs, map_shapes_to_nodes)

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
    logging.basicConfig(filename=snakemake.log[0], filemode="w", level=logging.INFO)

    prepare_powerplants(
        df=pd.read_parquet(snakemake.input.data),
        shapes_techs=pd.read_parquet(snakemake.input.shapes_techs),
        map_shapes_to_nodes=pd.read_parquet(snakemake.input.map_shapes_to_nodes),
        rename_columns=snakemake.config["powerplants"]["rename_columns"],
        destination=snakemake.output[0],
    )
