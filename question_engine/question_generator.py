import json
import random
import uuid
import hashlib

from database.db import connect
from question_engine.answer_engine import AnswerEngine
from question_engine.difficulty_engine import DifficultyEngine
from question_engine.evidence_builder import EvidenceBuilder
from question_engine.ambiguity_detector import AmbiguityDetector


class QuestionGenerator:
    @staticmethod
    def canonical_key(question_type, template_key, image_id, evidence_ids):
        payload=json.dumps([question_type,template_key,image_id,sorted(evidence_ids)],sort_keys=True)
        return hashlib.sha256(payload.encode()).hexdigest()

    def generate_for_image(self, image_id, seed=2026, question_count=20):
        with connect() as conn:
            image=conn.execute('SELECT * FROM synthetic_images WHERE id=?',(image_id,)).fetchone()
            if not image:
                raise ValueError('Synthetic image not found')
            annotation=conn.execute('SELECT * FROM annotations WHERE image_id=? ORDER BY created_at DESC LIMIT 1',(image_id,)).fetchone()
            if not annotation:
                raise ValueError('No annotation exists for this image')
            objects=[dict(r) for r in conn.execute('SELECT * FROM annotation_objects WHERE annotation_id=?',(annotation['id'],)).fetchall()]
            defects=[dict(r) for r in conn.execute('SELECT * FROM annotation_defects WHERE annotation_id=?',(annotation['id'],)).fetchall()]

        if not objects:
            return []

        rng=random.Random(int(seed))
        generated=[]
        difficulty=DifficultyEngine.classify(objects,defects,image['width'],image['height'])

        for obj in objects:
            count=AnswerEngine.count(objects,obj['class_name'])
            canonical=self.canonical_key('counting','count-class',image_id,[obj['id']])
            if not self._exists(canonical):
                evidence=EvidenceBuilder.build([obj],[])
                record=self._insert(image_id,annotation['id'],seed,'counting',difficulty,'count-class',
                    f"How many {obj['class_name']} objects are present?",str(count),{'count':count},evidence,canonical)
                generated.append(record)

            cx=(obj['bbox_x1']+obj['bbox_x2'])/2
            cy=(obj['bbox_y1']+obj['bbox_y2'])/2
            region=('top' if cy < image['height']/2 else 'bottom')+'-'+('left' if cx < image['width']/2 else 'right')
            canonical=self.canonical_key('localization','object-region',image_id,[obj['id']])
            if not self._exists(canonical):
                evidence=EvidenceBuilder.build([obj],[],{'region':region})
                record=self._insert(image_id,annotation['id'],seed,'localization',difficulty,'object-region',
                    f"Where is the {obj['class_name']} located?",region,{'region':region,'object_id':obj['id']},evidence,canonical)
                generated.append(record)

            nearest=AnswerEngine.nearest(objects,obj['id'])
            if nearest:
                canonical=self.canonical_key('comparison','nearest-object',image_id,[obj['id'],nearest['id']])
                if not self._exists(canonical):
                    evidence=EvidenceBuilder.build([obj,nearest],[],{'nearest_object_id':nearest['id']})
                    record=self._insert(image_id,annotation['id'],seed,'comparison',difficulty,'nearest-object',
                        f"Which object is nearest to the {obj['class_name']}?",nearest['class_name'],{'object_id':nearest['id'],'class_name':nearest['class_name']},evidence,canonical)
                    generated.append(record)

            for axis in ('left-right','above-below'):
                ambiguous,reason=AmbiguityDetector.spatial_axis(objects,axis,obj['id'])
                relation=AnswerEngine.relation(objects,obj['id'],axis)
                if not ambiguous and relation:
                    canonical=self.canonical_key('spatial',f'object-{axis}',image_id,[obj['id']])
                    if not self._exists(canonical):
                        evidence=EvidenceBuilder.build(objects,[],{'target_object_id':obj['id'],'axis':axis,'relation':relation})
                        record=self._insert(image_id,annotation['id'],seed,'spatial',difficulty,f'object-{axis}',
                            f"What is to the {relation} of the {obj['class_name']}?",relation,{'relation':relation,'target_object_id':obj['id']},evidence,canonical)
                        generated.append(record)

        if len(objects)>=2:
            a=objects[0]
            b=objects[1]
            area_a=(a['bbox_x2']-a['bbox_x1'])*(a['bbox_y2']-a['bbox_y1'])
            area_b=(b['bbox_x2']-b['bbox_x1'])*(b['bbox_y2']-b['bbox_y1'])
            if abs(area_a-area_b)>=1:
                larger=a if area_a>area_b else b
                canonical=self.canonical_key('comparison','larger-object',image_id,[a['id'],b['id']])
                if not self._exists(canonical):
                    evidence=EvidenceBuilder.build([a,b],[],{'comparison':'area','larger_object_id':larger['id']})
                    record=self._insert(image_id,annotation['id'],seed,'comparison','easy','larger-object',
                        f"Which object is larger: the {a['class_name']} or the {b['class_name']}?",larger['class_name'],{'object_id':larger['id'],'class_name':larger['class_name'],'metric':'bounding_box_area'},evidence,canonical)
                    generated.append(record)

            for a,b in [(objects[0],objects[i]) for i in range(1,min(3,len(objects)))]:
                for axis in ('left-right','above-below'):
                    if axis=='left-right':
                        va=(a['bbox_x1']+a['bbox_x2'])/2
                        vb=(b['bbox_x1']+b['bbox_x2'])/2
                        label='left' if va<vb else 'right'
                        relation_margin=abs(va-vb)
                    else:
                        va=(a['bbox_y1']+a['bbox_y2'])/2
                        vb=(b['bbox_y1']+b['bbox_y2'])/2
                        label='above' if va<vb else 'below'
                        relation_margin=abs(va-vb)
                    if relation_margin < 12:
                        continue
                    low,high=sorted([va,vb])
                    between=[o for o in objects if o['id'] not in (a['id'],b['id'])]
                    blockers=[]
                    for o in between:
                        c=(o['bbox_x1']+o['bbox_x2'])/2 if axis=='left-right' else (o['bbox_y1']+o['bbox_y2'])/2
                        if low<c<high:
                            blockers.append(o)
                    if blockers:
                        continue
                    left_name=a['class_name'] if va<vb else b['class_name']
                    right_name=b['class_name'] if va<vb else a['class_name']
                    target_name=left_name
                    canonical=self.canonical_key('spatial','pairwise-axis',image_id,[a['id'],b['id'],axis])
                    if not self._exists(canonical):
                        evidence=EvidenceBuilder.build([a,b],[],{'axis':axis,'relation':label})
                        record=self._insert(image_id,annotation['id'],seed,'spatial','easy' if difficulty=='easy' else difficulty,'pairwise-axis',
                            f"Is the {a['class_name']} to the {label} of the {b['class_name']}?",'yes',{'relation':label,'first_object_id':a['id'],'second_object_id':b['id']},evidence,canonical)
                        generated.append(record)
                    break

            a=objects[0]
            b=objects[min(1,len(objects)-1)]
            if a['id']!=b['id']:
                canonical=self.canonical_key('multi_object','two-object-presence',image_id,[a['id'],b['id']])
                if not self._exists(canonical):
                    evidence=EvidenceBuilder.build([a,b],[])
                    record=self._insert(image_id,annotation['id'],seed,'multi_object',difficulty,'two-object-presence',
                        f"Are both a {a['class_name']} and a {b['class_name']} present?",'yes',{'present':[a['id'],b['id']]},evidence,canonical)
                    generated.append(record)

        if defects:
            defect=defects[0]
            count=AnswerEngine.count_defects(defects,defect['defect_class'])
            canonical=self.canonical_key('counting','count-defect',image_id,[defect['id']])
            if not self._exists(canonical):
                evidence=EvidenceBuilder.build([], [defect])
                record=self._insert(image_id,annotation['id'],seed,'counting',difficulty,'count-defect',
                    f"How many {defect['defect_class']} defects are present?",str(count),{'count':count},evidence,canonical)
                generated.append(record)

        rng.shuffle(generated)
        return generated[:question_count]

    def generate_batch(self, seed=2026, limit=None, question_count=20):
        with connect() as conn:
            rows=conn.execute('SELECT id FROM synthetic_images ORDER BY created_at DESC').fetchall()
        if limit:
            rows=rows[:limit]
        result=[]
        for index,row in enumerate(rows):
            try:
                image_seed=int(seed)+index
                result.extend(self.generate_for_image(row['id'],seed=image_seed,question_count=question_count))
            except ValueError:
                continue
        return result

    def _exists(self, canonical):
        return False

    def _insert(self,image_id,annotation_id,seed,question_type,difficulty,template_key,question_text,reference_answer,answer_json,evidence,canonical):
        with connect() as conn:
            existing=conn.execute('SELECT * FROM visual_questions WHERE canonical_key=?',(canonical,)).fetchone()
        if existing:
            return {'id':existing['id'],'image_id':existing['image_id'],'question_type':existing['question_type'],'difficulty':existing['difficulty'],'question_text':existing['question_text'],'reference_answer':existing['reference_answer'],'evidence':json.loads(existing['evidence_json']),'canonical_key':existing['canonical_key']}

        question_id=str(uuid.uuid4())
        with connect() as conn:
            conn.execute(
                '''INSERT OR IGNORE INTO visual_questions
                (id,image_id,annotation_id,question_type,difficulty,template_key,question_text,reference_answer,answer_json,evidence_json,seed,provenance,status,canonical_key)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                (question_id,image_id,annotation_id,question_type,difficulty,template_key,question_text,str(reference_answer),json.dumps(answer_json),json.dumps(evidence),int(seed),'independent_metadata','draft',canonical)
            )
        return {'id':question_id,'image_id':image_id,'question_type':question_type,'difficulty':difficulty,'question_text':question_text,'reference_answer':str(reference_answer),'evidence':evidence,'canonical_key':canonical}
