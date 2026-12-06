import json
import uuid

from pathlib import Path
from database.db import connect


class QuestionValidationEngine:
    def validate_question(self, question_id):
        with connect() as conn:
            question=conn.execute('SELECT * FROM visual_questions WHERE id=?',(question_id,)).fetchone()
        if not question:
            return {'valid':False,'errors':['Question not found']}
        errors=[]
        if not question['question_text'].strip():
            errors.append('Question text is empty')
        if not question['reference_answer'].strip():
            errors.append('Reference answer is empty')

        with connect() as conn:
            image=conn.execute('SELECT * FROM synthetic_images WHERE id=?',(question['image_id'],)).fetchone()
            if not image:
                errors.append('Invalid image reference')
            elif not Path(image['image_path']).exists():
                errors.append('Referenced image file does not exist')

        evidence=json.loads(question['evidence_json'])
        if not evidence.get('objects') and not evidence.get('defects'):
            errors.append('Question has no visual evidence')

        duplicates=0
        with connect() as conn:
            duplicates=conn.execute('SELECT COUNT(*) FROM visual_questions WHERE canonical_key=?',(question['canonical_key'],)).fetchone()[0]
        if duplicates>1:
            errors.append('Duplicate canonical question')

        valid=not errors
        run_id=str(uuid.uuid4())
        with connect() as conn:
            conn.execute(
                'INSERT INTO question_validation_logs(id,question_id,valid,status,errors_json,evidence_json) VALUES(?,?,?,?,?,?)',
                (run_id,question_id,int(valid),'validated' if valid else 'failed',json.dumps(errors),question['evidence_json'])
            )
            conn.execute('UPDATE visual_questions SET status=? WHERE id=?',('validated' if valid else 'invalid',question_id))
        return {'valid':valid,'status':'validated' if valid else 'failed','errors':errors,'validation_log_id':run_id}

    def validate_all(self):
        with connect() as conn:
            rows=conn.execute('SELECT id FROM visual_questions').fetchall()
        return [self.validate_question(row['id']) for row in rows]
