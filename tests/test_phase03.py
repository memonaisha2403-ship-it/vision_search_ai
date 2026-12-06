import json
from pathlib import Path

import numpy as np

from database.db import init_db, connect
from backend.services.generation_service import GenerationService
from annotation_engine.bounding_box import BoundingBox
from annotation_engine.polygon_annotation import PolygonAnnotation
from annotation_engine.segmentation_annotation import SegmentationAnnotation
from annotation_engine.ground_truth_builder import GroundTruthBuilder
from annotation_engine.annotation_validator import AnnotationValidator
from annotation_engine.annotation_verifier import AnnotationVerifier
from annotation_engine.annotation_exporter import AnnotationExporter


def test_bbox_coordinate_formats():
    box = BoundingBox.from_xywh(10, 20, 100, 80)
    assert box.xyxy() == [10, 20, 110, 100]
    assert box.normalized_xywh(256, 256) == [box.normalized_xywh(256, 256)[0], box.normalized_xywh(256, 256)[1], box.normalized_xywh(256, 256)[2], box.normalized_xywh(256, 256)[3]]


def test_bbox_rejects_out_of_bounds():
    box = BoundingBox(-1, 0, 300, 100)
    assert 'starts outside image bounds' in box.validate(256, 256)
    assert 'ends outside image bounds' in box.validate(256, 256)


def test_polygon_validation_and_area():
    polygon = PolygonAnnotation([[0, 0], [10, 0], [10, 10], [0, 10]])
    assert polygon.validate(256, 256) == []
    assert polygon.area() == 100
    assert PolygonAnnotation([[0, 0], [1, 1]]).validate(256, 256)


def test_binary_mask_dimensions_and_integrity(tmp_path):
    mask = np.ones((64, 64), dtype=np.uint8)
    assert SegmentationAnnotation.validate(mask, 64, 64) == []
    path, digest = SegmentationAnnotation.save_mask(mask, tmp_path / 'mask.png')
    assert Path(path).exists()
    assert len(digest) == 64


def test_phase02_metadata_to_annotation_and_validation():
    init_db()
    service = GenerationService()
    preview = service.create_preview(9911, {'width': 256, 'height': 256, 'difficulty': 'easy', 'defect_count': 1})

    result = GroundTruthBuilder().generate(preview['id'])
    assert result is not None
    assert len(result['objects']) >= 1

    with connect() as conn:
        image = conn.execute('SELECT * FROM synthetic_images WHERE id=?',(preview['id'],)).fetchone()
        annotation = conn.execute('SELECT * FROM annotations WHERE id=?',(result['id'],)).fetchone()
        objects = conn.execute('SELECT * FROM annotation_objects WHERE annotation_id=?',(result['id'],)).fetchall()
        defects = conn.execute('SELECT * FROM annotation_defects WHERE annotation_id=?',(result['id'],)).fetchall()

    report = AnnotationValidator().validate(dict(image), dict(annotation), [dict(r) for r in objects], [dict(r) for r in defects])
    assert report['valid'] is True
    assert report['structurally_valid'] is True
    assert report['geometrically_valid'] is True


def test_negative_missing_object_reference():
    init_db()
    image = {'image_path': '/does/not/exist.png', 'width': 256, 'height': 256}
    annotation = {'width': 256, 'height': 256}
    objects = [{'id': 'object-1', 'bbox_x1': 0, 'bbox_y1': 0, 'bbox_x2': 100, 'bbox_y2': 100, 'class_name': 'nut'}]
    defects = [{'id': 'defect-1', 'defect_class': 'scratch', 'bbox_x1': 10, 'bbox_y1': 10, 'bbox_x2': 20, 'bbox_y2': 20, 'affected_object_id': 'missing-object', 'provenance': 'phase02_generator'}]
    report = AnnotationValidator().validate(image, annotation, objects, defects)
    assert report['valid'] is False
    codes = {error['code'] for error in report['errors']}
    assert 'missing_image' in codes
    assert 'invalid_defect_reference' in codes


def test_real_annotation_verification_run_and_exports(tmp_path):
    init_db()
    service = GenerationService()
    preview = service.create_preview(5522, {'width': 256, 'height': 256, 'difficulty': 'easy', 'defect_count': 1})
    result = GroundTruthBuilder().generate(preview['id'])

    verifier = AnnotationVerifier()
    verification = verifier.verify(result['id'])
    assert verification['run_id']
    assert verifier.get_run(verification['run_id']) is not None

    exporter = AnnotationExporter()
    json_path = exporter.export_json(output_path=tmp_path / 'annotations.json')
    coco_path = exporter.export_coco(output_path=tmp_path / 'coco.json')
    yolo_path = exporter.export_yolo(output_path=tmp_path / 'yolo')

    assert Path(json_path).exists()
    assert Path(coco_path).exists()
    assert Path(yolo_path, 'dataset.yaml').exists()
    assert json.loads(Path(coco_path).read_text())['images']
