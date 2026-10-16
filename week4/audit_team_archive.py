"""팀 GitHub 압축 자료를 별도 raw/team_received에 보존하고 기존 파일과 비교.
압축 내부 파일은 데이터로만 읽으며 실행하지 않는다.
"""
import argparse,csv,hashlib,io,json,stat,zipfile
from pathlib import Path,PurePosixPath

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()

def csv_info(p):
    for enc in ['utf-8-sig','cp949']:
        try:
            with p.open(encoding=enc,newline='') as f:
                r=csv.DictReader(f);cols=r.fieldnames;rows=0;regions=set();dates=set();bad=0
                regioncols=[c for c in cols if any(w in c.lower() for w in ['소재지전체주소','소재지도로명주소','시도명','opnsfteamcode','자치단체코드'])]
                for row in r:
                    rows+=1;bad+=int(None in row or any(v is None for v in row.values()))
                    for c in regioncols:
                        v=row.get(c) or '';regions.add(v.split()[0] if v.split() else '')
                    for c in ['기준_년분기_코드','STDR_YYQU_CD']:
                        if c in row:dates.add(row[c])
            return {'rows':rows,'columns':len(cols),'encoding':enc,'width_errors':bad,'headers':cols,'region_values':sorted(regions)[:150],'periods':sorted(dates)}
        except UnicodeDecodeError:continue
    return {'error':'encoding_not_identified'}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--archive',type=Path,required=True);ap.add_argument('--root',type=Path,required=True);a=ap.parse_args()
    root=a.root.resolve();dest=root/'data/raw/team_received/github_02dfa6a7';dest.mkdir(parents=True,exist_ok=True)
    old={}
    for p in (root/'shop-data/raw').rglob('*'):
        if p.is_file():old.setdefault(p.name,[]).append(p)
    report={'repository':'https://github.com/choicomet/-shop','commit':'02dfa6a7cf8941c8f4370c191af6258b1fb35640','parts_verified':20,'part_bytes':478800263,'archive_sha256':digest(a.archive),'files':[]}
    with zipfile.ZipFile(a.archive,metadata_encoding='cp949') as z:
        for info in z.infolist():
            name=PurePosixPath(info.filename.replace('\\','/'))
            if name.is_absolute() or '..' in name.parts or ':' in str(name) or stat.S_ISLNK(info.external_attr>>16):raise ValueError('unsafe member')
            if info.is_dir():continue
            p=dest.joinpath(*name.parts);p.parent.mkdir(parents=True,exist_ok=True)
            h=hashlib.sha256()
            with z.open(info) as fi,p.open('wb') as fo:
                for b in iter(lambda:fi.read(1048576),b''):fo.write(b);h.update(b)
            rec={'archive_path':str(name),'local_path':str(p),'bytes':p.stat().st_size,'sha256':h.hexdigest(),'zip_crc_check':'passed'}
            rec['existing_same_name']=[{'path':str(q),'identical':digest(q)==h.hexdigest()} for q in old.get(p.name,[])]
            if p.suffix=='.csv':rec['csv']=csv_info(p)
            if p.suffix=='.zip':
                rec['nested_files']=[]
                with zipfile.ZipFile(p,metadata_encoding='cp949') as inner:
                    for ni in inner.infolist():
                        if ni.is_dir():continue
                        data=inner.read(ni);item={'name':ni.filename,'bytes':len(data),'crc_check':'passed'}
                        if ni.filename.lower().endswith('.csv'):
                            for enc in ['utf-8-sig','cp949']:
                                try:
                                    rr=csv.DictReader(io.StringIO(data.decode(enc)));cols=rr.fieldnames;nr=0;qs=set()
                                    for row in rr:
                                        nr+=1
                                        for c in ['기준_년분기_코드','STDR_YYQU_CD']:
                                            if c in row:qs.add(row[c])
                                    item.update(rows=nr,columns=len(cols),encoding=enc,periods=sorted(qs));break
                                except UnicodeDecodeError:continue
                        rec['nested_files'].append(item)
            report['files'].append(rec);print(p.name,rec.get('csv',{}).get('rows',''),flush=True)
    reports=root/'data/reports/team_archive';reports.mkdir(parents=True,exist_ok=True)
    (reports/'github_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Report:',reports/'github_audit.json',flush=True)

if __name__=='__main__':main()
