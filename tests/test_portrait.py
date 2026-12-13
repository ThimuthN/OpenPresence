import pytest
from pydantic import TypeAdapter, ValidationError

from openpresence.backup import Profile
from openpresence.preferences import Avatar


def test_portrait_profile_and_backup_bounds():
    avatar = TypeAdapter(Avatar)
    for value in ('nova', 'aster', 'p1-000000', 'p1-423311', 'f1-00000', 'f1-44432', 'f1-5443232',
                  'ink-01','f1-5443232-21','f1-5122001-12','f1-44432-01','f1-5130002-31'):
        assert avatar.validate_python(value) == value
        assert Profile(name='Luna', personality='', avatar=value, accent='#111111').avatar == value
    for invalid in ('ink-11','f1-44432-21','f1-5443232-23','f1-5443232-33','f1-50000', 'f1-64432', 'f1-5000003', 'f1-4000000',
                    'p1-500000', 'p1-030000', 'p1-004000', 'p1-000400',
                    'p1-000020', 'p1-000002', 'p1-000000<script>', 'p1-00000'):
        with pytest.raises(ValidationError):
            avatar.validate_python(invalid)
