MODULE_NAME = "module_pv_wind"
configfile: MODULE_CONFIG_DIR / f"{MODULE_NAME}.yaml"

module module_pv_wind:
    snakefile:
        "../../../module_pv_wind/workflow/Snakefile"
        # github(
        #     "calliope-project/module_pv_wind",
        #     path="workflow/Snakefile",
        #     tag="b886a8f",
        # )
    pathvars:
        results="results/module_pv_wind/results",
        resources="results/module_pv_wind/resources",
        logs="results/module_pv_wind/logs",
        cutout="resources/user/module_pv_wind/cutouts/{cutout}.nc",
        tech_specs="resources/user/module_pv_wind/tech_specs/{tech}.yaml",
        layout_raster="results/module_area_potentials/results/{shape}/reference/area_potential_{layout}.tif",
        layout_point="resources/user/module_pv_wind/layouts_point/{layout}.csv",
        shapes="results/module_geo_boundaries/results/{shape}/shapes.parquet",
    config: config[MODULE_NAME]

use rule * from module_pv_wind as module_pv_wind_*

wildcard_constraints:
    on_or_offshore = "onshore|offshore",
    tech = "wind_offshore|wind_onshore|pv_rooftop|pv_open_field"

# rule input_cutout:
#     message: "Copy the cutout 'modules_pv_wind'."
#     input: "data/module_pv_wind/cutout/era5.nc"
#     output: "results/module_pv_wind/resources/user/cutouts_era5.nc"
#     conda: "../envs/shell.yaml"
#     shell: "cp {input} {output}"

# rule input_layout:
#     message: "Copy the layout to 'modules_pv_wind'."
#     input: "results/module_area_potentials/results/NUTS0/area_potential_{tech}.tif"
#     output: "results/module_pv_wind/resources/user/layouts_{tech}.tif"
#     conda: "../envs/shell.yaml"
#     shell: "cp {input} {output}"

# rule input_shapes_to_module_pv_wind:
#     message: "Copy the shapes at desired shape to 'modules_pv_wind'."
#     input: "results/prepare/{shape}/shapes.parquet"
#     output:
#         onshore="results/module_pv_wind/resources/user/shapes_{shape}_onshore.parquet",
#         offshore="results/module_pv_wind/resources/user/shapes_{shape}_offshore.parquet"
#     run:
#         import geopandas as gpd
#         gdf = gpd.read_parquet(input[0])
#         gdf.loc[gdf["shape_class"] == "land"].to_parquet(output.onshore)
#         gdf.loc[gdf["shape_class"] == "maritime"].to_parquet(output.offshore)

# rule input_tech_specs:
#     message: "Copy the tech_specs to 'modules_pv_wind'."
#     input: "data/module_pv_wind/tech_specs/{tech}.yaml"
#     output: "results/module_pv_wind/resources/user/tech_specs_{tech}.yaml"
#     conda: "../envs/shell.yaml"
#     wildcard_constraints:
#         tech = "wind_offshore_3.6MW|wind_onshore_3MW|pv_rooftop_CSi_S|pv_rooftop_CSi_W|pv_open_field_CSi_S",
#     shell: "cp {input} {output}"

rule prepare_capacity_factors:
    message: "Convert the capacity factors to model format."
    input: 
        cf="results/module_pv_wind/results/cutouts/era5_2017/shapes/{shape}/layouts_raster/{layout}/capacityfactors_{tech}.nc",
        map_shapes_to_nodes="results/prepare/{shape}/map_shapes_to_nodes.parquet",
    output: "results/prepare/{shape}/{on_or_offshore}/{layout}/capacityfactors_{tech}.parquet"
    params:
        zero_tol = config["zero_tol"]
    wildcard_constraints:
        on_or_offshore = "onshore|offshore",
        tech = "wind_offshore_3.6MW|wind_onshore_3MW|pv_rooftop_CSi_S|pv_rooftop_CSi_W|pv_open_field_CSi_S",
    log: "results/prepare/logs/{shape}/{on_or_offshore}/{layout}/prepare_capacity_factors_{tech}.log"
    conda: "../envs/geo.yaml"
    shell: "python {workflow.basedir}/scripts/prepare_capacity_factors.py {input.cf} {input.map_shapes_to_nodes} {params.zero_tol} {output} >{log:q} 2>&1"
