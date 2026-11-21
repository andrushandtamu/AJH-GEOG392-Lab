import arcpy
import os

class Toolbox:
    def __init__(self):
        """Define the toolbox (the name of the toolbox is the name of the
        .pyt file)."""
        self.label = "Toolbox"
        self.alias = "toolbox"

        # List of tool classes associated with this toolbox
        self.tools = [Tool]


class Tool:
    def __init__(self):
        """Define the tool (tool name is the name of the class)."""
        self.label = "Tool"
        self.description = ""

    
    def getParameterInfo(self):
        """Define the tool parameters."""

        param0 = arcpy.Parameter(
            displayName="Working Project",
            name="workProject",
            datatype="DEFile",
            parameterType="Required",
            direction="Input"
        )

        param1 = arcpy.Parameter(
            displayName="Layer Name",
            name="layerName",
            datatype="GPString",
            parameterType="Required",
            direction="Input"
        )
        param1.filter.list = ["Structures", "Trees"]
        param1.value = "Structures"

        param2 = arcpy.Parameter(
            displayName="Output Project",
            name="outputProject",
            datatype="GPString",
            parameterType="Optional",
            direction="Input"
        )

        return [param0, param1, param2]


    def isLicensed(self):
        """Set whether the tool is licensed to execute."""
        return True

    def updateParameters(self, parameters):
        """Modify the values and properties of parameters before internal
        validation is performed.  This method is called whenever a parameter
        has been changed."""
        return

    def updateMessages(self, parameters):
        """Modify the messages created by internal validation for each tool
        parameter. This method is called after internal validation."""
        return

    
    def execute(self, parameters, messages):
        """Apply the selected renderer and save the project."""

        project_path = parameters[0].valueAsText
        layer_name = parameters[1].valueAsText
        output_path = parameters[2].valueAsText

        project = arcpy.mp.ArcGISProject(project_path)
        maps = project.listMaps()

        if not maps:
            raise ValueError("No maps found in the project.")

        # Find the requested layer
        layer = None
        for map_obj in maps:
            matches = map_obj.listLayers(layer_name)
            if matches:
                layer = matches[0]
                break

        if layer is None:
            raise ValueError(f"Layer '{layer_name}' not found.")

        # Initialize step progressor
        arcpy.SetProgressor("step", "Updating symbology...", 0, 3, 1)

        try:
            symbology = layer.symbology

            if layer_name == "Structures":
                symbology.updateRenderer("UniqueValueRenderer")
                symbology.renderer.fields = ["Type"]

            elif layer_name == "Trees":
                symbology.updateRenderer("GraduatedColorsRenderer")
                symbology.renderer.classificationField = "Shape_Area"
                symbology.renderer.breakCount = 5
                symbology.renderer.colorRamp = project.listColorRamps(
                    "Oranges (5 Classes)"
                )[0]

            arcpy.SetProgressorLabel("Applying renderer...")
            layer.symbology = symbology
            arcpy.SetProgressorPosition()


            arcpy.SetProgressorLabel("Saving project...")

            if not output_path:
                output_path = os.path.join(
                    os.path.dirname(project_path),
                    "Lab6_Structures.aprx"
                )

            project.saveACopy(output_path)
            arcpy.SetProgressorPosition()

            arcpy.AddMessage(f"Successfully updated {layer_name}.")
            arcpy.SetProgressorPosition()

        finally:
            arcpy.ResetProgressor()


    def postExecute(self, parameters):
        """This method takes place after outputs are processed and
        added to the display."""
        return
