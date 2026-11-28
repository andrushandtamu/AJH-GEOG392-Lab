import arcpy
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUTPUT = ROOT / "output"
INPUT_GDB = DATA / "Input.gdb"
OUTPUT_GDB = OUTPUT / "Output.gdb"
CRASH_CSV = DATA / "crashes.csv"
ROADS = INPUT_GDB / "BrazosRoads"

arcpy.env.overwriteOutput = True

# Validate input datasets
if not CRASH_CSV.exists():
    raise FileNotFoundError(CRASH_CSV)

if not arcpy.Exists(str(ROADS)):
    raise FileNotFoundError(ROADS)

# Create output geodatabase
if not arcpy.Exists(str(OUTPUT_GDB)):
    arcpy.management.CreateFileGDB(str(OUTPUT), "Output.gdb")

# Load crash records
crashes = pd.read_csv(
    CRASH_CSV,
    skiprows=10,
    na_values=["No Data"]
)

# Convert coordinates to numeric values
crashes["Latitude"] = pd.to_numeric(
    crashes["Latitude"], errors="coerce"
)

crashes["Longitude"] = pd.to_numeric(
    crashes["Longitude"], errors="coerce"
)

# Remove missing and invalid coordinates
clean_crashes = crashes[
    crashes["Latitude"].between(-90, 90) &
    crashes["Longitude"].between(-180, 180) &
    (crashes["Latitude"] != 0) &
    (crashes["Longitude"] != 0)
].copy()

# Export cleaned crash records
CLEAN_CSV = OUTPUT / "clean_crashes.csv"

clean_crashes.to_csv(CLEAN_CSV, index=False)

# Convert crash coordinates into point features
CRASH_POINTS = OUTPUT_GDB / "CrashPoints"

arcpy.management.XYTableToPoint(
    str(CLEAN_CSV),
    str(CRASH_POINTS),
    "Longitude",
    "Latitude",
    coordinate_system=arcpy.SpatialReference(4326)
)

# Project datasets into NAD83 / UTM Zone 14N
PROJECTED_CRS = arcpy.SpatialReference(26914)

PROJECTED_CRASHES = OUTPUT_GDB / "CrashesProjected"
PROJECTED_ROADS = OUTPUT_GDB / "RoadsProjected"

arcpy.management.Project(
    str(CRASH_POINTS),
    str(PROJECTED_CRASHES),
    PROJECTED_CRS
)

arcpy.management.Project(
    str(ROADS),
    str(PROJECTED_ROADS),
    PROJECTED_CRS
)

# Match each crash to its nearest road segment
MATCHED_CRASHES = OUTPUT_GDB / "MatchedCrashes"

arcpy.analysis.SpatialJoin(
    target_features=str(PROJECTED_CRASHES),
    join_features=str(PROJECTED_ROADS),
    out_feature_class=str(MATCHED_CRASHES),
    join_operation="JOIN_ONE_TO_ONE",
    join_type="KEEP_ALL",
    match_option="CLOSEST",
    search_radius="50 Meters",
    distance_field_name="MatchDistance"
)

# Crash severity weighting
SEVERITY_WEIGHTS = {
    "N - NOT INJURED": 1,
    "C - POSSIBLE INJURY": 2,
    "B - SUSPECTED MINOR INJURY": 3,
    "A - SUSPECTED SERIOUS INJURY": 5,
    "K - FATAL INJURY": 10,
    "99 - UNKNOWN": 1
}

# Aggregate crash statistics by road segment
road_stats = {}

with arcpy.da.SearchCursor(
    str(MATCHED_CRASHES),
    ["ASSET_ID", "Crash_Severity", "Join_Count"]
) as cursor:
    for asset_id, severity, join_count in cursor:

        if join_count == 0 or asset_id is None:
            continue

        if asset_id not in road_stats:
            road_stats[asset_id] = {
                "CrashCount": 0,
                "FatalCrashes": 0,
                "SeriousCrashes": 0,
                "SeverityScore": 0
            }

        stats = road_stats[asset_id]

        stats["CrashCount"] += 1
        stats["SeverityScore"] += SEVERITY_WEIGHTS.get(severity, 1)

        if severity == "K - FATAL INJURY":
            stats["FatalCrashes"] += 1

        if severity == "A - SUSPECTED SERIOUS INJURY":
            stats["SeriousCrashes"] += 1

# Create final roadway feature class
ROAD_RESULTS = OUTPUT_GDB / "RoadDanger"

arcpy.management.CopyFeatures(
    str(PROJECTED_ROADS),
    str(ROAD_RESULTS)
)

# Define analytical fields
fields = {
    "CrashCount": "LONG",
    "FatalCrashes": "LONG",
    "SeriousCrashes": "LONG",
    "SeverityScore": "LONG",
    "LengthMiles": "DOUBLE",
    "CrashDensity": "DOUBLE",
    "TotalVMT": "DOUBLE",
    "CrashRate": "DOUBLE",
    "WeightedRate": "DOUBLE",
    "DangerIndex": "DOUBLE"
}

for name, field_type in fields.items():
    arcpy.management.AddField(
        str(ROAD_RESULTS), name, field_type
    )

# Calculate roadway metrics
STUDY_DAYS = 1826
METERS_PER_MILE = 1609.344
MIN_CRASH_COUNT = 2

valid_rates = []

with arcpy.da.UpdateCursor(
    str(ROAD_RESULTS),
    [
        "ASSET_ID",
        "AADT_CUR",
        "SHAPE@LENGTH",
        "CrashCount",
        "FatalCrashes",
        "SeriousCrashes",
        "SeverityScore",
        "LengthMiles",
        "CrashDensity",
        "TotalVMT",
        "CrashRate",
        "WeightedRate"
    ]
) as cursor:
    for row in cursor:
        stats = road_stats.get(row[0])
        if stats is None or stats["CrashCount"] < MIN_CRASH_COUNT:
            cursor.deleteRow()
            continue

        aadt = row[1]
        length_miles = row[2] / METERS_PER_MILE
        crash_count = stats["CrashCount"]
        severity_score = stats["SeverityScore"]

        row[3] = crash_count
        row[4] = stats["FatalCrashes"]
        row[5] = stats["SeriousCrashes"]
        row[6] = severity_score
        row[7] = length_miles

        row[8] = (
            crash_count / length_miles
            if length_miles > 0 else None
        )

        if aadt is not None and aadt > 0 and length_miles > 0:
            total_vmt = aadt * length_miles * STUDY_DAYS

            row[9] = total_vmt
            row[10] = crash_count / total_vmt * 1_000_000
            row[11] = severity_score / total_vmt * 1_000_000

            valid_rates.append(row[11])

        else:
            row[9] = None
            row[10] = None
            row[11] = None

        cursor.updateRow(row)

# Normalize weighted crash rates
RATE_CAP = pd.Series(valid_rates).quantile(0.99) if valid_rates else 0

with arcpy.da.UpdateCursor(
    str(ROAD_RESULTS),
    ["WeightedRate", "DangerIndex"]
) as cursor:
    for row in cursor:
        if row[0] is not None and RATE_CAP > 0:
            row[1] = min(100, row[0] / RATE_CAP * 100)
        else:
            row[1] = None

        cursor.updateRow(row)

# Export road danger statistics
export_fields = [
    "ASSET_ID",
    "RTE_NM",
    "AADT_CUR",
    "LengthMiles",
    "CrashCount",
    "FatalCrashes",
    "SeriousCrashes",
    "SeverityScore",
    "CrashDensity",
    "TotalVMT",
    "CrashRate",
    "WeightedRate",
    "DangerIndex"
]

with arcpy.da.SearchCursor(
    str(ROAD_RESULTS), export_fields
) as cursor:
    results = pd.DataFrame(
        list(cursor),
        columns=export_fields
    )

results = results.sort_values(
    "WeightedRate",
    ascending=False
)

results.to_csv(
    OUTPUT / "road_danger_results.csv",
    index=False
)

print("\nRoad Danger Index analysis complete.")
print(f"Analyzed road segments: {len(results):,}")
print(f"Retained crashes: {results['CrashCount'].sum():,}")
print(f"Normalization threshold: {RATE_CAP:.4f}")

print("\nDanger Index distribution:")
print(results["DangerIndex"].describe())

print("\nResults exported successfully.")