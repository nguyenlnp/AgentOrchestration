from src.api.table_renderer import allowed_columns, render_table_rows


def test_hidden_sensitive_columns_are_absent_from_markup():
    rows = [
        {
            "name": "Ada",
            "email": "ada@example.test",
            "token": "secret-token",
            "role": "admin",
        }
    ]

    markup = render_table_rows(
        rows,
        columns=["name", "email", "token", "role"],
        visible_columns=["name", "role"],
        authorized_columns=["email", "token"],
    )

    assert "Ada" in markup
    assert "admin" in markup
    assert "ada@example.test" not in markup
    assert "secret-token" not in markup
    assert 'data-column="email"' not in markup
    assert 'data-column="token"' not in markup


def test_sensitive_columns_require_authorization_before_rendering():
    rows = [{"name": "Grace", "email": "grace@example.test", "api_key": "key-123"}]

    markup = render_table_rows(
        rows,
        columns=["name", "email", "api_key"],
        visible_columns=["name", "email", "api_key"],
        authorized_columns=["email"],
    )

    assert "Grace" in markup
    assert "grace@example.test" in markup
    assert "key-123" not in markup
    assert 'data-column="api_key"' not in markup


def test_allowed_columns_preserves_order_after_visibility_and_auth_filters():
    assert allowed_columns(
        ["name", "email", "role", "secret"],
        visible_columns=["secret", "role", "name"],
        authorized_columns=["secret"],
    ) == ["name", "role", "secret"]
