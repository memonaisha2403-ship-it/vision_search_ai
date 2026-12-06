import json
import uuid

from database.db import connect
from annotation_engine.annotation_validator import AnnotationValidator


class AnnotationVerifier:
    def verify(self, annotation_id):
        with connect() as conn:
            annotation = conn.execute('SELECT * FROM annotations WHERE id=?',(annotation_id,)).fetchone()
            if not annotation:
                raise ValueError('Annotation not found')
            image = conn.execute('SELECT * FROM synthetic_images WHERE id=?',(annotation['image_id'],)).fetchone()
            objects = [dict(r) for r in conn.execute('SELECT * FROM annotation_objects WHERE annotation_id=?',(annotation_id,)).fetchall()]
            defects = [dict(r) for r in conn.execute('SELECT * FROM annotation_defects WHERE annotation_id=?',(annotation_id,)).fetchall()]
            polygons = [dict(r) for r in conn.execute('SELECT * FROM annotation_polygons WHERE annotation_id=?',(annotation_id,)).fetchall()]
            masks = [dict(r) for r in conn.execute('SELECT * FROM annotation_masks WHERE annotation_id=?',(annotation_id,)).fetchall()]

        report = AnnotationValidator().validate(dict(image), dict(annotation), objects, defects, polygons, masks)
        run_id = str(uuid.uuid4())
        with connect() as conn:
            conn.execute(
                '''INSERT INTO annotation_validation_runs
                (id,annotation_id,image_id,status,structurally_valid,geometrically_valid,provenance_valid,referential_valid,report_json)
                VALUES(?,?,?,?,?,?,?,?,?)''',
                (run_id,annotation_id,annotation['image_id'],'passed' if report['valid'] else 'failed',
                 int(report['structurally_valid']),int(report['geometrically_valid']),int(report['provenance_valid']),int(report['referential_valid']),json.dumps(report))
            )
            for error in report['errors']:
                conn.execute(
                    'INSERT INTO annotation_validation_errors(run_id,code,severity,message,target_type,target_id) VALUES(?,?,?,?,?,?)',
                    (run_id,error['code'],error['severity'],error['message'],error.get('target_type'),error.get('target_id'))
                )
            status = 'verified' if report['valid'] else 'invalid'
            conn.execute(
                'UPDATE annotations SET status=?,structural_status=?,geometric_status=?,provenance_status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',
                (status,'valid' if report['structurally_valid'] else 'invalid','valid' if report['geometrically_valid'] else 'invalid','generator_verified' if report['provenance_valid'] else 'unverified',annotation_id)
            )
            conn.execute('UPDATE ground_truth_records SET verification_status=? WHERE annotation_id=?',(status,annotation_id))
        return {'run_id':run_id,'annotation_id':annotation_id,'status':status,'report':report}

    def get_run(self, run_id):
        with connect() as conn:
            run=conn.execute('SELECT * FROM annotation_validation_runs WHERE id=?',(run_id,)).fetchone()
            if not run:
                return None
            result=dict(run)
            result['errors']=[dict(r) for r in conn.execute('SELECT * FROM annotation_validation_errors WHERE run_id=?',(run_id,)).fetchall()]
            result['report']=json.loads(result['report_json']) if result['report_json'] else {}
            return result
