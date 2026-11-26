import logging

import pandas as pd

logger = logging.getLogger(__name__)


def prepare_techs(techs_config: dict, destination: str) -> None:
    """Write the list of technologies defined in the config as a model file."""
    techs = pd.DataFrame({"techs": list(techs_config)})
    logger.info(f"Writing {len(techs)} techs: {techs['techs'].tolist()}")
    techs.to_parquet(destination, index=False)


if __name__ == "__main__":
    prepare_techs(snakemake.config["techs"], snakemake.output[0])
