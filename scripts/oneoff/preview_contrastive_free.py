#!/usr/bin/env python3
"""Exploratory $0 preview of the FREE contrastive knobs (length/language/scope).

Eyeball REAL targets + REAL directives + REAL deterministic gates without paying
for Q-gen / translate / retrieval. The question is the only generated part of
these knobs, so we stub it (clearly marked) — the target (his real post / «хз»),
the directive line, and the FREE gate (length count / lang detect / refusal-set
membership) are all authentic. Retrieval is stubbed to [] (oracle injected), so
no Voyage/Together call fires.

Run (from ~/cursor_projects/homebound, build DB up on :5434):
  DJANGO_SETTINGS_MODULE=django_config.settings PYTHONPATH=bazel-bin:. \
  DB_HOST=localhost DB_PORT=5434 DB_NAME=homebound DB_USER=postgres \
  DB_PASSWORD=sftbuild .venv/bin/python scripts/oneoff/preview_contrastive_free.py
"""
from __future__ import annotations

import os
import sys

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "django_config.settings")
django.setup()

from blog import sft_contrastive  # noqa: E402
from blog.models import Post, PostVisibility  # noqa: E402
from blog.sft_common import _detect_lang  # noqa: E402
from blog.sft_qgen import QGenItem  # noqa: E402

PLACEHOLDER = {"ru": "о чём это?", "en": "what's this about?"}
XLATE = {"ru": "а можешь по-русски рассказать, о чём тут речь?",
         "en": "could you tell me in english what this is about?"}


def stub_qgen(post: Post) -> list[QGenItem]:
    """One synthetic visitor Q in the post's language; answer_span = real body."""
    text = (post.content_text or "").strip()
    lang = _detect_lang(text)
    lang = lang if lang in ("ru", "en") else "ru"
    return [QGenItem(question=PLACEHOLDER[lang], answer_span=text, lang=lang)]


def stub_translate(q: str, lang: str) -> str:
    return XLATE.get(lang, q)


def no_retrieval(_q: str, _k: int):  # offline — oracle gets injected downstream
    return []


def main() -> None:
    posts = list(
        Post.objects.filter(visibility=PostVisibility.PUBLIC)
        .exclude(content_text="")
        .order_by("?")[:120]
    )
    stats: dict = {}
    knobs = {
        "length_register": sft_contrastive.iter_length_register(
            posts, qgen_fn=stub_qgen, persona_system="<<PERSONA>>", stats=stats,
            retrieve_fn=no_retrieval, limit=4),
        "language_default": sft_contrastive.iter_language_default(
            posts, qgen_fn=stub_qgen, translate_fn=stub_translate,
            persona_system="<<PERSONA>>", stats=stats, retrieve_fn=no_retrieval, limit=4),
        "scope_refuse": sft_contrastive.iter_scope(
            posts, qgen_fn=stub_qgen, persona_system="<<PERSONA>>", stats=stats,
            retrieve_fn=no_retrieval, limit=6),
    }
    sep = "─" * 78
    for knob, gen in knobs.items():
        print(sep)
        print(f"### KNOB: {knob}")
        print(sep)
        for ex in gen:
            m = ex.meta
            sysm, user, asst = (msg["content"] for msg in ex.messages)
            directive = ""
            if "## For this conversation:" in sysm:
                directive = sysm.split("## For this conversation:", 1)[1].strip()
            q = user.split("# Visitor question")[-1].strip()
            print(f"\n[{m.get('knob_value')}]  lang={m.get('lang')}  "
                  f"real_target={m.get('real_target')}  "
                  f"extra={ {k: v for k, v in m.items() if k in ('question_lang', 'narrow_topic')} }")
            print(f"  DIRECTIVE: {directive}")
            print(f"  Q (synthetic): {q}")
            tgt = asst if len(asst) <= 600 else asst[:600] + " …[trunc]"
            print(f"  A (REAL target): {tgt}")
        print()
    print(sep)
    print("stats:", {k: v for k, v in sorted(stats.items())})


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.exit(0)
