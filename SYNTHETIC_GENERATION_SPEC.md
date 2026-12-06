# Synthetic Generation Specification

## Initial Family

Industrial Quality Inspection

Supported objects:

- circular components
- rectangular components
- metal plates
- screws
- bolts
- nuts
- gears
- mechanical assemblies
- electronic components
- circuit boards

Supported defects:

- scratch
- crack
- dent
- surface corrosion
- missing component
- misalignment
- discoloration
- deformation
- broken component
- incorrect assembly

## Difficulty

- EASY: clear objects, obvious defects, simple backgrounds
- MEDIUM: orientation variation, moderate complexity, medium defects
- HARD: overlapping objects, subtle defects, complex backgrounds, partial occlusion

## Dimensions

256x256, 512x512, 1024x1024 or a positive custom width/height.

PNG, JPEG and WEBP are supported.

## Reproducibility

A job seed and stable configuration produce the same objects, defects and image bytes when generator version and Pillow/OpenCV versions remain unchanged.
