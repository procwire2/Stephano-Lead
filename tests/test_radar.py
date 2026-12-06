import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import radar

CFG = {"keywords": "looking for,hire", "min_score": 7, "business_description": "I build sites",
       "ai_retry_wait_seconds": 0, "ai": {"primary_model": "p", "fallback_model": "f",
                                           "batch_size": 2, "batch_delay_seconds": 0}}


def test_parse_feed_lines():
    out = radar.parse_feed_lines(["https://a.com/feed | x,y", "", "https://b.com"])
    assert out == [{"rss_url": "https://a.com/feed", "feed_keywords": "x,y"},
                   {"rss_url": "https://b.com", "feed_keywords": ""}]


def test_keyword_filter_default_and_feed_specific():
    p = {"title": "Looking For a dev", "text": "", "feed_keywords": ""}
    assert radar.matches_keywords(p, "looking for")
    assert not radar.matches_keywords({**p, "feed_keywords": "scraper"}, "looking for")
    assert radar.matches_keywords({"title": "x", "text": "need a SCRAPER", "feed_keywords": "scraper"}, "z")


def test_strip_html():
    assert radar.strip_html("<p>Hi &amp; <b>bye</b></p><script>x()</script>") == "Hi & bye"


def test_fallback_model_used():
    calls = []
    def fake(model, prompt, key):
        calls.append(model)
        if model == "p":
            raise RuntimeError("429")
        return {"score": 8, "pain_point": "a", "suggested_reply": "b"}
    res, err = radar.score_post({"title": "t", "text": "x"}, CFG, "k", fake)
    assert res["score"] == 8 and calls == ["p", "f"] and err is None


def test_two_rounds_then_fail():
    calls = []
    def fake(model, prompt, key):
        calls.append(model)
        raise RuntimeError("boom")
    res, err = radar.score_post({"title": "t", "text": "x"}, CFG, "k", fake)
    assert res is None and "boom" in err and calls == ["p", "f", "p", "f"]


def test_score_all_batches():
    posts = [{"title": str(i), "text": ""} for i in range(5)]
    out = radar.score_all(posts, CFG, "k", lambda m, p, k: {"score": 9, "pain_point": "", "suggested_reply": ""})
    assert len(out) == 5 and all(r[1]["score"] == 9 for r in out)


def test_markdown_escape_and_error_text():
    assert radar.md_escape("a_b*c[d") == "a\\_b\\*c\\[d"
    t = radar.ai_error_text([({"title": "<x>", "link": "http://l"}, "err&")])
    assert "&lt;x&gt;" in t and "err&amp;" in t


def test_end_to_end_dry_run(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(radar, "SEEN_FILE", tmp_path / "seen.json")
    monkeypatch.setattr(radar, "fetch_feed", lambda feed: [
        {"title": "Looking for a developer", "link": "http://1", "guid": "", "text": "", "feed_keywords": ""},
        {"title": "Unrelated", "link": "http://2", "guid": "", "text": "", "feed_keywords": ""}])
    cfg = {**CFG, "rss_urls": ["https://x.com/feed"], "feed_retry_wait_seconds": 0}
    radar.run(cfg, dry_run=True, gemini=lambda m, p, k: {"score": 9, "pain_point": "p", "suggested_reply": "r"})
    out = capsys.readouterr().out
    assert "1 new posts match" in out and "LEAD -> http://1" in out


def test_seen_is_saved_and_skips_next_time(monkeypatch, tmp_path):
    monkeypatch.setattr(radar, "SEEN_FILE", tmp_path / "seen.json")
    monkeypatch.setenv("GEMINI_API_KEY", "k"); monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    sent = []
    monkeypatch.setattr(radar, "telegram", lambda *a, **k: (sent.append(a[2]) or (True, "")))
    monkeypatch.setattr(radar, "fetch_feed", lambda feed: [
        {"title": "hire me", "link": "http://1", "guid": "", "text": "", "feed_keywords": ""}])
    cfg = {**CFG, "rss_urls": ["u"], "feed_retry_wait_seconds": 0}
    g = lambda m, p, k: {"score": 9, "pain_point": "p_q", "suggested_reply": "r"}
    radar.run(cfg, gemini=g); radar.run(cfg, gemini=g)
    assert len(sent) == 1 and "http://1" in radar.load_seen()
