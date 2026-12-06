import hashlib
import json
import time
from pathlib import Path

import database.db as db
from backend.services.generation_service import GenerationService, OUTPUT_DIR
from backend.generators.seed_manager import SeedManager
from backend.generators.image_validator import ImageValidator
from backend.generators.ground_truth_generator import GroundTruthGenerator


def test_seed_derivation_is_deterministic():
    assert SeedManager.derive(2026, 3) == SeedManager.derive(2026, 3)
    assert SeedManager.derive(2026, 3) != SeedManager.derive(2027, 3)


def test_preview_generation_ground_truth_and_validation():
    db.init_db()
    service = GenerationService()
    preview = service.create_preview(2026, {'width': 256, 'height': 256, 'difficulty': 'easy', 'defect_count': 2})

    assert preview['valid'] is True
    assert len(preview['objects']) >= 1
    assert len(preview['defects']) >= 1
    assert Path(preview['image_path']).exists()

    ground_truth = preview['ground_truth']
    report = ImageValidator().validate(preview['image_path'], 256, 256, ground_truth)
    assert report['valid'] is True

    for record in ground_truth['objects'] + ground_truth['defects']:
        x1, y1, x2, y2 = record['bbox']
        assert 0 <= x1 < x2 <= 256
        assert 0 <= y1 < y2 <= 256


def test_same_seed_reproduces_same_image():
    db.init_db()
    service = GenerationService()
    config = {'width': 256, 'height': 256, 'difficulty': 'medium', 'defect_count': 2}
    first = service.create_preview(4242, config)
    second = service.create_preview(4242, config)

    first_hash = hashlib.sha256(Path(first['image_path']).read_bytes()).hexdigest()
    second_hash = hashlib.sha256(Path(second['image_path']).read_bytes()).hexdigest()
    assert first_hash == second_hash


def test_different_seeds_produce_different_images():
    db.init_db()
    service = GenerationService()
    config = {'width': 256, 'height': 256, 'difficulty': 'medium', 'defect_count': 2}
    first = service.create_preview(1001, config)
    second = service.create_preview(1002, config)

    first_hash = hashlib.sha256(Path(first['image_path']).read_bytes()).hexdigest()
    second_hash = hashlib.sha256(Path(second['image_path']).read_bytes()).hexdigest()
    assert first_hash != second_hash


def test_batch_persistence_and_export():
    db.init_db()
    service = GenerationService()
    config = {'width': 256, 'height': 256, 'difficulty': 'easy', 'defect_count': 1}
    job = service.create_job(count=3, seed=777, name='Pytest batch', config=config)

    for _ in range(300):
        current = service.get_job(job['id'])
        if current['status'] not in ('queued', 'running'):
            break
        time.sleep(0.02)

    assert current['status'] in ('completed', 'completed_with_errors')
    assert current['completed_count'] + current['failed_count'] == 3

    images = service.list_synthetic_images(job_id=job['id'])
    assert len(images) == 3

    export_path = service.export_zip(OUTPUT_DIR / 'phase02_test_export.zip')
    assert Path(export_path).exists()


def test_coco_and_yolo_annotations_match_object_count():
    ground_truth, coco, yolo = GroundTruthGenerator().build(
        'test-image', 123, 'phase02.1', 256, 256,
        {'family_name': 'Industrial Quality Inspection', 'image_format': 'png'},
        [{'id': 'obj-1', 'category': 'nut', 'bbox': [10, 20, 110, 120]}],
        [{'id': 'def-1', 'defect_type': 'scratch', 'bbox': [30, 40, 80, 90]}]
    )
    assert ground_truth['object_count'] == 1
    assert len(coco['annotations']) == 1
    assert len(yolo.splitlines()) == 2
