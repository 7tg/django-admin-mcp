"""
Inline rows answer to the same access rules as the child model's own tools:
the inline's get_queryset(), the child ModelAdmin's get_queryset(), and the
child ModelAdmin's model-level and object-level permissions.
"""

import json
import uuid
from unittest.mock import patch

import pytest
from asgiref.sync import async_to_sync
from django.contrib import admin
from django.contrib.admin.sites import site
from django.contrib.auth.models import Permission, User

from django_admin_mcp.handlers import create_mock_request, handle_create, handle_get, handle_update
from django_admin_mcp.handlers.base import get_model_admin
from django_admin_mcp.mixin import MCPAdminMixin
from tests.models import Article, Author

pytestmark = pytest.mark.django_db


def call(handler, model_name, arguments, user):
    return json.loads(async_to_sync(handler)(model_name, arguments, create_mock_request(user))[0].text)


def update_inline(author, user, *operations):
    arguments = {"id": author.pk, "data": {"bio": "new"}, "inlines": {"article": list(operations)}}
    return call(handle_update, "author", arguments, user)


def error_codes(response):
    assert response.get("code") == "inline_error", response
    return [error.get("code") for error in response["inlines"]["errors"]]


@pytest.fixture
def article_admin():
    return get_model_admin("article")[1]


@pytest.fixture
def article_inline():
    return get_model_admin("author")[1].inlines[0]


@pytest.fixture
def user():
    user = User.objects.create_user(f"inline_scope_{uuid.uuid4().hex[:8]}", is_staff=True)
    codenames = ["view_author", "add_author", "change_author"]
    codenames += ["view_article", "add_article", "change_article", "delete_article"]
    user.user_permissions.set(
        Permission.objects.filter(content_type__app_label="tests", codename__in=codenames),
    )
    return user


@pytest.fixture
def author():
    return Author.objects.create(name="Parent", email=f"{uuid.uuid4().hex[:8]}@example.com")


@pytest.fixture
def draft(author):
    return Article.objects.create(title="Draft", content="x", author=author)


@pytest.fixture
def published(author):
    return Article.objects.create(title="Published", content="x", author=author, is_published=True)


def drafts_only(self, request):
    return Article.objects.filter(is_published=False)


def unless_published(self, request, obj=None):
    return obj is None or not obj.is_published


def operation(op, article):
    if op == "delete":
        return {"id": article.pk, "_delete": True}
    return {"id": article.pk, "data": {"title": "TAMPERED"}}


def assert_untouched(author, article):
    author.refresh_from_db()
    assert author.bio == ""
    article.refresh_from_db()
    assert article.title == "Published"


@pytest.mark.parametrize("op", ["change", "delete"])
@pytest.mark.parametrize("scoped_by", ["child admin", "inline"])
def test_row_outside_queryset_cannot_be_written(op, scoped_by, author, published, user, article_admin, article_inline):
    target = type(article_admin) if scoped_by == "child admin" else article_inline
    with patch.object(target, "get_queryset", drafts_only):
        response = update_inline(author, user, operation(op, published))

    assert error_codes(response) == ["not_found"]
    assert_untouched(author, published)


@pytest.mark.parametrize("op", ["change", "delete"])
def test_object_permission_of_child_admin_applies(op, author, published, user, article_admin):
    with patch.object(type(article_admin), f"has_{op}_permission", unless_published):
        response = update_inline(author, user, operation(op, published))

    assert error_codes(response) == ["permission_denied"]
    assert_untouched(author, published)


@pytest.mark.parametrize("op", ["change", "delete"])
def test_model_permission_of_child_admin_applies(op, author, published, user, article_admin):
    with patch.object(type(article_admin), f"has_{op}_permission", lambda self, request, obj=None: False):
        response = update_inline(author, user, operation(op, published))

    assert error_codes(response) == ["permission_denied"]
    assert_untouched(author, published)


def test_delete_cannot_cascade_past_permissions(author, published, user, article_admin):
    """Same refusal as delete_article when the cascade reaches rows the user may not delete."""
    deleted_objects = ([], {}, {"secret"}, [])
    with patch.object(type(article_admin), "get_deleted_objects", lambda self, objs, request: deleted_objects):
        response = update_inline(author, user, operation("delete", published))

    assert error_codes(response) == ["permission_denied"]
    assert_untouched(author, published)


@pytest.mark.parametrize("parent_op", ["create", "update"])
def test_add_permission_of_child_admin_applies(parent_op, author, user, article_admin):
    row = {"data": {"title": "New", "content": "x"}}
    with patch.object(type(article_admin), "has_add_permission", lambda self, request: False):
        if parent_op == "update":
            response = update_inline(author, user, row)
        else:
            data = {"name": "Other", "email": "other-parent@example.com"}
            response = call(handle_create, "author", {"data": data, "inlines": {"article": [row]}}, user)

    assert error_codes(response) == ["permission_denied"]
    assert not author.articles.exists()
    assert not Author.objects.filter(email="other-parent@example.com").exists()


def test_rows_within_scope_are_still_written(author, draft, published, user, article_admin, article_inline):
    admin_class = type(article_admin)
    with (
        patch.object(admin_class, "get_queryset", drafts_only),
        patch.object(article_inline, "get_queryset", drafts_only),
        patch.object(admin_class, "has_change_permission", unless_published),
        patch.object(admin_class, "has_delete_permission", unless_published),
    ):
        response = update_inline(
            author, user, {"id": draft.pk, "data": {"title": "Edited"}}, {"data": {"title": "New", "content": "x"}}
        )
        assert response["success"] is True, response
        draft.refresh_from_db()
        assert draft.title == "Edited"

        response = update_inline(author, user, {"id": draft.pk, "_delete": True})
        assert response["success"] is True, response

    assert set(author.articles.values_list("title", flat=True)) == {"New", "Published"}


def test_max_num_counts_rows_outside_queryset(author, published, user, article_admin, article_inline):
    """Hiding a row must not make room for another one."""
    with (
        patch.object(type(article_admin), "get_queryset", drafts_only),
        patch.object(article_inline, "max_num", 1),
    ):
        response = update_inline(author, user, {"data": {"title": "New", "content": "x"}})

    assert error_codes(response) == ["max_num_exceeded"]


def test_get_omits_rows_outside_inline_queryset(author, draft, published, user, article_inline):
    with patch.object(article_inline, "get_queryset", drafts_only):
        response = call(handle_get, "author", {"id": author.pk, "include_inlines": True}, user)

    assert [row["title"] for row in response["_inlines"]["article"]] == ["Draft"]


def test_child_admin_registered_only_with_the_admin_site_applies(author, draft, published, user):
    """A child never exposed to MCP is still governed by its ModelAdmin."""

    class PlainArticleAdmin(admin.ModelAdmin):
        get_queryset = drafts_only

    with patch.dict(MCPAdminMixin._registered_models), patch.dict(site._registry):
        MCPAdminMixin._registered_models.pop("article")
        site._registry[Article] = PlainArticleAdmin(Article, site)

        read = call(handle_get, "author", {"id": author.pk, "include_inlines": True}, user)
        write = update_inline(author, user, operation("change", published))

    assert [row["title"] for row in read["_inlines"]["article"]] == ["Draft"]
    assert error_codes(write) == ["not_found"]
    assert_untouched(author, published)
