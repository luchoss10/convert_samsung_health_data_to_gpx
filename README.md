
# Samsung Health to GPX for Garmin Connect

This script converts your exported Samsung Health activities to the GPX format compatible with Garmin Connect. Easily migrate your workouts and routes!

## What does this script do?
- Automatically finds all activities with GPS data in your Samsung Health export.
- Converts each GPS activity to a standard `.gpx` file.
- Includes: route, time, elevation, heart rate, and cadence (if available).
- The generated GPX files can be imported directly into Garmin Connect.

## Requirements
- Python 3.7+
- Samsung Health data export (from the app, "Export data" option)

## Samsung Health Export Folder Structure
After exporting your data from Samsung Health and unzipping the file, you will have a folder with a structure similar to:

```
your_export_folder/
	files/
	jsons/
		com.samsung.shealth.exercise/
			0/
				<UUID>.com.samsung.health.exercise.live_data.json
				<UUID>.com.samsung.health.exercise.location_data.json
			1/
			...
			f/
	com.samsung.shealth.exercise.XXXXXXXXXXXXXX.csv
	...
```

- The `jsons/com.samsung.shealth.exercise/` folder contains subfolders (`0` to `f`) with JSON files for each activity.
- Files ending in `.location_data.json` contain GPS points (only for outdoor activities).
- Files ending in `.live_data.json` contain heart rate and other sensor data.

## Usage
1. Download your Samsung Health export and unzip the ZIP file.
2. Place the script `convert_samsung_to_gpx.py` in the same directory as your export (next to the `jsons/` folder).
3. Run in terminal:

```bash
python3 convert_samsung_to_gpx.py ./your_export_folder
```

For example:

```bash
python3 convert_samsung_to_gpx.py ./samsunghealth_jolvylml_20260117191180
```

4. The `.gpx` files will be saved in the `output_gpx/` folder.

## Import into Garmin Connect
1. Go to [connect.garmin.com](https://connect.garmin.com)
2. Log in
3. Click the **+** button and select **Import activity**
4. Upload the generated `.gpx` files

## Notes
- Only activities with GPS data (outdoor) are converted. Indoor activities or those without GPS cannot be converted to GPX.
- If you need to export indoor activities (without GPS), you can adapt the script to generate TCX files.

## License
MIT

---

Script created by the community. Contributions and PRs are welcome!
