from pathlib import Path
import logging

import pandas as pd

from _schemas import Nodes, Techs, NodeTechs, Links, NodeTimeSeries, ConsistentModel


logger = logging.getLogger(__name__)


SCHEMAS = {
    "nodes": Nodes,
    "techs": Techs,
    "node_techs": NodeTechs,
    "links": Links,
    "node_time_series": NodeTimeSeries,
}


def validate_schema(df, schema):
    if schema not in SCHEMAS:
        raise ValueError(f"Unknown schema: {schema}")
    return SCHEMAS[schema].validate(df)


logger = logging.getLogger()


if __name__ == "__main__":

    warnings = False

    model = {
        "nodes": {},
        "techs": {},
        "node_techs": {},
        "links": {},
        "node_time_series": {}
    }

    for file, model_file in snakemake.config["model_files"].items():
        file_path = Path(snakemake.params.base_path) / file
        schema = model_file["schema"]

        table = pd.read_parquet(file_path)
        try:
            validate_schema(table, schema)
        except Exception as e:
            logger.warning(f"{file} does not match schema '{schema}': {e}")
            warnings = True
        model[schema][file] = table
    
    try:
        ConsistentModel(**model)
        logger.info("Model is consistent.")
    except Exception as e:
        logger.warning(e)
        warnings = True

    if not warnings:
        with open(snakemake.output[0], "w") as f:
            f.write("All files are valid under the given config.")
