import io
import sqlite3
from pathlib import Path

from PIL import Image

import database.db as db
import services.visuforge_service as visuforge


class UploadStub:
    def __init__(self, name, data):
        self.name = name
        self._data = memoryview(data)

    def getbuffer(self):
        return self._data


def make_image_bytes(size=(320, 240), color=(60, 130, 210)):
    output = io.BytesIO()
    Image.new('RGB', size, color).save(output, 'PNG')
    return output.getvalue()


def setup_test_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, 'DB_PATH', tmp_path / 'test.db')
    monkeypatch.setattr(visuforge, 'UPLOAD_DIR', tmp_path / 'uploads')
    monkeypatch.setattr(visuforge, 'INDEXED_DIR', tmp_path / 'indexed')
    visuforge.UPLOAD_DIR.mkdir(parents=True)
    visuforge.INDEXED_DIR.mkdir(parents=True)
    db.init_db()


def test_upload_duplicate_and_metadata(tmp_path, monkeypatch):
    setup_test_db(tmp_path, monkeypatch)
    data = make_image_bytes()
    first = visuforge.process_upload(UploadStub('room.png', data), source_name='Test source')
    second = visuforge.process_upload(UploadStub('room-copy.png', data), source_name='Test source')

    assert first['duplicate'] is False
    assert second['duplicate'] is True
    assert first['width'] == 320
    assert first['height'] == 240
    assert len(first['sha256']) == 64


def test_search_and_family_assignment(tmp_path, monkeypatch):
    setup_test_db(tmp_path, monkeypatch)
    visuforge.seed_initial_families()
    data = make_image_bytes()
    result = visuforge.process_upload(UploadStub('factory_machine.jpg'.replace('.jpg', '.png'), data))

    with db.connect() as conn:
        family = conn.execute('SELECT id FROM image_families LIMIT 1').fetchone()
        conn.execute('UPDATE images SET family_id=? WHERE id=?', (family['id'], result['image_id']))

    rows = visuforge.search_images(query='factory', family_id=family['id'])
    assert len(rows) == 1


def test_corrupt_and_unsupported_uploads(tmp_path, monkeypatch):
    setup_test_db(tmp_path, monkeypatch)
    try:
        visuforge.process_upload(UploadStub('bad.bmp', b'not-an-image'))
        assert False, 'Unsupported format should raise'
    except ValueError as exc:
        assert 'Unsupported' in str(exc)

    try:
        visuforge.process_upload(UploadStub('bad.png', b'not-an-image'))
        assert False, 'Corrupt image should raise'
    except ValueError as exc:
        assert 'Corrupt' in str(exc)
