from datetime import date

from src.services import repository as repo


def test_create_and_list_habits(db_session, test_user):
    repo.create_habit(db_session, test_user.id, "Su içtim", "#00f", "💧")
    repo.create_habit(db_session, test_user.id, "Vitamin", "#0f0", "💊")

    # Kayıtla gelen yerleşik Spor/Kreatin + yeni eklenenler birlikte listelenir.
    habits = repo.list_habits(db_session, test_user.id)
    assert [h.name for h in habits] == ["Spor", "Kreatin", "Su içtim", "Vitamin"]


def test_get_habit_ownership(db_session, test_user):
    from src.services import auth as auth_service

    other = auth_service.register_user(db_session, "other@test.com", "password123")
    habit = repo.create_habit(db_session, test_user.id, "Gizli", "#000", "🔒")

    # Sahibi görür, başkası göremez (None)
    assert repo.get_habit(db_session, test_user.id, habit.id) is not None
    assert repo.get_habit(db_session, other.id, habit.id) is None


def test_archived_excluded_by_default(db_session, test_user):
    # test_user kayıtla 2 yerleşik habit getirir; arşivlenen onların dışında.
    base = len(repo.list_habits(db_session, test_user.id))
    h = repo.create_habit(db_session, test_user.id, "Eski", "#000", "📦")
    repo.update_habit(db_session, h, archived=True)

    assert len(repo.list_habits(db_session, test_user.id)) == base
    assert (
        len(repo.list_habits(db_session, test_user.id, include_archived=True))
        == base + 1
    )


def test_toggle_habit_log(db_session, test_user):
    h = repo.create_habit(db_session, test_user.id, "Koşu", "#f00", "🏃")
    day = date(2026, 6, 1)

    assert repo.toggle_habit_log(db_session, h, day) is True  # ekle
    assert repo.is_logged(db_session, h.id, day) is True
    assert repo.toggle_habit_log(db_session, h, day) is False  # kaldır
    assert repo.is_logged(db_session, h.id, day) is False


def test_list_habit_logs_range(db_session, test_user):
    h = repo.create_habit(db_session, test_user.id, "Esneme", "#0ff", "🧘")
    for d in (date(2026, 6, 1), date(2026, 6, 3), date(2026, 6, 5)):
        repo.toggle_habit_log(db_session, h, d)

    logs = repo.list_habit_logs(db_session, h.id, start=date(2026, 6, 2), end=date(2026, 6, 4))
    assert logs == [date(2026, 6, 3)]


def test_delete_habit_cascades_logs(db_session, test_user):
    h = repo.create_habit(db_session, test_user.id, "Geçici", "#000", "⏳")
    repo.toggle_habit_log(db_session, h, date(2026, 6, 1))
    hid = h.id

    repo.delete_habit(db_session, h)
    assert repo.get_habit(db_session, test_user.id, hid) is None
    assert repo.list_habit_logs(db_session, hid) == []


# --- Token'lar --------------------------------------------------------------


def test_issue_token_idempotent(db_session, test_user):
    h = repo.create_habit(db_session, test_user.id, "Kreatin", "#0f0", "💊")

    t1 = repo.issue_token(db_session, h)
    t2 = repo.issue_token(db_session, h)
    assert t1.token == t2.token  # aynı token döner (QR'ı bozmaz)


def test_get_token_by_value(db_session, test_user):
    h = repo.create_habit(db_session, test_user.id, "Kreatin", "#0f0", "💊")
    t = repo.issue_token(db_session, h)

    resolved = repo.get_token_by_value(db_session, t.token)
    assert resolved is not None
    assert resolved.id == h.id


def test_revoke_token(db_session, test_user):
    h = repo.create_habit(db_session, test_user.id, "Kreatin", "#0f0", "💊")
    t = repo.issue_token(db_session, h)

    assert repo.revoke_token(db_session, h) is True
    assert repo.get_token_by_value(db_session, t.token) is None  # iptal -> None
    assert repo.revoke_token(db_session, h) is False  # iptal edilecek aktif token yok


def test_rotate_token_invalidates_old(db_session, test_user):
    h = repo.create_habit(db_session, test_user.id, "Kreatin", "#0f0", "💊")
    old = repo.issue_token(db_session, h)

    new = repo.rotate_token(db_session, h)
    assert new.token != old.token
    assert repo.get_token_by_value(db_session, old.token) is None  # eski geçersiz
    assert repo.get_token_by_value(db_session, new.token).id == h.id


def test_habit_streak_via_helper(db_session, test_user):
    from src.services.stats import habit_current_streak

    h = repo.create_habit(db_session, test_user.id, "Su", "#00f", "💧")
    today = date(2026, 6, 5)
    for d in (date(2026, 6, 5), date(2026, 6, 4), date(2026, 6, 3)):
        repo.toggle_habit_log(db_session, h, d)
    # boşluk: 6-2 yok -> seri 3'te durur
    repo.toggle_habit_log(db_session, h, date(2026, 6, 1))

    logged = repo.list_habit_logs(db_session, h.id)
    assert habit_current_streak(logged, today) == 3
