"""朝代里中公事内容覆盖。"""

from __future__ import annotations

from jiazu_api import era_community, stages


def test_era_community_covers_all_modules():
    assert len(era_community.ERA_COMMUNITY) == 20
    assert era_community.validate() == []
    for module in stages.MODULES:
        rows = era_community.templates_for(module[0])
        assert len(rows) >= 3
        for row in rows:
            assert row["title"] and row["body"]
            assert row["choices"]
