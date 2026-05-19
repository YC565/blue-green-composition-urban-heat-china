import ee

EE_PROJECT = "naturecities-paper"
ADM2_ASSET = "projects/naturecities-paper/assets/china_adm2_geoboundaries"
DRIVE_FOLDER = "naturecities_urban_grid2km"
YEARS = [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]
GRID_SCALE = 2000
DW_BUILT_THRESHOLD = 0.03
VIIRS_THRESHOLD = 1.0
ADM2_PROPS = ["shapeGroup", "shapeID", "shapeISO", "shapeName", "shapeType"]
LON_BREAKS = [73, 88.75, 104.5, 120.25, 136]
LAT_BREAKS = [18, 30, 42, 54]
SAMPLE_PROJ = None


def init_ee():
    global SAMPLE_PROJ
    try:
        ee.Initialize(project=EE_PROJECT)
    except Exception:
        ee.Authenticate()
        ee.Initialize(project=EE_PROJECT)
    SAMPLE_PROJ = ee.Projection("EPSG:3857").atScale(GRID_SCALE)


def make_tiles():
    out = []
    k = 1
    for i in range(len(LON_BREAKS) - 1):
        for j in range(len(LAT_BREAKS) - 1):
            geom = ee.Geometry.Rectangle([LON_BREAKS[i], LAT_BREAKS[j], LON_BREAKS[i + 1], LAT_BREAKS[j + 1]], proj="EPSG:4326", geodesic=False)
            out.append((f"tile_{k:02d}", geom))
            k += 1
    return out


def clip_adm2_to_tile(adm2, tile_geom):
    def clip_one(f):
        return ee.Feature(f.geometry().intersection(tile_geom, ee.ErrorMargin(10))).copyProperties(f, ADM2_PROPS)
    return adm2.filterBounds(tile_geom).map(clip_one)


def set_default_projection(img, scale):
    return img.setDefaultProjection(ee.Projection("EPSG:4326").atScale(scale))


def mask_landsat_l2(img):
    qa = img.select("QA_PIXEL")
    mask = qa.bitwiseAnd(1 << 1).eq(0).And(qa.bitwiseAnd(1 << 2).eq(0)).And(qa.bitwiseAnd(1 << 3).eq(0)).And(qa.bitwiseAnd(1 << 4).eq(0)).And(qa.bitwiseAnd(1 << 5).eq(0)).And(img.select("QA_RADSAT").eq(0))
    return img.updateMask(mask)


def landsat_summer_lst(year, region):
    col = ee.ImageCollection("LANDSAT/LC08/C02/T1_L2").merge(ee.ImageCollection("LANDSAT/LC09/C02/T1_L2")).filterDate(ee.Date.fromYMD(year, 6, 1), ee.Date.fromYMD(year, 9, 1)).filterBounds(region).map(mask_landsat_l2)
    def add_lst(img):
        lst = img.select("ST_B10").multiply(0.00341802).add(149.0).subtract(273.15).rename("lst_c")
        lst = lst.updateMask(lst.gt(-20).And(lst.lt(70)))
        return lst.setDefaultProjection(img.select("ST_B10").projection()).copyProperties(img, ["system:time_start"])
    lst_col = col.map(add_lst)
    return set_default_projection(ee.Image.cat([lst_col.mean().rename("summer_LST_mean"), lst_col.reduce(ee.Reducer.percentile([95])).rename("summer_LST_p95")]).clip(region), 30)


def dynamic_world_summer(year, region):
    dw = ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterDate(ee.Date.fromYMD(year, 6, 1), ee.Date.fromYMD(year, 9, 1)).filterBounds(region).select(["trees", "grass", "water", "built"]).mean().rename(["dw_tree_share", "dw_grass_share", "dw_water_share", "dw_built_share"]).clip(region)
    bg = dw.select(["dw_tree_share", "dw_grass_share", "dw_water_share"]).reduce(ee.Reducer.sum()).rename("dw_blue_green_share")
    return set_default_projection(dw.addBands(bg), 10)


def modis_evi(year, region):
    return set_default_projection(ee.ImageCollection("MODIS/061/MOD13Q1").filterDate(ee.Date.fromYMD(year, 6, 1), ee.Date.fromYMD(year, 9, 1)).filterBounds(region).select("EVI").mean().multiply(0.0001).rename("modis_summer_evi_mean").clip(region), 250)


def era5(year, region):
    col = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR").filterDate(ee.Date.fromYMD(year, 6, 1), ee.Date.fromYMD(year, 9, 1)).filterBounds(region)
    return set_default_projection(ee.Image.cat([col.select("temperature_2m").mean().subtract(273.15).rename("era5_summer_t2m_mean"), col.select("dewpoint_temperature_2m").mean().subtract(273.15).rename("era5_summer_dewpoint_mean"), col.select("total_precipitation_sum").sum().multiply(1000).rename("summer_rain_mm")]).clip(region), 11132)


def viirs(year, region):
    return set_default_projection(ee.ImageCollection("NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG").filterDate(ee.Date.fromYMD(year, 1, 1), ee.Date.fromYMD(year + 1, 1, 1)).filterBounds(region).select("avg_rad").mean().rename("viirs_avg_rad_mean").clip(region), 500)


def topo(region):
    elev = ee.Image("USGS/SRTMGL1_003").select("elevation").rename("srtm_elevation_mean").clip(region)
    slope = ee.Terrain.slope(elev).rename("srtm_slope_mean")
    return set_default_projection(ee.Image.cat([elev, slope]), 30)


def build_image(year, geom):
    img = ee.Image.cat([landsat_summer_lst(year, geom), dynamic_world_summer(year, geom), modis_evi(year, geom), era5(year, geom), viirs(year, geom), topo(geom), set_default_projection(ee.Image.pixelLonLat().rename(["grid_lon", "grid_lat"]).clip(geom), GRID_SCALE)]).clip(geom)
    mask = img.select("dw_built_share").gte(DW_BUILT_THRESHOLD).Or(img.select("viirs_avg_rad_mean").gte(VIIRS_THRESHOLD))
    return img.updateMask(mask)


def submit(year, tile_id, geom, adm2):
    adm2_tile = clip_adm2_to_tile(adm2, geom)
    if adm2_tile.size().getInfo() == 0:
        return
    samples = build_image(year, geom).sampleRegions(collection=adm2_tile, properties=ADM2_PROPS, scale=GRID_SCALE, projection=SAMPLE_PROJ, geometries=True, tileScale=8).map(lambda f: f.set({"year": year, "tile_id": tile_id}))
    task = ee.batch.Export.table.toDrive(collection=samples, description=f"china_adm2_urban_grid2km_{year}_{tile_id}", folder=DRIVE_FOLDER, fileNamePrefix=f"china_adm2_urban_grid2km_{year}_{tile_id}", fileFormat="CSV")
    task.start()
    print("Submitted", year, tile_id, task.id)


def main():
    init_ee()
    adm2 = ee.FeatureCollection(ADM2_ASSET)
    for year in YEARS:
        for tile_id, geom in make_tiles():
            submit(year, tile_id, geom, adm2)

if __name__ == "__main__":
    main()
