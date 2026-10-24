import arcpy
import os

arcpy.env.overwriteOutput = True

INPUT_DB_PATH = r'R:\Documents\l4d\Campus.gdb'
CSV_PATH = r'R:\Documents\l4d\garages.csv'
OUTPUT_DB_PATH = r'R:\Documents\l4d\Output.gdb'

arcpy.env.workspace = INPUT_DB_PATH

if not arcpy.Exists(OUTPUT_DB_PATH):
    arcpy.management.CreateFileGDB(
        os.path.dirname(OUTPUT_DB_PATH),
        os.path.basename(OUTPUT_DB_PATH)
    )

garage_path = os.path.join(OUTPUT_DB_PATH, "garages")
arcpy.management.XYTableToPoint(
    CSV_PATH, garage_path, "X", "Y",
    coordinate_system=arcpy.SpatialReference(4326)
)

projected_garages = os.path.join(OUTPUT_DB_PATH, "garages_projected")
arcpy.management.Project(
    garage_path,
    projected_garages,
    arcpy.SpatialReference(26914)
)

projected_structures = os.path.join(OUTPUT_DB_PATH, "structures_projected")
arcpy.management.Project(
    os.path.join(INPUT_DB_PATH, "Structures"),
    projected_structures,
    arcpy.SpatialReference(26914)
)

buffer_path = os.path.join(OUTPUT_DB_PATH, "garage_buffers")
arcpy.analysis.Buffer(
    projected_garages,
    buffer_path,
    "150 Meters"
)

arcpy.analysis.Intersect(
    [projected_structures, buffer_path],
    os.path.join(OUTPUT_DB_PATH, "structures_near_garages")
)