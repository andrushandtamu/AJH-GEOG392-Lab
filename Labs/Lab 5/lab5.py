
import arcpy
import os

arcpy.env.overwriteOutput = True

INPUT_DB_PATH = r'R:\Documents\l4d\Campus.gdb'
CSV_PATH = r'R:\Documents\l4d\garages.csv'
OUTPUT_DB_PATH = r'R:\Documents\l4d\Output.gdb'

garage_name = input("Enter garage name: ").strip()
buffer_radius = float(input("Enter buffer radius (meters): "))

if buffer_radius <= 0:
    raise ValueError("Buffer radius must be greater than zero.")

arcpy.env.workspace = INPUT_DB_PATH

# Create output geodatabase
if not arcpy.Exists(OUTPUT_DB_PATH):
    arcpy.management.CreateFileGDB(
        os.path.dirname(OUTPUT_DB_PATH),
        os.path.basename(OUTPUT_DB_PATH)
    )

# Import garage coordinates
garage_path = os.path.join(OUTPUT_DB_PATH, "garages")
arcpy.management.XYTableToPoint(
    CSV_PATH,
    garage_path,
    "X",
    "Y",
    coordinate_system=arcpy.SpatialReference(4326)
)

# Project garages and structures into UTM Zone 14N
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

# Verify the requested garage exists using SearchCursor
structures = os.path.join(INPUT_DB_PATH, "Structures")
garage_found = False

with arcpy.da.SearchCursor(structures, ["BldgName"]) as cursor:
    for row in cursor:
        if row[0] == garage_name:
            garage_found = True
            break

if not garage_found:
    print(f"Error: '{garage_name}' was not found.")
else:
    # Select the requested garage/building
    selected_garage = os.path.join(OUTPUT_DB_PATH, "selected_garage")

    field = arcpy.AddFieldDelimiters(projected_structures, "BldgName")
    safe_name = garage_name.replace("'", "''")
    where_clause = f"{field} = '{safe_name}'"

    arcpy.analysis.Select(
        projected_structures,
        selected_garage,
        where_clause
    )

    # Buffer the selected feature
    buffer_path = os.path.join(OUTPUT_DB_PATH, "garage_buffer")
    arcpy.analysis.Buffer(
        selected_garage,
        buffer_path,
        f"{buffer_radius} Meters"
    )

    # Clip structures within the buffer
    output_path = os.path.join(OUTPUT_DB_PATH, "structures_near_garage")
    arcpy.analysis.Clip(
        projected_structures,
        buffer_path,
        output_path
    )

    print(f"Success: '{garage_name}' processed.")
    print(f"Buffer radius: {buffer_radius} meters")
    print(f"Output: {output_path}")
