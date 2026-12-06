class DifficultyEngine:
    @staticmethod
    def classify(objects, defects, image_width, image_height):
        count = len(objects)
        overlap_count = 0
        for i, first in enumerate(objects):
            for second in objects[i+1:]:
                ix1=max(first['bbox_x1'],second['bbox_x1'])
                iy1=max(first['bbox_y1'],second['bbox_y1'])
                ix2=min(first['bbox_x2'],second['bbox_x2'])
                iy2=min(first['bbox_y2'],second['bbox_y2'])
                if ix2>ix1 and iy2>iy1:
                    overlap_count += 1
        small_objects = sum((o['bbox_x2']-o['bbox_x1'])*(o['bbox_y2']-o['bbox_y1']) < (image_width*image_height*0.015) for o in objects)
        if overlap_count >= 2 or len(defects) >= 3 or small_objects >= 3:
            return 'hard'
        if count >= 5 or len(defects) >= 2 or overlap_count == 1:
            return 'medium'
        return 'easy'
