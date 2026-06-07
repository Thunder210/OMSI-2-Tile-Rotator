# OMSI 2 Tile Rotator / Rotator Kafli

**Rotator Kafli** is a tool for rotating OMSI 2 map tiles.

The program is designed to rotate OMSI 2 map content such as:

* map tiles,
* objects,
* splines,
* spline attachments,
* attached objects,
* terrain height files,
* terrain paint DDS masks,
* entry points,
* station links.

The tool works locally on files selected by the user. It is intended for OMSI 2 map editing and testing.

## Download

The ready-to-use executable is available in the **Releases** section of this repository.

## False-positive antivirus detections

The executable version is built with PyInstaller.

Some antivirus engines may report the generated `.exe` as suspicious or malicious. This is a false-positive detection caused by the way PyInstaller packages Python applications into a single executable file.

The source code is public so users can verify what the program does.

## What the EXE does

The executable starts the Rotator Kafli application.

Depending on the build version, the program may check for required Python libraries such as Pillow and NumPy. These libraries are used for image and DDS/terrain paint processing.

The program does not intentionally collect user data, send files anywhere, or modify anything outside the folders selected by the user.

## Source code

The full source code is available in this repository for transparency and verification.

## Important usage note

When rotating a full OMSI 2 map, do not mix the old map folder with the rotated output folder.

After rotation:

1. Close OMSI and the OMSI editor.
2. Move or back up the old map folder from `OMSI 2/maps`.
3. Move the entire rotated output folder into `OMSI 2/maps`.
4. Open the map in the OMSI editor and save it once to rebuild cache files.

Mixing old and new map files can cause old terrain paint masks to appear in wrong places.
