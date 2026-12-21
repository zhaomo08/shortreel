import pytest

from scripts.project_status_sync import OWNER, REPO, _is_configured_repo, derive_status


@pytest.mark.parametrize(
    ("state", "labels", "has_assignee", "has_open_closing_pr", "expected"),
    [
        # Spec / parked 置空，优先于其余一切信号
        ("OPEN", {"Spec", "ready-for-agent"}, True, True, None),
        ("CLOSED", {"parked"}, False, False, None),
        # closed → Done，优先于 open PR 与 assignee
        ("CLOSED", {"needs-triage"}, True, True, "Done"),
        # open closing PR → In review，优先于 assignee 与 ready 标签
        ("OPEN", {"ready-for-agent"}, True, True, "In review"),
        # assignee → In progress，优先于 ready / needs-info 标签
        ("OPEN", {"ready-for-human", "needs-info"}, True, False, "In progress"),
        # ready-for-agent 优先于 ready-for-human，ready-for-human 优先于 needs-info
        ("OPEN", {"ready-for-agent", "ready-for-human"}, False, False, "Ready · agent"),
        ("OPEN", {"ready-for-human", "needs-info"}, False, False, "Ready · human"),
        ("OPEN", {"needs-info", "needs-triage"}, False, False, "Needs info"),
        # needs-triage 与无标签一律兜底 Inbox
        ("OPEN", {"needs-triage"}, False, False, "Inbox"),
        ("OPEN", set(), False, False, "Inbox"),
    ],
)
def test_derive_status_priority(state, labels, has_assignee, has_open_closing_pr, expected):
    assert derive_status(state, labels, has_assignee, has_open_closing_pr) == expected


def test_is_configured_repo_matches_configured_repo(monkeypatch):
    monkeypatch.setenv("GITHUB_REPOSITORY", f"{OWNER}/{REPO}")
    assert _is_configured_repo() is True


def test_is_configured_repo_rejects_fork(monkeypatch):
    # fork 上 OWNER/REPO 仍指向上游，守卫应判定未配置，main 直接跳过而非每日失败
    monkeypatch.setenv("GITHUB_REPOSITORY", "someone-else/some-fork")
    assert _is_configured_repo() is False


def test_is_configured_repo_unset_env_is_local_run(monkeypatch):
    # 本地手动运行不设 GITHUB_REPOSITORY，不受守卫限制
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    assert _is_configured_repo() is True
