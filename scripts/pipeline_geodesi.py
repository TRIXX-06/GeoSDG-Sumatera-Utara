import os
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point
import pyproj

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_sdg6_medan():
    """Membaca CSV/GeoJSON SDG 6 Medan, menyelaraskan CRS ID74 <-> WGS84, dan mengekspor SHP."""
    csv_dir = os.path.join(BASE_DIR, "data", "sdg6_medan", "csv")
    gj_dir = os.path.join(BASE_DIR, "data", "sdg6_medan", "geojson")
    shp_id74_dir = os.path.join(BASE_DIR, "data", "sdg6_medan", "shp_id74")
    shp_wgs_dir = os.path.join(BASE_DIR, "data", "sdg6_medan", "shp_wgs84")
    os.makedirs(shp_id74_dir, exist_ok=True)
    os.makedirs(shp_wgs_dir, exist_ok=True)

    # 1. Node jaringan air (CSV -> WGS84 EPSG:4326 & ID74 EPSG:4238)
    df_nodes = pd.read_csv(os.path.join(csv_dir, "pdam_medan_nodes_koordinat_elevasi.csv"))
    gdf_nodes_wgs = gpd.GeoDataFrame(
        df_nodes,
        geometry=[Point(r.lon_wgs, r.lat_wgs) for r in df_nodes.itertuples()],
        crs="EPSG:4326",
    )
    gdf_nodes_id74 = gdf_nodes_wgs.to_crs("EPSG:4238")

    gdf_nodes_wgs.to_file(os.path.join(shp_wgs_dir, "pdam_medan_nodes_wgs84.shp"))
    gdf_nodes_id74.to_file(os.path.join(shp_id74_dir, "pdam_medan_nodes_id74.shp"))

    # 2. Pipa jaringan air (GeoJSON ID74 & WGS84 -> SHP terkalibrasi)
    gdf_pipa_wgs = gpd.read_file(os.path.join(gj_dir, "pdam_pipa_wgs84.geojson")).to_crs("EPSG:4326")
    gdf_pipa_id74 = gpd.read_file(os.path.join(gj_dir, "pdam_pipa_id74_raw.geojson")).to_crs("EPSG:4238")
    gdf_pipa_id74_kalibrasi = gdf_pipa_id74.to_crs("EPSG:4326")

    gdf_pipa_wgs.to_file(os.path.join(shp_wgs_dir, "pdam_medan_pipa_wgs84.shp"))
    gdf_pipa_id74.to_file(os.path.join(shp_id74_dir, "pdam_medan_pipa_id74_raw.shp"))
    gdf_pipa_id74_kalibrasi.to_file(os.path.join(shp_wgs_dir, "pdam_medan_pipa_id74_to_wgs84.shp"))

    # 3. Validasi besaran pergeseran datum horizontal (meter)
    geod = pyproj.Geod(ellps="WGS84")
    shifts = [
        geod.inv(r.lon_wgs, r.lat_wgs, r.lon_id74, r.lat_id74)[2]
        for r in df_nodes.itertuples()
    ]
    print(
        f"[SDG 6] Node: {len(df_nodes)} | "
        f"Rata-rata offset ID74-WGS84: {sum(shifts)/len(shifts):.2f} m"
    )


def run_sdg15_toba():
    """Membaca CSV/GeoJSON SDG 15 Toba, memisah/menyelaraskan UTM 47N & 48N, dan mengekspor SHP."""
    csv_dir = os.path.join(BASE_DIR, "data", "sdg15_toba", "csv")
    gj_dir = os.path.join(BASE_DIR, "data", "sdg15_toba", "geojson")
    shp_47n_dir = os.path.join(BASE_DIR, "data", "sdg15_toba", "shp_utm47n")
    shp_48n_dir = os.path.join(BASE_DIR, "data", "sdg15_toba", "shp_utm48n")
    shp_wgs_dir = os.path.join(BASE_DIR, "data", "sdg15_toba", "shp_wgs84_merged")
    os.makedirs(shp_47n_dir, exist_ok=True)
    os.makedirs(shp_48n_dir, exist_ok=True)
    os.makedirs(shp_wgs_dir, exist_ok=True)

    df_toba = pd.read_csv(os.path.join(csv_dir, "toba_deforestasi_2000_2020.csv"))
    gdf_toba = gpd.read_file(os.path.join(gj_dir, "toba_deforestasi_harmonized.geojson")).to_crs("EPSG:4326")

    gdf_47n = gdf_toba[gdf_toba["utm_asal"].str.contains("47N", na=False)].to_crs("EPSG:32647")
    gdf_48n = gdf_toba[gdf_toba["utm_asal"].str.contains("48N", na=False)].to_crs("EPSG:32648")

    gdf_47n.to_file(os.path.join(shp_47n_dir, "toba_barat_utm47n.shp"))
    gdf_48n.to_file(os.path.join(shp_48n_dir, "toba_timur_utm48n.shp"))

    gdf_merged = pd.concat(
        [gdf_47n.to_crs("EPSG:4326"), gdf_48n.to_crs("EPSG:4326")],
        ignore_index=True,
    )
    gdf_merged.to_file(os.path.join(shp_wgs_dir, "toba_harmonized_wgs84.shp"))

    print(
        f"[SDG 15] Zona 47N: {len(gdf_47n)} | Zona 48N: {len(gdf_48n)} | "
        f"Total deforestasi 2000-2020: {df_toba['deforest_ha'].sum():.2f} ha"
    )


if __name__ == "__main__":
    run_sdg6_medan()
    run_sdg15_toba()
    print("Seluruh proses SHP & validasi geodetik selesai.")