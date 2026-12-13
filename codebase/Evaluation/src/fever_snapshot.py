"""Stream original FEVER wiki JSONL into a disk-backed sentence/FTS5 index.

Preserve original page and line IDs. No live-Wikipedia substitution or gold
evidence enters retrieval. A real original corpus is required for benchmark use.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sqlite3


def identity(path):
    p=Path(path).resolve();digest=hashlib.sha256()
    with p.open('rb') as handle:
        for block in iter(lambda:handle.read(1024*1024),b''):digest.update(block)
    return {'path':str(p),'sha256':digest.hexdigest(),'bytes':p.stat().st_size}


def build_index(wiki_dir, output):
    paths=sorted(Path(wiki_dir).rglob('*.jsonl'))
    if not paths:raise ValueError('Original FEVER wiki JSONL files required')
    out=Path(output);manifest_path=out.with_suffix('.manifest.json')
    if out.exists() or manifest_path.exists():raise FileExistsError('Use a fresh corpus-index path')
    out.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(out)
    manifest={'status':'running','corpus':'fever_original_wiki_jsonl',
              'sentence_id_scheme':'original_page_and_line','input_files':[],
              'retrieval':'FTS5 BM25 candidate retrieval; optional existing semantic reranking',
              'provenance_note':'User-supplied original corpus; compare source checksums to the dataset distribution. This is not a live-Wikipedia snapshot.'}
    def save():manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
    save();count=0
    try:
        db.execute('CREATE TABLE sentences (page TEXT NOT NULL, line INTEGER NOT NULL, text TEXT NOT NULL, PRIMARY KEY(page,line))')
        batch=[]
        for path in paths:
            digest=hashlib.sha256();size=0
            with path.open('rb') as handle:
                for raw in handle:
                    digest.update(raw);size+=len(raw)
                    if not raw.strip():continue
                    page=json.loads(raw)
                    if not isinstance(page.get('id'),str) or not page['id']:
                        raise ValueError('Original page ID missing')
                    for line in page['lines'].splitlines():
                        fields=line.split('\t',2)
                        if len(fields)<2 or not fields[1].strip():continue
                        number=int(fields[0])
                        if number<0:raise ValueError('Negative sentence ID')
                        batch.append((page['id'],number,fields[1]))
                        count+=1
                        if len(batch)>=10000:
                            db.executemany('INSERT INTO sentences VALUES (?,?,?)',batch);db.commit();batch=[]
            manifest['input_files'].append({'path':str(path.resolve()),'sha256':digest.hexdigest(),'bytes':size})
            save()
        if batch:db.executemany('INSERT INTO sentences VALUES (?,?,?)',batch)
        db.commit()
        if not count:raise ValueError('No original evidence sentences found')
        db.execute("CREATE VIRTUAL TABLE sentence_search USING fts5(page UNINDEXED,line UNINDEXED,text,content='sentences',content_rowid='rowid')")
        db.execute("INSERT INTO sentence_search(sentence_search) VALUES ('rebuild')")
        db.commit();db.close();db=None
        manifest.update(status='complete',sentence_count=count,index=identity(out))
    except BaseException as exc:
        manifest.update(status='failed_or_interrupted',error_type=type(exc).__name__)
        raise
    finally:
        if db is not None:db.close()
        save()
    return manifest_path


class FeverSnapshotRetriever:
    def __init__(self, db_path, manifest_path):
        path=Path(db_path).resolve()
        self.manifest=json.loads(Path(manifest_path).read_text())
        if (self.manifest.get('status')!='complete' or
            self.manifest.get('sentence_id_scheme')!='original_page_and_line' or
            self.manifest.get('corpus')!='fever_original_wiki_jsonl'):
            raise ValueError('Complete original-ID FEVER corpus manifest required')
        actual=identity(path)
        if actual['sha256'] != self.manifest['index']['sha256']:
            raise ValueError('FEVER corpus index hash mismatch')
        self.db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)

    def retrieve(self, claim, limit=100):
        if limit<1:raise ValueError('Positive candidate limit required')
        tokens=list(dict.fromkeys(re.findall(r'\w+',claim,flags=re.UNICODE)))[:64]
        if not tokens:return []
        query=' OR '.join('"'+token+'"' for token in tokens)
        rows=self.db.execute('SELECT s.page,s.line,s.text,bm25(sentence_search) FROM sentence_search '
                             'JOIN sentences s ON s.rowid=sentence_search.rowid '
                             'WHERE sentence_search MATCH ? ORDER BY bm25(sentence_search),s.page,s.line LIMIT ?',
                             (query,limit)).fetchall()
        return [{'chunk_id':f'fever:{page}:{line}','text':text,'page_title':page,'page_url':None,
                 'fever_page':page,'fever_line':line,'source_type':'fever_original_snapshot',
                 'lexical_bm25':score} for page,line,text,score in rows]

    def close(self):self.db.close()


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--wiki-dir',required=True)
    ap.add_argument('--output',required=True)
    args=ap.parse_args();print(build_index(args.wiki_dir,args.output))
