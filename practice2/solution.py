import json
from pydantic import BaseModel, Field, field_validator, ValidationError
from pathlib import Path
from typing import Annotated, List

BASE_DIR = Path(__file__).parent
data = json.load(open(BASE_DIR / 'api_response.json', encoding='utf-8'))
records = data['results']
valid, invalid = [], []

class Profile(BaseModel):
    country: str
    tier: str
    score: float = Field(ge=0, le=100)

class User(BaseModel):
    id: int
    username: str
    email: str
    age: int = Field(ge=0)
    is_active:bool
    signup_date: str
    profile: Profile
    tags: List[str] = []

    @field_validator('email')
    @classmethod
    def normalize_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not v:
            raise ValueError('email은 비어있을 수 없습니다')
        if '@' not in v:
            raise ValueError('email 형식이 올바르지 않습니다 (@ 없음)')
        return v

for i, row in enumerate(records):
    try:
        valid.append(User(**row))
    except ValidationError as e:
        invalid.append({
            'index': i,
            'data': row,
            'errors': e.errors(),
        })

print(f'전체 {len(records)}건 -> 유효 {len(valid)} / 오염 {len(invalid)}')
print(f"{'행':<4}{'필드':<12}{'사유'}")
for item in invalid:
    for err in item['errors']:
        field = '.'.join(str(x) for x in err['loc'])
        print(f"{item['index']+1:<4}{field:<12}{err['msg']}")