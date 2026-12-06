from .bounding_box import BoundingBox


class CoordinateTransform:
    @staticmethod
    def normalize_bbox(bbox, width, height):
        return BoundingBox(*bbox).normalized_xywh(width, height)

    @staticmethod
    def scale_bbox(bbox, scale_x, scale_y):
        x1, y1, x2, y2 = bbox
        return [x1*scale_x, y1*scale_y, x2*scale_x, y2*scale_y]

    @staticmethod
    def clip_bbox(bbox, width, height):
        return BoundingBox(*bbox).clip(width, height).xyxy()
