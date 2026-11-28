import arcpy
import os

arcpy.env.overwriteOutput = True

BASE_DIR = r"R:\Documents\Lab 7"
DEM_DIR = os.path.join(BASE_DIR, "dem", "DEM")
LANDSAT_DIR = os.path.join(BASE_DIR, "landsat", "LandSAT")

DEM = os.path.join(DEM_DIR, "n30_w097_1arc_v3.tif")

# Generate hillshade raster
arcpy.ddd.HillShade(
    DEM,
    os.path.join(BASE_DIR, "hillshade.tif"),
    315,
    45,
    "NO_SHADOWS",
    1
)

# Generate slope raster in degrees
arcpy.ddd.Slope(
    DEM,
    os.path.join(BASE_DIR, "slope.tif"),
    "DEGREE",
    1
)

print("Part 1 complete")
PREFIX = "LT05_L2SP_026039_20110803_20200820_02_T1_SR_"

BLUE = arcpy.Raster(os.path.join(LANDSAT_DIR, PREFIX + "B1.TIF"))
GREEN = arcpy.Raster(os.path.join(LANDSAT_DIR, PREFIX + "B2.TIF"))
RED = arcpy.Raster(os.path.join(LANDSAT_DIR, PREFIX + "B3.TIF"))
NIR = arcpy.Raster(os.path.join(LANDSAT_DIR, PREFIX + "B4.TIF"))
arcpy.management.CompositeBands(
    [RED, GREEN, BLUE],
    os.path.join(BASE_DIR, "rgb.tif")
)
NDVI = ((arcpy.sa.Float(NIR) - RED) / (NIR + RED)) * 100 + 100
NDVI.save(os.path.join(BASE_DIR, "ndvi.tif"))

print("Part 2 complete")