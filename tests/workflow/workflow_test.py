import subprocess


def test_workflow(module_path):
    """Run a light-weight test simulating someone using this module."""
    target = "results/prepare/BGR_NUTS2/validated.txt"
    assert subprocess.run(
        f"snakemake --use-conda --cores 1 {target}",
        shell=True,
        check=True,
        cwd=module_path,
    )
