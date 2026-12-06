import json
from pathlib import Path
from database.db import connect

TABLES=['synthetic_scenes','scene_objects','visual_tasks','ground_truth','validation_results','model_evaluations']

def export_benchmark_json(output_path):
    with connect() as conn:
        data={table:[dict(r) for r in conn.execute(f'SELECT * FROM {table}')] for table in TABLES}
    Path(output_path).write_text(json.dumps(data,indent=2,default=str),encoding='utf-8')
    return str(output_path)
