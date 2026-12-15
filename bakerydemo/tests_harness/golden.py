"""원본(2022) 서버에서 기록한 기준값을 읽는다. 기대값은 사람이 고치지 않는다. (CLAUDE.md §2-4)"""
import json
import os

GOLDEN_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests_e2e', 'golden')


def load(name):
    with open(os.path.join(GOLDEN_DIR, name + '.json'), encoding='utf-8') as f:
        return json.load(f)


def save(name, data):
    os.makedirs(GOLDEN_DIR, exist_ok=True)
    with open(os.path.join(GOLDEN_DIR, name + '.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write('\n')
