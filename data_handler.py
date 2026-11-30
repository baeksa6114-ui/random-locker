import re
from pathlib import Path
import pandas as pd

FIELDS = ['타임스탬프', '학번', '이름', '전화번호']
ALIASES = {'타임스탬프': ['타임스탬프', 'timestamp', '신청시간'], '학번': ['학번', 'studentid', 'studentnumber'], '이름': ['이름', '성명', 'name'], '전화번호': ['전화번호', '연락처', '핸드폰번호', '휴대폰번호', 'phone']}

def read_table(path, sheet=0):
    if Path(path).suffix.lower() == '.csv':
        try:
            return pd.read_csv(path, dtype=str, keep_default_na=False, encoding='utf-8-sig')
        except UnicodeDecodeError:
            return pd.read_csv(path, dtype=str, keep_default_na=False, encoding='cp949')
    return pd.read_excel(path, sheet_name=sheet, dtype=str, keep_default_na=False, engine='openpyxl')

def guess_columns(columns):
    def norm(s): return re.sub(r'[\s_\-()]', '', str(s)).lower()
    result = {}
    for field, aliases in ALIASES.items():
        for col in columns:
            if norm(col) in aliases:
                result[field] = col
                break
    return result

def validate(df, mapping, pattern=r'.+', existing_ids=()):
    try:
        regex = re.compile(pattern)
    except re.error as e:
        raise ValueError(f'학번 정규식 오류: {e}')
    seen = set(existing_ids)
    valid, issues = [], []
    for index, row in df.iterrows():
        person = {field: str(row[mapping[field]]).strip() if mapping.get(field) else '' for field in FIELDS}
        errors = [f'{field} 누락' for field in ['학번', '이름', '전화번호'] if not person[field]]
        if person['학번'] and not regex.fullmatch(person['학번']): errors.append('학번 형식 오류')
        if person['전화번호'] and not re.fullmatch(r'[0-9+()\-\s]+', person['전화번호']): errors.append('전화번호 형식 오류')
        duplicate = bool(person['학번'] and person['학번'] in seen)
        if person['학번']: seen.add(person['학번'])
        if duplicate: errors.append('학번 중복')
        if errors: issues.append(dict(person, 행=str(index + 2), 사유=', '.join(errors), 구분='중복' if duplicate else '오류'))
        else: valid.append(person)
    return valid, issues

def load_existing(path):
    df = read_table(path, '배정자')
    required = ['사물함 번호', '학번', '이름', '전화번호']
    if not set(required) <= set(df.columns): raise ValueError('배정자 시트에 필요한 열이 없습니다.')
    records = []
    for _, row in df.iterrows():
        record = {key: str(row[key]).strip() for key in required}
        record['사물함 번호'] = record['사물함 번호'].upper()
        if not all(record.values()): raise ValueError('기존 배정에 빈 값이 있습니다.')
        records.append(record)
    if len({x['사물함 번호'] for x in records}) != len(records) or len({x['학번'] for x in records}) != len(records):
        raise ValueError('기존 배정에 중복된 사물함 번호 또는 학번이 있습니다.')
    return records
