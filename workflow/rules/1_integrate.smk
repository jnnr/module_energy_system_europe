import re


model_files = list(config["model_files"].keys())
scaled_files = [key for key, value in config["model_files"].items() if "scaling" in value]

rule prepare_techs:
    message: "Construct the techs available at each node for {wildcards.shape}."
    input:
        shapes="results/prepare/{shape}/shapes.parquet",
        map_shapes_to_nodes="results/prepare/{shape}/map_shapes_to_nodes.parquet",
    output:
        techs="results/prepare/{shape}/techs.parquet",
        shapes_techs="results/prepare/{shape}/shapes_techs.parquet",
    params:
        # as a param, so that changes to the techs config trigger a rerun
        techs=config["techs"],
    log: "results/prepare/logs/{shape}/prepare_techs.log"
    script: "../scripts/prepare_techs.py"


def input_validate_schema(wildcards):
    files_to_validate = [f"results/prepare/{wildcards.shape}/{model_file}" for model_file in model_files]
    files_to_validate.extend(
        [
            f"results/prepare/{wildcards.shape}/scaled/{model_file}" for model_file in scaled_files
        ]
    )
    return files_to_validate


rule validate_schema:
    message: "Validate the prepared data against the defined schema."
    # could instead list all module outputs here (rules.module_area_potentials_prepare.output)
    # and define the schema in the rule that produces the file.
    input:
        files=input_validate_schema
    params:
        base_path="results/prepare/{shape}",
        model_files=config["model_files"],
    log: "results/prepare/logs/{shape}/validate_schema.log"
    output: "results/prepare/{shape}/validated.txt"
    script: "../scripts/validate_schema.py"


rule apply_scaling:
    message: "Apply scaling factors to the prepared data for {wildcards.model_file}."
    input: "results/prepare/{shape}/{model_file}"
    params:
        scaling=lambda wildcards: get_param("scaling", wildcards),
        scaling_factors=config["scaling-factors"],
        zero_tol=lambda wildcards: get_param("zero_tol", wildcards, default=config["zero_tol"])
    wildcard_constraints:
        model_file="|".join(re.escape(file) for file in scaled_files)
    output: "results/prepare/{shape}/scaled/{model_file}"
    script: "../scripts/apply_scaling_factors.py"


def get_param(param, wildcards, default=None):
    if wildcards.model_file not in config["model_files"]:
        raise ValueError(f"Model file '{wildcards.model_file}' is not described in config.")

    return config["model_files"][wildcards.model_file].get(param, default)


rule prepare_packages:
    input:
        expand("results/prepare/{shape}/validated.txt", shape=SHAPES)


rule zip_prepared:
    input: "results/prepare/{shape}/validated.txt"
    output: "results/prepare/{shape}.zip"
    shell:
        """
        zip -r results/prepare/{wildcards.shape}.zip results/prepare/{wildcards.shape}
        """
