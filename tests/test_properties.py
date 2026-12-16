import os
import string
import tempfile

# Must be set before importing the app
os.environ.setdefault("FLASK_SECRET_KEY", "test-secret-key")
os.environ["SQLALCHEMY_DATABASE_URI"] = (
    f"sqlite:///{os.path.join(tempfile.mkdtemp(), 'test.db')}"
)
os.environ["SESSION_COOKIE_SECURE"] = "false"

from hypothesis import given, settings
from hypothesis import strategies as st

from main import create_app

app = create_app()
app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)

with app.app_context():
    app.extensions["sqlalchemy"].create_all()

client = app.test_client()


def _post_urls():
    urls = set()
    adapter = app.url_map.bind("localhost")
    for rule in app.url_map.iter_rules():
        if "POST" not in rule.methods or rule.endpoint == "static":
            continue
        try:
            urls.add(adapter.build(rule.endpoint, {a: 1 for a in rule.arguments}))
        except Exception:
            continue
    return sorted(urls)


POST_URLS = _post_urls()

path_text = st.text(alphabet=string.ascii_letters + string.digits + "-_/.%", max_size=40)
form_data = st.dictionaries(
    st.text(min_size=1, max_size=20), st.text(max_size=200), max_size=6
)


@settings(max_examples=100, deadline=None)
@given(path=path_text)
def test_get_never_returns_5xx(path):
    response = client.get("/" + path.lstrip("/"))
    assert response.status_code < 500


@settings(max_examples=100, deadline=None)
@given(data=form_data)
def test_post_never_returns_5xx(data):
    for url in POST_URLS:
        response = client.post(url, data=data)
        assert response.status_code < 500, url
