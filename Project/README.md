This is the project README (not to be confused with the general readme)

# Project Overview:

The purpose of this project was to create a normalized index for quantifying the relative danger of different roads in Brazos County. We produced a visualized map that allows users to view roadways and regions in severity order, as well as retrieve useful information and statistics regarding road travel. The purpose of this is to educate the public on which roads are safe, which conditions make roads less safe, and what areas could use improvement.

# Data Sources:

The data was obtained from TxDOT, which publishes publicaly available crash data, as well as Arc-GIS layers of all roads in the state. We restricted the search area to Brazos County. The data covers the last 5 years of road data (2021 through 2025)

# Requirements:

This project requires ArcGIS Pro, Python 3, ArcPy, pandas, and pathlib

# Project Structure:

The main analysis lives in main.py, which processes, cleans, and interprets the data. The data is outputted to the output directory, and then the main ArcGIS project uses that data to display a map. All of this is available in this repo.

# Methodology:

Complete methodology can be found in the final report, which is in the "docs" section of this repo.

We made a few key analytical decisions when working with the data. We analyze segments of road based on how many crashes (and of what crash severity) red per million vehicle miles traveled through the segment. In layman's terms, we want to know how dangerous the road is as a percentage of all traffic that flows through it that crashed, and how serious that crash was.

We grade the severity of crashes based on the most extreme form of injury: for example, death counts as 10x more severe than a non-injury car crash. Below is the complete scale. Each type is assigned a variable that represents it's type.

Death (K): 10x
Serious Injury (A): 5x
Minor Injury (B): 3x
Possible Injury (C): 2x
No Injury (N): 1x
No Injury Data Recorded / Severity Unknown (U/99): 1x

Lastly, and most importantly, we restricted the study to road segments that saw 2 or more crashes. We aimed to analyze patterns, and single crashes may not be tied to the road at all. As such, we wanted to only look at roads or road segments that saw more than one crash.

All of this methodology is achieved in main.py, which follows the above rules to produce our final result.

# How to run:

The code has already been run for you. If you want to interact dynamically with the data, the full ArcGIS project has been included under the /Project directory, and you can use Project.aprx to directly engage with the data, as well as MyProject4.gdb for all the data used. There is also a CSV containing all the output data in the /output directory

If you want to run main.py for your own purposes for some reason, as long as your directory structure is the same as the base repo, you should just be able to hit run and it should work. If it doesnt work, you might have to change the paths at the top of the file. The complete input of crash data is in the /data directory.

# Expected Result

Should you run the code, you should see both an output .csv file and an output geodatabase with the data. Use them as you wish.

# Limitations

The code only runs for Brazos County, and uses estimates provided by TxDOT for daily traffic.

# Author

Andy Hand. Texas A&M University 2026.
