"""Static dashboard tests for the Profiles navigation copy."""
from pathlib import Path


def test_profiles_nav_label_uses_short_multi_agents_copy():
    root = Path(__file__).resolve().parents[2]
    candidates = [
        root / "web" / "src" / "i18n" / "en.ts",
        root / "desktop-electron" / "src" / "shared" / "i18n" / "locales" / "en" / "navigation.ts",
    ]
    en_i18n = next((p for p in candidates if p.exists()), candidates[-1])

    content = en_i18n.read_text(encoding="utf-8")

    assert '"Profiles"' in content or "'Profiles'" in content or "profiles : multi agents" in content
    assert "Profiles: Running Multiple Agents" not in content
