# Ground Truth Specification

Every synthetic image has one ground-truth record containing:

- image ID
- family and configuration
- seed and generator version
- object records
- defect records
- final dimensions
- validation status

Object and defect bounding boxes use final absolute pixel coordinates. YOLO exports use normalized center coordinates and normalized width/height. COCO exports use `[x_min, y_min, width, height]`.

Every annotation must satisfy:

- object ID is unique within the image
- bounding box remains inside final image bounds
- object annotations match rendered objects
- defect annotations match actual drawn defect pixels or geometry
