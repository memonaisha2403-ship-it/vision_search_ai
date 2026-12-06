from dataclasses import dataclass


@dataclass
class PolygonAnnotation:
    points: list[list[float]]

    def validate(self, width, height):
        errors = []
        if len(self.points) < 3:
            errors.append('Polygon needs at least three points')
        for point in self.points:
            if not isinstance(point, list) or len(point) != 2:
                errors.append('Polygon contains an invalid point')
                continue
            x, y = point
            if x < 0 or y < 0 or x > width or y > height:
                errors.append('Polygon point is outside image bounds')
        return errors

    def area(self):
        if len(self.points) < 3:
            return 0.0
        doubled = 0.0
        for index, point in enumerate(self.points):
            next_point = self.points[(index+1)%len(self.points)]
            doubled += point[0]*next_point[1] - next_point[0]*point[1]
        return abs(doubled)/2.0

    def to_dict(self):
        return {'points': self.points, 'area': self.area()}
