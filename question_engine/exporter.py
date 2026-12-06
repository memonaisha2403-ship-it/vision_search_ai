import json
import zipfile
from pathlib import Path

from database.db import connect


class QuestionExporter:
    def json_export(self, output_path='data/exports/phase04_questions.json'):
        output_path=Path(output_path)
        output_path.parent.mkdir(parents=True,exist_ok=True)
        with connect() as conn:
            rows=[dict(r) for r in conn.execute('SELECT * FROM visual_questions ORDER BY created_at').fetchall()]
        output_path.write_text(json.dumps(rows,indent=2,default=str),encoding='utf-8')
        return str(output_path)

    def zip_export(self, output_path='data/exports/phase04_dataset.zip'):
        output_path=Path(output_path)
        output_path.parent.mkdir(parents=True,exist_ok=True)
        with connect() as conn:
            rows=[dict(r) for r in conn.execute('SELECT * FROM visual_questions ORDER BY created_at').fetchall()]
            images={r['id']:dict(r) for r in conn.execute('SELECT * FROM synthetic_images').fetchall()}
        with zipfile.ZipFile(output_path,'w',zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('questions.json',json.dumps(rows,indent=2,default=str))
            for row in rows:
                image=images.get(row['image_id'])
                if image:
                    source=Path(image['image_path'])
                    if source.exists():
                        archive.write(source,f'images/{source.name}')
            archive.writestr('dataset_info.json',json.dumps({'question_count':len(rows),'provenance':'independent_metadata','phase':'04'},indent=2))
        return str(output_path)
