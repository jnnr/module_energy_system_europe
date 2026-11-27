
# %%
"""Link all those locations that are neighbours."""
# Adapted from https://github.com/calliope-project/euro-calliope/blob/develop/scripts/transmission/template_transmission.py
import geopandas as gpd
import networkx as nx
import pandas as pd
from shapely.geometry import LineString
from shapely.prepared import prep
import numpy as np

K_EDGE_CONNECTION = (
    1  # every component of the graph is connect with at least this amount of edges
)

def construct_nodes(shapes, map_shapes_to_nodes, crs="EPSG:3035"):
    source_crs = shapes.crs
    df = get_primary_shapes_of_nodes(shapes, map_shapes_to_nodes)
    df = df[["nodes", "geometry"]]
    df = df.to_crs(crs)
    df["geometry"] = df["geometry"].centroid
    df = df.to_crs(source_crs)
    return df

def construct_map_shapes_to_nodes(shapes):
    """Map shape_id to the nodes."""
    map_shapes_to_nodes = shapes.copy()
    def _get_node_id(row):
        """Get nearest_land_shape_id, if it exists and is not null, else return the shape_id."""
        if "nearest_land_shape_id" in row and not pd.isnull(row["nearest_land_shape_id"]):
            return row["nearest_land_shape_id"]
        else:
            return row["shape_id"]
    map_shapes_to_nodes["nodes"] = map_shapes_to_nodes.apply(_get_node_id, axis=1)
    map_shapes_to_nodes = map_shapes_to_nodes[["shape_id", "nodes"]]
    return map_shapes_to_nodes


def get_primary_shapes_of_nodes(shapes, map_shapes_to_nodes):
    """If there are multiple shapes per node, keep the land shape."""
    primary_shapes = pd.merge(
        shapes,
        map_shapes_to_nodes,
        on="shape_id",
        how="right"
    )
    # if nodes are not unique, keep the land shape
    primary_shapes = (
        primary_shapes
            .sort_values(by=["shape_class"], ascending=True)
            .drop_duplicates(subset=["nodes"])
            .sort_index()
    )
    return primary_shapes


def construct_links(
    shapes, map_shapes_to_nodes, sea_connections
):
    """Link all those locations that are neighbours."""
    unique_shapes = get_primary_shapes_of_nodes(shapes, map_shapes_to_nodes)
    unique_shapes = unique_shapes.to_crs("EPSG:3035").set_index("shape_id").sort_index()

    graph = _create_graph_with_land_connections(unique_shapes)
    if sea_connections:
        graph.add_edges_from([(loc1, loc2) for loc1, loc2 in sea_connections])

    # assert nx.is_connected(graph), "There are electrical islands in the network graph."
    def _get_centroid(id_node):
        centroid = unique_shapes.to_crs("EPSG:4326").loc[id_node].geometry.centroid
        return centroid.x, centroid.y

    geometry = [LineString([_get_centroid(from_node), _get_centroid(to_node)]) for from_node, to_node in graph.edges]
    links = gpd.GeoDataFrame(index=graph.edges, data=None, geometry=geometry, crs="EPSG:4326")

    # calliope-specific
    links.index.names = ["link_from", "link_to"]
    links = links.reset_index()
    links = links.apply(order_nodes, axis=1)
    links["techs"] = links.apply(lambda x: f"{x['link_from']}_to_{x['link_to']}", axis=1)
    links.loc[:, "distance"] = links.to_crs("EPSG:3035").geometry.length
    links["flow_cap_min"] = 0

    PRIMARY_COLUMNS = ["techs", "link_from", "link_to", "distance"]
    link_columns = links.columns
    link_columns = [col for col in link_columns if col not in PRIMARY_COLUMNS]
    link_columns = [*PRIMARY_COLUMNS, *link_columns]
    links = links[link_columns]

    return links


def order_nodes(row: pd.Series) -> pd.Series:
    """Order buses so that bus0 is alphabetically first."""
    if row["link_from"] > row["link_to"]:
        row["link_from"], row["link_to"] = row["link_to"], row["link_from"]
    return row


def _create_graph_with_land_connections(shapes):
    graph = nx.Graph()
    graph.add_nodes_from([
        (region_id, {"centroid": region_centroid})
        for region_id, region_centroid in shapes.centroid.to_dict().items()
    ])
    neighbours = {
        index: _neighbours(region.geometry, index, shapes)
        for index, region in shapes.iterrows()
    }
    graph.add_edges_from([
        (region, other)
        for region, all_others in neighbours.items()
        for other in all_others
    ])
    return graph


def _neighbours(region_geometry, region_index, regions):
    region_geometry = prep(region_geometry)
    return [
        other_index
        for other_index, other_region in regions.iterrows()
        if (other_index != region_index)
        and region_geometry.intersects(other_region.geometry)
    ]


def main(
    input_shapes,
    output_nodes,
    output_nodes_geo,
    output_links,
    output_links_geo,
    output_map_shapes_to_nodes,
):
    shapes = gpd.read_parquet(input_shapes)

    map_shapes_to_nodes = construct_map_shapes_to_nodes(shapes)
    map_shapes_to_nodes.to_parquet(output_map_shapes_to_nodes)

    nodes_geo = construct_nodes(
        shapes=shapes,
        map_shapes_to_nodes=map_shapes_to_nodes,
    )
    nodes_geo.to_parquet(output_nodes_geo)
    nodes_geo.to_parquet(output_nodes)

    links_geo = construct_links(
        shapes=shapes,
        map_shapes_to_nodes=map_shapes_to_nodes,
        sea_connections=[],
    )
    links_geo.to_parquet(output_links_geo)
    links_geo.to_parquet(output_links)


if __name__ == "__main__":
    main(
        input_shapes=snakemake.input.shapes,
        output_nodes=snakemake.output.nodes,
        output_nodes_geo=snakemake.output.nodes_geo,
        output_links=snakemake.output.links,
        output_links_geo=snakemake.output.links_geo,
        output_map_shapes_to_nodes=snakemake.output.map_shapes_to_nodes,
    )
