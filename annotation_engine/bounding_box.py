from dataclasses import dataclass


@dataclass(frozen=True)
class BoundingBox:
    x1: float
    y1: float
    x2: float
    y2: float

    def clip(self, width, height):
        return BoundingBox(
            max(0.0, min(float(width), float(self.x1))),
            max(0.0, min(float(height), float(self.y1))),
            max(0.0, min(float(width), float(self.x2))),
            max(0.0, min(float(height), float(self.y2)))
        )

    def validate(self, width, height):
        errors = []
        if self.x2 <= self.x1:
            errors.append('Bounding box x2 must be greater than x1')
        if self.y2 <= self.y1:
            errors.append('Bounding box y2 must be greater than y1')
        if self.x1 < 0 or self.y1 < 0:
            errors.append('starts outside image bounds')
        if self.x2 > width or self.y2 > height:
            errors.append('ends outside image bounds')
        return errors

    def xyxy(self):
        return [float(self.x1), float(self.y1), float(self.x2), float(self.y2)]

    def xywh(self):
        return [float(self.x1), float(self.y1), float(self.x2-self.x1), float(self.y2-self.y1)]

    def normalized_xywh(self, width, height):
        cx = (self.x1+self.x2)/(2*width)
        cy = (self.y1+self.y2)/(2*height)
        bw = (self.x2-self.x1)/width
        bh = (self.y2-self.y1)/height
        return [cx, cy, bw, bh]

    @staticmethod
    def from_xywh(x, y, w, h):
        return BoundingBox(x, y, x+w, y+h)

    @staticmethod
    def from_normalized(cx, cy, bw, bh, width, height):
        pxw = bw*width
        pxh = bh*height
        px = cx*width
        py = cy*height
        return BoundingBox(px-pxw/2, py-pxh/2, px+pxw/2, py+pxh/2)
