import random
import re

def locker_key(value):
    m = re.fullmatch(r'([A-Z]+)(\d+)', str(value).upper().strip())
    if not m:
        raise ValueError(f'잘못된 사물함 번호: {value}')
    return m.group(1), int(m.group(2))

def make_lockers(rows, columns, excluded='', start_column=1):
    rows = [x.strip().upper() for x in rows.split(',')] if ',' in rows else list(rows.strip().upper())
    if not rows or any(not re.fullmatch(r'[A-Z]+', x) for x in rows) or len(set(rows)) != len(rows):
        raise ValueError('행은 중복 없는 영문으로 입력하세요. 예: ABCDE 또는 AA,AB')
    columns = int(columns)
    start_column = int(start_column)
    if not 1 <= start_column <= columns <= 1000:
        raise ValueError('시작 번호와 마지막 번호는 1~1000이어야 하며 시작 번호가 더 클 수 없습니다.')
    all_lockers = [f'{row}{col}' for row in rows for col in range(start_column, columns + 1)]
    excluded_set = {x.strip().upper() for x in excluded.split(',') if x.strip()}
    unknown = excluded_set - set(all_lockers)
    if unknown:
        raise ValueError('범위 밖 제외 번호: ' + ', '.join(sorted(unknown)))
    return sorted(set(all_lockers) - excluded_set, key=locker_key)

def draw(applicants, lockers, existing=None):
    existing = list(existing or [])
    used = {x['사물함 번호'] for x in existing}
    if len(used) != len(existing) or not used <= set(lockers):
        raise ValueError('기존 배정 번호가 중복되었거나 현재 사용 가능한 범위 밖입니다.')
    occupied_ids = {x['학번'] for x in existing}
    if len(occupied_ids) != len(existing):
        raise ValueError('기존 배정에 중복 학번이 있습니다.')
    if occupied_ids & {x['학번'] for x in applicants}:
        raise ValueError('기존 배정자와 중복된 신청자가 있습니다.')
    candidates = list(applicants)
    available = sorted((x for x in lockers if x not in used), key=locker_key)
    rng = random.SystemRandom()
    rng.shuffle(candidates)
    count = min(len(candidates), len(available))
    assigned = existing + [dict(person, **{'사물함 번호': number}) for person, number in zip(candidates[:count], available[:count])]
    assigned.sort(key=lambda x: locker_key(x['사물함 번호']))
    return assigned, candidates[count:], sorted(available[count:], key=locker_key)
