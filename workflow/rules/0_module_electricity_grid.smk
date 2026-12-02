rule prepare_dummy_links:
    input:
        shapes="results/prepare/{shapes}/shapes.parquet"
    params:
        map_onshore_to_offshore=True,
    output:
        nodes="results/prepare/{shapes}/nodes.parquet",
        links="results/prepare/{shapes}/links.parquet",
        map_shapes_to_nodes="results/prepare/{shapes}/map_shapes_to_nodes.parquet",
    log: "results/prepare/logs/{shapes}/prepare_dummy_links.log"
    conda:
        "../envs/geo.yaml"
    script:
        "../scripts/dummy_electricity_grid.py"
