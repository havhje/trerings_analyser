import marimo

__generated_with = "0.16.2"
app = marimo.App(width="columns")


@app.cell(column=0)
def _():
    import marimo as mo
    import polars as pl
    import altair as alt
    import pandas as pd
    import pyarrow
    return alt, mo, pd, pl


@app.cell
def _(mo):
    mo.md(r"""#### Rydder opp i dataene fra ImageJ""")
    return


@app.cell
def _(pl):
    #Laster orginal data fra imageJ
    df_orginal = pl.read_csv("Results_treringer.csv")
    df_orginal
    return (df_orginal,)


@app.cell
def _(df_orginal):
    print(df_orginal.columns)
    return


@app.cell
def _(df_orginal, pl):
    #Rydder opp i dataene, slik at det blir på ett format som dply (dataprogrammet for treringer kan lese)

    df_ryddet = (
        df_orginal.
        rename({" ": "series", "Length" : "length"}).
        select({"series", "length"}).
        with_columns((pl.col("series")+1939).alias("Year")). #Endre årstall her for å endre "startåret"
        drop("series").
        select("Year", "length" )
    )
    return (df_ryddet,)


@app.cell
def _(df_ryddet):
    df_ryddet
    return


@app.cell(column=1)
def _(mo):
    mo.md(r"""#### Bruker dplpy sine funksjoner til å detrende datasettet""")
    return


@app.cell
def _():
    import dplpy as dpl
    return (dpl,)


@app.cell
def _(dpl):
    data = dpl.readers("ryddet.csv") #ryddet.csv er lagret fil som du har fikse opp i
    return (data,)


@app.cell
def _(data, dpl):
    dpl.stats(data)
    return


@app.cell
def _(data, dpl):
    df_d = dpl.detrend(data)
    df_d
    return (df_d,)


@app.cell
def _(df_d, pl):
    df_d.to_csv("detrended.csv", index=True)
    df_detrend = (
        pl.read_csv("detrended.csv").
        with_columns(pl.col("Year").cast(pl.String).str.to_date(format = "%Y"))
        .rename({"Year" : "År"})
          #endrer Year til en datetime "år" via å gjøre om i64 til string og deretter lese inn som datetime
    )
    df_detrend
    return (df_detrend,)


@app.cell
def _(alt, df_detrend):
    alt.Chart(df_detrend).mark_line().encode(
        x="År:T",
        y="length:Q"
    )
    return


@app.cell(column=2)
def _(mo):
    mo.md(r"""#### Klimadata""")
    return


@app.cell
def _(mo):
    t_df = mo.sql(
        f"""
        SELECT * FROM 'temp_kleivaogsortland.csv'
        """
    )
    return (t_df,)


@app.cell
def _(temp_df):
    temp_df.rename({"Tid(norsk normaltid)": "År"}).head()
    return


@app.cell
def _(t_df):
    t_df.null_count()
    return


@app.cell
def _(pl, t_df):
    sjekker = ( #sjekker hvilke som has null verdier eller "-"
        t_df
        .filter(
            (pl.col("Maksimumstemperatur (døgn)") == "-") |
            (pl.col("Minimumstemperatur (døgn)") == "-") |
            (pl.col("Middeltemperatur (døgn)") == "-") 
        )
    )
    sjekker
    return


@app.cell
def _(pl, t_df):
    temp_df_uryddet = (
        t_df
         .filter( #Du har en del - som representerer null verdier. Droppe
            (pl.col("Maksimumstemperatur (døgn)") != "-") & #Må bruke & for at alle tre kolonner ikke skal ha "-"
            (pl.col("Minimumstemperatur (døgn)") != "-")  &
            (pl.col("Middeltemperatur (døgn)") != "-")
        )
        .drop_nulls()
    )
    return (temp_df_uryddet,)


@app.cell
def _(pl, temp_df_uryddet):
    temp_df = (
        temp_df_uryddet #Må endre til komma og endre til float ikke str tall
        .with_columns([ 
            pl.col("Maksimumstemperatur (døgn)").str.replace(",", ".").cast(pl.Float64),
            pl.col("Minimumstemperatur (døgn)").str.replace(",", ".").cast(pl.Float64),
            pl.col("Middeltemperatur (døgn)").str.replace(",", ".").cast(pl.Float64)
        ])
    
    )
    return (temp_df,)


@app.cell
def _(pl, temp_df):
    temp_df_år = (
        temp_df
        .rename({"Tid(norsk normaltid)": "År"})
        .with_columns(pl.col("År").dt.year().alias("År")) #Omgjør til bare år
        .group_by(pl.col("År")).agg([
            pl.col("Maksimumstemperatur (døgn)").mean(),
            pl.col("Minimumstemperatur (døgn)").mean(),
            pl.col("Middeltemperatur (døgn)").mean()
        ])
        .sort("År")
        .with_columns(pl.col("År").cast(pl.String).str.to_date(format = "%Y"))

    )

    temp_df_år
    return (temp_df_år,)


@app.cell
def _(alt, temp_df_år):
    alt.Chart(temp_df_år).mark_line().encode(
        x="År:T",
        y="Middeltemperatur (døgn):Q"
    )

    # Marker hvilken tidsrom som er for Sortland og hvilke som er fra KLeiva med farge
    return


@app.cell(column=3)
def _(mo):
    mo.md(
        r"""
    ### Kombinerer klima og treringdata

    """
    )
    return


@app.cell
def _(df_detrend, temp_df_år):
    df_kombinert = (
        df_detrend
        .join(temp_df_år, on="År", how="left")
    
    )

    df_kombinert
    return (df_kombinert,)


@app.cell
def _(df_kombinert):
    # Transform temperature data to long format for plotting multiple lines
    temp_long = (
        df_kombinert
        .select(["År", "Maksimumstemperatur (døgn)", "Minimumstemperatur (døgn)", "Middeltemperatur (døgn)"])
        .unpivot(index=["År"], variable_name="Temperatur Type", value_name="Temperatur")
    )
    temp_long
    return (temp_long,)


@app.cell
def _(alt, df_kombinert, pd, pl, temp_long):
    # Create the base temperature chart (left axis)
    temp_chart = alt.Chart(temp_long).mark_line(strokeWidth=2).encode(
        x=alt.X("År:T", title="År"),
        y=alt.Y("Temperatur:Q", title="Temperatur (°C)"),
        color=alt.Color("Temperatur Type:N", 
                        scale=alt.Scale(scheme="category10"),
                        legend=alt.Legend(title="Temperatur Type", orient="top-left"))
    )

    # Create the tree ring length chart (right axis)
    length_chart = alt.Chart(df_kombinert).mark_line(
        color="black", 
        strokeWidth=2,
        strokeDash=[3, 3]
    ).encode(
        x=alt.X("År:T"),
        y=alt.Y("length:Q", title="Treringstørrelse (vekst i mm)"),
    )

    # Create vertical line for Stormen Frode
    storm_line = alt.Chart(pl.DataFrame({"År": [pd.to_datetime("1996-01-01")]})).mark_rule(
        color="black",
        strokeWidth=1,
        opacity=0.6
    ).encode(
        x="År:T",
        tooltip=alt.value("Stormen Frode (1996)")
    )

    # Add text label for the storm
    storm_label = alt.Chart(pl.DataFrame({
        "År": [pd.to_datetime("1996-01-01")],
        "y": [0],
        "label": ["Stormen Frode"]
    })).mark_text(
        angle=0,
        dx=-5,
        dy=-140,
        fontSize=12,
        color="black",
        align="right"
    ).encode(
        x="År:T",
        y=alt.value(200),  # Position at top of chart
        text="label:N"
    )

    # Combine all elements with dual axis
    final_chart = alt.layer(
        temp_chart,
        length_chart,
        storm_line,
        storm_label
    ).resolve_scale(
        y="independent"  # This creates dual y-axes
    ).properties(
        width=1200,
        height=400,
        title="Temperatur og Treringstørrelse over Tid"
    ).interactive()

    final_chart
    return


@app.cell(hide_code=True)
def _(df_kombinert, mo, pl, temp_columns):
    # Calculate correlation statistics for each temperature variable
    _correlations = []

    for _temp_col, _label in temp_columns:
        # Filter out null values
        _valid_data = df_kombinert.filter(
            pl.col(_temp_col).is_not_null() & pl.col("length").is_not_null()
        )
    
        if len(_valid_data) > 0:
            # Calculate correlation coefficient
            _corr = _valid_data.select(
                pl.corr("length", _temp_col).alias("correlation")
            ).item()
        
            # Calculate R²
            _r_squared = _corr ** 2
        
            _correlations.append({
                "Temperatur Type": _label,
                "Korrelasjonskoeffisient": round(_corr, 3),
                "R²": round(_r_squared, 3),
                "Antall datapunkter": len(_valid_data)
            })

    _correlation_df = pl.DataFrame(_correlations)

    # Create markdown table manually
    _table_header = "| Temperatur Type | Korrelasjonskoeffisient | R² | Antall datapunkter |"
    _table_separator = "|-----------------|-------------------------|----|--------------------|"
    _table_rows = []

    for row in _correlation_df.iter_rows():
        _table_rows.append(f"| {row[0]} | {row[1]} | {row[2]} | {row[3]} |")

    _markdown_table = "\n".join([_table_header, _table_separator] + _table_rows)

    # Display correlation statistics
    mo.md(f"""
    ### Korrelasjonsstatistikk

    {_markdown_table}

    **Tolkning:**
    - **Korrelasjonskoeffisient**: Verdier nær 1 eller -1 indikerer sterk korrelasjon
    - **R²**: Viser hvor mye av variasjonen i treringstørrelse som kan forklares av temperatur
    - Positive verdier betyr at høyere temperatur er assosiert med større treringer
    """)
    return


@app.cell(hide_code=True)
def _(alt, df_kombinert, pl):
    # Create scatter plots with regression for each temperature variable
    scatter_plots = []

    # Define temperature columns
    temp_columns = [
        ("Maksimumstemperatur (døgn)", "Maks Temp"),
        ("Minimumstemperatur (døgn)", "Min Temp"),
        ("Middeltemperatur (døgn)", "Middel Temp")
    ]

    # Create a scatter plot with regression for each temperature variable
    for temp_col, label in temp_columns:
        # Filter out rows with null values for this specific temperature column
        filtered_data = df_kombinert.filter(pl.col(temp_col).is_not_null())
    
        # Base scatter plot
        scatter = alt.Chart(filtered_data).mark_circle(
            size=60,
            opacity=0.7,
            color="steelblue"
        ).encode(
            x=alt.X(f"{temp_col}:Q", title=f"{label} (°C)"),
            y=alt.Y("length:Q", title="Treringstørrelse (mm)"),
            tooltip=[
                alt.Tooltip("År:T", format="%Y"),
                alt.Tooltip(f"{temp_col}:Q", format=".2f", title=label),
                alt.Tooltip("length:Q", format=".3f", title="Treringstørrelse")
            ]
        )
    
        # Regression line
        regression = scatter.transform_regression(
            temp_col, 
            "length",
            method="linear"
        ).mark_line(
            color="red",
            strokeWidth=2
        )
    
        # Calculate R² for display
        # Note: Altair doesn't directly provide R², so we'll add it as a title
        chart = (scatter + regression).properties(
            width=350,
            height=300,
            title=f"Treringstørrelse vs {label}"
        )
    
        scatter_plots.append(chart)

    # Arrange plots in a grid
    scatter_matrix = alt.hconcat(*scatter_plots).properties(
        title={
            "text": "Korrelasjon mellom Treringstørrelse og Temperatur",
            "fontSize": 16,
            "anchor": "middle"
        }
    ).resolve_scale(
        x="independent",
        y="independent"
    )

    scatter_matrix
    return (temp_columns,)


if __name__ == "__main__":
    app.run()
