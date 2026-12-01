import pandas as pd


if __name__ == "__main__":
    zero_tol = snakemake.params["zero_tol"]

    scaling = snakemake.params["scaling"]
    scaling_factors = snakemake.params["scaling_factors"]

    df = pd.read_parquet(snakemake.input)

    if isinstance(scaling, str):
        factor = scaling_factors[scaling]
        factors = {col: factor for col in df.columns}

    elif isinstance(scaling, dict):
        factors = {
            col: scaling_factors[scal] for col, scal in scaling.items()
        }

    for col, factor in factors.items():
        print(f"Scaling {col} by factor {factor}")
        df[col] *= factor
        if zero_tol is not None:
            df[col] = df[col].where(df[col].abs() >= zero_tol, 0.0)

    df.to_parquet(str(snakemake.output))
