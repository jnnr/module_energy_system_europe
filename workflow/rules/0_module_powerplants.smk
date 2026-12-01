MODULE_NAME = "module_powerplants"
configfile: MODULE_CONFIG_DIR / f"{MODULE_NAME}.yaml"


def check_powerplants_techs(module_config: dict, techs: dict) -> None:
    """Check that the techs produced by module_powerplants are consistent with the global techs.

    - every technology_mapping value is a global tech,
    - forced shape classes only refer to mapped techs and agree with the shape_class of the global techs.

    module_powerplants currently does not check imputation.location.shape_class. Unknown keys are silently ignored.
    """
    def _values(mapping):
        for value in mapping.values():
            if isinstance(value, dict):
                yield from _values(value)
            else:
                yield value

    def _as_list(value):
        return [value] if isinstance(value, str) else list(value)

    # match technology_mapping with global techs
    mapped = set()
    for category in module_config["category"].values():
        mapped |= set(_values(category["technology_mapping"]))

    errors = []
    undefined = mapped - set(techs)
    if undefined:
        errors.append(f"technology_mapping values are not defined in the global techs: {sorted(undefined)}")

    # match imputation.location.shape_class keys with module-own mapping
    # TODO: this can be dropped as soon as module_powerplants has this check.
    shape_class = module_config["imputation"]["location"].get("shape_class") or {}
    unknown = set(shape_class) - mapped
    if unknown:
        errors.append(f"imputation.location.shape_class has keys that are not mapped techs: {sorted(unknown)}")
    
    # match imputation.location.shape_class values with global techs
    mismatched = {
        tech: (cls, techs[tech]["shape_class"])
        for tech, cls in shape_class.items()
        if tech in techs and cls not in _as_list(techs[tech]["shape_class"])
    }
    if mismatched:
        errors.append(f"imputation.location.shape_class disagrees with global techs (module, global): {mismatched}")

    if errors:
        raise ValueError(
            f"Config of {MODULE_NAME} is inconsistent with the global techs:\n  - " + "\n  - ".join(errors)
        )


check_powerplants_techs(config[MODULE_NAME], config["techs"])


module module_powerplants:
    snakefile:
        github(
            "calliope-project/module_powerplants",
            path="workflow/Snakefile",
            tag="v0.1.1",
        )
    pathvars:
        logs="results/module_powerplants/logs",
        resources="results/module_powerplants/resources",
        results="results/module_powerplants/results",
        shapes="results/prepare/{shapes}/shapes.parquet",
        proxy_rooftop_pv="results/module_area_potentials/results/{shapes}/reference/area_potential_pv_rooftop.tif",
        wemi="resources/user/wemi.xls",
    config: config[MODULE_NAME]

use rule * from module_powerplants as module_powerplants_*

rule prepare_powerplants:
    input:
        data="results/module_powerplants/results/{shape}/aggregated/adjusted/{category}.parquet",
        map_shapes_to_nodes="results/prepare/{shape}/map_shapes_to_nodes.parquet",
        shapes_techs="results/prepare/{shape}/shapes_techs.parquet",
    params:
        rename_columns=config["powerplants"]["rename_columns"],
    output:
        "results/prepare/{shape}/powerplants/powerplants_{category}.parquet"
    log: "results/prepare/logs/{shape}/prepare_powerplants_{category}.log"
    script: "../scripts/prepare_powerplants.py"

rule combine_powerplants:
    input:
        categories=expand(
            "results/prepare/{{shape}}/powerplants/powerplants_{category}.parquet",
            category=["bioenergy", "fossil", "geothermal", "hydropower", "nuclear", "solar", "wind"]
        ),
    output:
        "results/prepare/{shape}/powerplants_combined.parquet"
    log: "results/prepare/logs/{shape}/combine_powerplants.log"
    script: "../scripts/combine_powerplants.py"
