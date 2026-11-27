from pathlib import Path
import logging
import geopandas as gpd
import pandas as pd

# from _schemas import AreaPotential, PowerDensity
from _utils import filter_by_shapes_techs, map_values


logger = logging.getLogger(__name__)


def get_flow_cap_max(area_potential, power_density, tech):
    m2_to_km2 = 1e-6  # Convert m^2 to km^2
    logger.info(f"Calculating power potential for {tech}.")
    power_density = power_density.set_index("techs")["power_density_MW_per_km2"]

    area_potential = (
        area_potential
            .set_index("shape_id")
            .dropna(subset="sum")
            .drop(columns=["geometry"])
            .multiply({"sum": m2_to_km2})
    )

    logger.info(f"Multiply with power density of {tech}: {power_density[tech]} MW per km^2")
    power_potential = area_potential * power_density[tech]

    # formatting the result
    power_potential = power_potential.rename(columns={"sum": "flow_cap_max"})
    power_potential["techs"] = tech
    power_potential = power_potential[["techs", "flow_cap_max"]]
    power_potential = power_potential.reset_index()

    return power_potential


def main(
    path_area_potential: str | Path,
    path_power_densities: str | Path,
    path_shapes_techs: str | Path,
    map_shapes_to_nodes: str | Path,
    destination: str | Path,
):
    # load data
    power_densities = pd.read_csv(path_power_densities)
    area_potential = gpd.read_parquet(path_area_potential)
    shapes_techs = pd.read_parquet(path_shapes_techs)
    map_shapes_to_nodes = pd.read_parquet(map_shapes_to_nodes)

    # validate
    # power_densities = PowerDensity.validate(power_densities)
    # area_potential = AreaPotential.validate(area_potential)

    # calculate power potential
    power_potential = get_flow_cap_max(area_potential, power_densities, snakemake.wildcards.tech)

    # keep only techs that are available in the shape
    power_potential = filter_by_shapes_techs(power_potential, shapes_techs, map_shapes_to_nodes)

    # map shapes to nodes
    mapping = map_shapes_to_nodes.set_index("shape_id")["nodes"].to_dict()
    power_potential = map_values(power_potential, mapping, column="shape_id")
    power_potential = power_potential.rename(columns={"shape_id": "nodes"})

    power_potential.to_parquet(destination)


if __name__ == "__main__":
    logging.basicConfig(filename=snakemake.log[0], filemode="w", level=logging.INFO)
    main(
        path_area_potential=snakemake.input.area_potential,
        path_power_densities=snakemake.input.power_densities,
        path_shapes_techs=snakemake.input.shapes_techs,
        map_shapes_to_nodes=snakemake.input.map_shapes_to_nodes,
        destination=snakemake.output[0],
    )
