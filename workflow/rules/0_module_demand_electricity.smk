MODULE_NAME = "module_demand_electricity"
configfile: MODULE_CONFIG_DIR / f"{MODULE_NAME}.yaml"


def config_module_demand_electricity():
    def to_YYYY_MM_DD(year):
        return f"{year}-01-01"

    module_config = copy.deepcopy(config[MODULE_NAME])
    module_config["temporal_scope"]["start"] = to_YYYY_MM_DD(config["year_start"])
    module_config["temporal_scope"]["end"] = to_YYYY_MM_DD(config["year_end"])
    module_config["temporal_scope"]["frequency"] = config["temporal_resolution"]
    return module_config


module module_demand_electricity:
    snakefile:
        github(
            "modelblocks-org/module_demand_electricity",
            path="workflow/Snakefile",
            tag="v0.2.0"
        )
    pathvars: 
        logs="results/module_demand_electricity/logs",
        resources="results/module_demand_electricity/resources",
        results="results/module_demand_electricity/results",
        shapes="results/module_geo_boundaries/results/{shape}/shapes.parquet",
        token_entsoe="resources/user/module_demand_electricity/token_entsoe.txt"
    config: config_module_demand_electricity()

use rule * from module_demand_electricity as module_demand_electricity_*

# TODO: drop this and set pathvar
rule copy_token_entsoe:
    input:
        ".secrets/entsoe.txt"
    output:
        "results/module_demand_electricity/resources/user/token_entsoe.txt"
    conda: "../envs/shell.yaml"
    shell:
        "cp {input} {output}"


def map_index(data: pd.Series | pd.DataFrame, mapping: dict, axis=1) -> pd.Series | pd.DataFrame:
    data_mapped = data.copy()
    if axis == 1:
        data_mapped = data_mapped.rename(columns=mapping)
    elif axis == 0:
        data_mapped = data_mapped.rename(index=mapping)
    return data_mapped


rule prepare_demand_electricity:
    input:
        data="results/module_demand_electricity/results/{shape}/demand_electricity_MW.parquet",
        map_shapes_to_nodes="results/prepare/{shape}/map_shapes_to_nodes.parquet",
    output:
        "results/prepare/{shape}/demand_electricity_MW.parquet"
    log: "results/prepare/logs/{shape}/prepare_demand_electricity.log"
    run:
        import pandas as pd
        data = pd.read_parquet(input.data)
        data.index = data.index.tz_convert("UTC").tz_localize(None)  # naive, in UTC
        data.index.name = "timesteps"
        map_shapes_to_nodes = pd.read_parquet(input.map_shapes_to_nodes)
        map_shapes_to_nodes = dict(map_shapes_to_nodes.set_index("shape_id")["nodes"])
        data = map_index(data, map_shapes_to_nodes, axis=1)
        data = data.rename(columns={"shape_id": "nodes"})
        data.to_parquet(output[0])
