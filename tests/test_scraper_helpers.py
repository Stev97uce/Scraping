from src.scraper import extract_shortcode, normalize_text, parse_json_ld


def test_normalize_text_collapses_whitespace_and_trims() -> None:
    assert normalize_text("  Hola   mundo  \n  Instagram ") == "Hola mundo Instagram"


def test_normalize_text_returns_none_for_empty_values() -> None:
    assert normalize_text("   ") is None
    assert normalize_text(None) is None


def test_extract_shortcode_supports_post_reel_and_tv_urls() -> None:
    assert extract_shortcode("https://www.instagram.com/p/ABC123/?utm_source=ig_web_copy_link") == "ABC123"
    assert extract_shortcode("https://www.instagram.com/reel/XYZ789/") == "XYZ789"
    assert extract_shortcode("https://www.instagram.com/tv/LMN456/") == "LMN456"


def test_parse_json_ld_handles_valid_and_invalid_content() -> None:
    assert parse_json_ld('{"name":"post"}') == {"name": "post"}
    assert parse_json_ld("not json") is None
    assert parse_json_ld(None) is None
