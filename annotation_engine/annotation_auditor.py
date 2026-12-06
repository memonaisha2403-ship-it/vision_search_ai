import json
import uuid

from database.db import connect


class AnnotationAuditor:
    def log(self, annotation_id, action, actor='system', details=None):
        with connect() as conn:
            conn.execute(
                'INSERT INTO annotation_audit_logs(id,annotation_id,action,actor,details_json) VALUES(?,?,?,?,?)',
                (str(uuid.uuid4()),annotation_id,action,actor,json.dumps(details or {}))
            )

    def history(self, annotation_id):
        with connect() as conn:
            return [dict(r) for r in conn.execute('SELECT * FROM annotation_audit_logs WHERE annotation_id=? ORDER BY created_at DESC',(annotation_id,)).fetchall()]
