"""Build Chris Bartlett's website (https://bartlettcj.github.io) from one content list.

Run from anywhere:  python C:\\BartlettCJ.github.io\\_build\\build.py

What it does
- Reads the record data fetched from DataCite (`datacite_meta.json`, beside this file) for titles,
  subtitles and abstracts, so the site says exactly what the Zenodo records say.
- Copies each paper's PDF from its local source into the site under a STABLE file name. Stable
  names matter: Google Scholar remembers the PDF address, and a name that changes with every version
  breaks it. Replace the bytes, keep the name.
- Writes every page: home, the three section pages (AI, Science, Other), the Contact page, one page per
  paper edition (with the hidden citation_* tags Google Scholar reads), one page per software project
  (SOFTWARE below), sitemap.xml, robots.txt and 404.html.

To add a new work: add it to WORKS below (and its record to datacite_meta.json if it has a DOI),
run this script, preview, commit. Publishing (git push) is the owner's call: see README.md.

Folders starting with "_" are not published by GitHub Pages, so this script and its data stay in the
repository without appearing on the site.
"""
import html
import json
import shutil
from pathlib import Path

from PIL import Image  # Pillow: a figure's pixel size, for its width and height attributes

ROOT = Path(__file__).resolve().parent.parent  # the site folder (repository root)
# Page URL -> (image URL, title, caption) for each figure shown on a page, for the image sitemap.
FIGURES = {}
WEB_FIGURE_WIDTH = 1600  # pixel width of the copy a page shows; the link opens the full-size original
META = json.loads((Path(__file__).parent / "datacite_meta.json").read_text(encoding="utf-8"))
# A record's description as Zenodo holds it, with its formatting, for abstracts whose formulas need sub- and
# superscripts that the plain-text DataCite abstract loses (15 December 2026: The Price of Repair).
ABSTRACT_HTML = json.loads((Path(__file__).parent / "abstract_html.json").read_text(encoding="utf-8"))
# The Chinese abstracts, and the Japanese ones that need it (Occurrence Theory and PROM1), in plain text with their
# own full-width punctuation, which Zenodo's records hold as ASCII
# (owner, 2026-12-15: "fix the chinese on my websites"). Used for the page and the search description in place of
# the record's abstract; the wording is the same. A new Chinese edition gets an entry here,
# and a new Japanese one if its record's abstract differs from the text sent.
ABSTRACT_TEXT = json.loads((Path(__file__).parent / "abstract_text.json").read_text(encoding="utf-8"))

SITE = {
    "name": "Chris Bartlett",
    "url": "https://bartlettcj.github.io",
    "orcid": "0009-0001-3323-0131",
    "substack": "https://substack.com/@asihopeium",
    "links": [
        ("ORCID", "https://orcid.org/0009-0001-3323-0131"),
        ("Substack", "https://substack.com/@asihopeium"),
        ("X", "https://x.com/BartlettChrisJ"),
        ("LinkedIn", "https://www.linkedin.com/in/bartlettchris/"),
        ("GitHub", "https://github.com/BartlettCJ"),
    ],
}

# Home page introduction: the owner's own wording (his "Website text" doc, 2026-10-09), with spelling
# and grammar corrected and each correction reported to him. Change only on his say-so. Revised by him on
# 2026-10-19 ("consultant"; the career sentence extended; the consultancy paragraph added), lightly corrected.
INTRO = [
    "I'm a developer and specialist in applied AI. I'm also an independent researcher, futurist, consultant "
    "and writer. I write about artificial intelligence, science and medicine, and sometimes issues of "
    "philosophy and cosmology.",
    "I started my career in pharmaceuticals and biotechnology, eventually editing a national consumer "
    "health and medical magazine, later moving on to consultancy, writing, coaching and teaching, and finally "
    "to working full time on development and AI, which has been a lifelong passion.",
    "I've been living in Japan for nearly 20 years, though I was raised in the UK near Oxford, where I also "
    "graduated in Biology and Psychology from Oxford Brookes University.",
    "I consult independently as an AI specialist and futurist. If you would like advice as to how AI "
    "will likely impact you or your business in the future and how you can mitigate risks and leverage the "
    "technology, would like me to engineer, deploy and maintain systems for your business, or think I may be "
    "able to help you in any other way, please contact me. There is, of course, no fee for the initial "
    "consultation.",
]

# A short note after the introduction, in smaller muted type (owner, 2026-10-09). Empty = no note. The October 2026
# "newly constructed ... more coming soon" note was removed on his word (2026-12-14).
HOME_NOTE = ""

# Contact page text: the owner's own wording, moved here from the home page (2026-10-09).
CONTACT_TEXT = [
    "Anyone is welcome to freely contact me about my work, though I may not always be able to answer "
    "immediately. Let me know if you need an urgent reply.",
    "I also consult independently as a futurist, and as an AI specialist in particular. If you think I "
    "can help you or your business, please contact me. There is no fee for the initial consultation, of course.",
]

# Visitor counter (GoatCounter: no cookies, no personal data). Owner signed up 2026-10-11.
# Every page loads it; the "PhilArchive", "Zenodo", "Read the PDF" and "Amazon" buttons are counted as clicks.
# Empty string = no counter. Local previews are not counted (the script skips localhost).
GOATCOUNTER = "https://lczfxkzcq3qcjifb.goatcounter.com/count"

# Optional settings kept on this computer only (not in the repository).
_LOCAL = Path(__file__).parent / "local_settings.json"
LOCAL_SETTINGS = json.loads(_LOCAL.read_text(encoding="utf-8")) if _LOCAL.exists() else {}
CONTACT = LOCAL_SETTINGS.get("contact", "")

# The home page's title: name first, then what the site holds, short enough (53 characters) that search results show
# it whole. The owner's wording, 20 Dec 2026 ("not translations, I take little credit for those"; "add projects").
HOME_TITLE = "Chris Bartlett: papers, essays, projects and software"

# What Google shows under the site's name in search results (the home page's meta description).
HOME_DESCRIPTION = ("Chris Bartlett: applied AI specialist, developer, independent researcher, futurist "
                    "and writer on AI, science and medicine, philosophy and cosmology.")

SECTIONS = [
    ("ai", "AI", "ai.html", "Essays and papers on artificial intelligence."),
    # Renamed from "Science & Medicine" (owner, 2026-10-09: the next paper is ZWS, which is not
    # medicine); its line matches the AI tab's. The file name stays science.html so the address never changes.
    ("science", "Science", "science.html", "Scientific papers and essays."),
    ("other", "Other", "other.html", "Other projects and interests."),
]

# Each section page's title (browser tab and search results); the heading and the menu tab keep the short label.
# Bing Webmaster Tools flagged "AI | Chris Bartlett" and the like as too short; approved by the owner 20 Dec 2026, the
# Other page as "Projects" rather than "Translation" (he takes little credit for the translations).
SECTION_TITLES = {
    "ai": "Writing on artificial intelligence",
    "science": "Science and mathematics papers",
    "other": "Projects and software",
}

# What search engines show for each section page (its meta description). Kept apart from the short line under each
# section heading, which stays as it is: Bing Webmaster Tools flagged the 29-45 character descriptions as too short,
# and the owner approved these longer ones on 19 Dec 2026, without his name in them (the title already carries it).
SECTION_SEARCH = {
    "ai": "An essay on artificial superintelligence: Humanity represents unique and priceless data in motion.",
    # "seven" since Rare Histories joined the six on 30 Dec 2026 (the count only; the wording is as approved).
    "science": ("Occurrence Theory, a review of PROM1-associated retinal degeneration, and seven papers in mathematics "
                "and computation, each with translations into other languages."),
    "other": ("Courtly Love: Lancelot of the Lake – The Tale of the Cart, a translation with editions in many "
              "languages, and SiporaPDF, a PDF viewer for Windows."),
}

# Tabs along the top of every page: the sections, then Contact.
# Home first (owner, 2026-10-19: "a Home tab to the left of AI"; the name in the header links home too).
NAV = [("Home", "index.html")] + [(label, fname) for _sid, label, fname, _blurb in SECTIONS] + [("Contact", "contact.html")]

# Extra lines under a section's description (HTML).
SECTION_EXTRA = {
    "ai": 'More of my writing on AI is on my Substack, <a href="https://substack.com/@asihopeium">ASI Hopeium</a>.',
}

LANG_NAMES = {
    "en": "English", "ja": "日本語", "zh-Hans": "简体中文", "zh-Hant": "繁體中文", "ko": "한국어",
    "es": "Español", "ru": "Русский", "it": "Italiano", "pt-BR": "Português (Brasil)",
    "pt-PT": "Português (Portugal)", "fr": "Français", "de": "Deutsch", "ca": "Català",
    "pt": "Português", "pl": "Polski",
}

PROM1_SRC = Path(r"C:\PROM1\manuscript\2026-09-18-v0.6\publication\zenodo")
PROM1_EDITIONS = [
    # (language, record key in datacite_meta.json, sub-folder, local PDF)
    ("en", "prom1-en", "", PROM1_SRC / "deposit_en_v1.90" / "PROM1_REVIEW_v1.90.pdf"),
    ("ja", "prom1-ja", "ja", PROM1_SRC / "deposit_ja_v1.90" / "PROM1_REVIEW_v1.90_JA.pdf"),
    ("zh-Hans", "prom1-zh-hans", "zh-hans", PROM1_SRC / "deposit_zh_v1.90" / "PROM1_REVIEW_v1.90_ZH_CN.pdf"),
    ("zh-Hant", "prom1-zh-hant", "zh-hant", PROM1_SRC / "deposit_hant_v1.90" / "PROM1_REVIEW_v1.90_ZH_HANT.pdf"),
    ("ko", "prom1-ko", "ko", PROM1_SRC / "deposit_ko_v1.90" / "PROM1_REVIEW_v1.90_KO.pdf"),
    ("es", "prom1-es", "es", PROM1_SRC / "deposit_es_v1.90" / "PROM1_REVIEW_v1.90_ES.pdf"),
    ("ru", "prom1-ru", "ru", PROM1_SRC / "deposit_ru_v1.90" / "PROM1_REVIEW_v1.90_RU.pdf"),
    ("it", "prom1-it", "it", PROM1_SRC / "deposit_it_v1.90" / "PROM1_REVIEW_v1.90_Italiano.pdf"),
    ("pt-BR", "prom1-pt-br", "pt-br", PROM1_SRC / "deposit_pt_br_v1.90" / "PROM1_REVIEW_v1.90_PT_BR.pdf"),
    ("pt-PT", "prom1-pt-pt", "pt-pt", PROM1_SRC / "deposit_pt_pt_v1.90" / "PROM1_REVIEW_v1.90_PT_PT.pdf"),
    ("fr", "prom1-fr", "fr", PROM1_SRC / "deposit_fr_v1.90" / "PROM1_REVIEW_v1.90_Francais.pdf"),
]

# Papers and essays that get their own pages (and their PDF hosted here).
WORKS = [
    {
        "id": "data-in-motion",
        "section": "ai",
        "kind": "Essay",
        "path": "papers/data-in-motion/",
        "editions": [{
            "lang": "en", "key": "asi", "dir": "",
            "pdf_src": Path(r"C:\ASIHopeium\data_in_motion\published\Bartlett_2024_Humanity_data_in_motion_published_2026-09-20.pdf"),
            "pdf_name": "humanity-data-in-motion.pdf",
            "date": "2024-05-13",
            "date_line": "First published on ASI Hopeium, 13\u00a0May\u00a02024. Repository edition, 20\u00a0September\u00a02026.",
            "date_line_html": 'First published on <a href="https://substack.com/@asihopeium">ASI Hopeium</a>, '
                              "13\u00a0May\u00a02024. Repository edition, 20\u00a0September\u00a02026.",
            "licence": ("CC BY-NC-ND 4.0", "https://creativecommons.org/licenses/by-nc-nd/4.0/"),
            "cite": "Bartlett C. Humanity represents unique and priceless data in motion. ASI Hopeium, "
                    "13 May 2024. Repository edition, Zenodo, 20 September 2026.",
        }],
    },
    {
        "id": "prom1",
        "section": "science",
        "kind": "Review",
        "path": "papers/prom1/",
        "note": "The Zenodo record also holds an accessible HTML edition, a spoken-text version, a "
                "description of the figure and an audiobook.",
        # A note says what the page's own record holds, and the translations' records do not all hold what the English
        # one does: "note_swaps" replaces that sentence on the languages listed. Checked against the file lists on
        # Zenodo, 2026-12-16. A new translation needs an entry here unless its record holds everything the English
        # sentence names. Only the English, Japanese and Chinese PROM1 records have an audiobook.
        "note_swaps": {
            ("ko", "es", "ru", "it", "pt-BR", "pt-PT", "fr"): (
                "a spoken-text version, a description of the figure and an audiobook.",
                "a spoken-text version and a description of the figure."),
        },
        "editions": [
            {
                "lang": lang, "key": key, "dir": sub, "pdf_src": src,
                "pdf_name": "prom1-retinal-degeneration" + ("" if lang == "en" else "-" + sub) + ".pdf",
                # Figure 1 in the edition's language, at the full resolution deposited on Zenodo, with the
                # deposit's own figure description for its alt text (owner, 2026-10-25: "it's a good picture
                # and it deserves to be on the web on it's own in each language"; "put the highest quality
                # version we have and just fit it to the space - but let people get a high quality one").
                "figure": {
                    "src": src.with_name(src.stem + "_figure1.png"),
                    "desc": src.with_name(src.stem + "_figure_description.txt"),
                    # A name that says what the picture shows, for image search (owner, 2026-10-25).
                    "name": "prom1-retinal-degeneration-disease-model-photoreceptor-rpe-diagram"
                            + ("" if lang == "en" else "-" + sub) + ".png",
                },
                "date": "2026-09-21",
                "date_line": "Working paper, version 1.90, 21\u00a0September\u00a02026.",
                "licence": ("CC BY-NC 4.0", "https://creativecommons.org/licenses/by-nc/4.0/"),
                "cite": None,  # built from the edition's own title below
            }
            for lang, key, sub, src in PROM1_EDITIONS
        ],
    },
    # Published on Zenodo by the owner on 14 October 2026, 07:37 JST (dated 13 October 2026). The PDFs come from the
    # frozen copies in C:\MathUniPapers\repo\published\, checked against the records' checksums.
    {
        "id": "occurrence-theory",
        "section": "science",
        "kind": "Working paper",
        "path": "papers/occurrence-theory/",
        # Shown as title and subtitle, split at the record title's first ". ", as on the PDF's title page (owner,
        # 2026-10-14: "yes split the title"). The tab title and the citation tags keep the record's full title.
        "split_title": True,
        # The card's line, written for the site (owner, 2026-10-14: "sell it a bit harder" than the abstract's opening; his wording, chosen that day).
        "teaser": "Why is there something rather than nothing, and why are we conscious of anything actually happening "
                  "now? Occurrence theory is a new theory of reality that proposes an answer to both, from one "
                  "starting point: something is happening.",
        # Root-relative, because the translation pages sit one folder deeper than the English page.
        # The second line (owner, 2026-10-30: "A later paper linked to the work is 'One Ring to Host It All'", "or
        # something"; not "motivated by": "it's not very scientific").
        "note_html": 'Its computational companion is <a href="/papers/zero-without-stasis/"><i>Zero Without Stasis</i></a>.'
                     '<br>A later paper related to this work is <a href="/papers/one-ring-to-host-it-all/"><i>One Ring to '
                     'Host It All</i></a>.',
        # Version 2.367 replaced the PDF on the same record (same DOI) on 15 October 2026; the record stays dated 13 October.
        "editions": [{
            "lang": "en", "key": "occurrence-theory", "dir": "",
            "pdf_src": Path(r"C:\MathUniPapers\repo\published\Something_is_happening_Occurrence_Theory_v2.367_published_2026-10-15.pdf"),
            "pdf_name": "something-is-happening-occurrence-theory.pdf",
            "date": "2026-10-13",
            "date_line": "Working paper, version 2.367, 13\u00a0October\u00a02026.",
            "licence": ("CC BY-NC-ND 4.0", "https://creativecommons.org/licenses/by-nc-nd/4.0/"),
            "cite": "Bartlett C. Something is happening: Occurrence Theory. Finitary Occurrent Actualism, Mathematical "
                    "Intrinsic Occurrence, Evolutionary Cosmogenesis, and Conscious Actuality. Version 2.367. Zenodo, "
                    "13 October 2026.",
            # The same PDF, uploaded by the owner to PhilArchive on 20 October 2026; its button sits above "Read the PDF"
            # (owner, 2026-10-31). A plain link, not PhilPeople's widget, which loads their script on every visit.
            "philarchive": "https://philarchive.org/rec/BARSIH-6",
            # The paperback (with the companion paper), ISBN 979-8-1625-9942-5, on its primary store; its button sits under
            # "Read the PDF" (owner, 2026-11-01). Listing checked that day: ISBN-13 979-8162599425, by Chris Bartlett.
            "amazon": "https://www.amazon.com/dp/B0HN56FK79",
        }] + [
            # The translations of version 2.367, each its own record: four published by the owner on 15 October 2026,
            # six more on 19 October, Italian on 29 October. The PDFs are the frozen copies in C:\MathUniPapers\repo\published\, checked
            # against the records; the third field is the date of the copy now on the record (he replaced the
            # Japanese PDF in place on 17 October and the Simplified Chinese on 19 October).
            {
                "lang": lang, "key": "occurrence-theory-" + sub, "dir": sub,
                "pdf_src": Path(r"C:\MathUniPapers\repo\published")
                           / f"Something_is_happening_Occurrence_Theory_v2.367_{lang}_published_{filed}.pdf",
                "pdf_name": "something-is-happening-occurrence-theory-" + sub + ".pdf",
                "date": published,
                "date_line": f"Working paper, version 2.367. Translation published {int(published[8:])}\u00a0October\u00a02026.",
                "licence": ("CC BY-NC-ND 4.0", "https://creativecommons.org/licenses/by-nc-nd/4.0/"),
                "cite": None, "version": "2.367", "cite_date": f"{int(published[8:])} October 2026",
                # The Japanese paperback, ISBN 979-8-1629-5682-2, on Amazon.co.jp, its primary store (listing checked
                # 2026-11-01: ISBN-13 979-8162956822). No other translation has a paperback.
                "amazon": {"ja": "https://www.amazon.co.jp/dp/B0HNDTMTLN"}.get(lang),
            }
            for lang, sub, published, filed in (
                ("ja", "ja", "2026-10-15", "2026-10-17"), ("zh-Hans", "zh-hans", "2026-10-15", "2026-10-19"),
                ("zh-Hant", "zh-hant", "2026-10-19", "2026-10-19"), ("ko", "ko", "2026-10-19", "2026-10-19"),
                ("ru", "ru", "2026-10-15", "2026-10-15"), ("es", "es", "2026-10-15", "2026-10-15"),
                ("fr", "fr", "2026-10-19", "2026-10-19"), ("de", "de", "2026-10-19", "2026-10-19"),
                ("it", "it", "2026-10-29", "2026-10-29"),
                ("pt-BR", "pt-br", "2026-10-19", "2026-10-19"), ("pt-PT", "pt-pt", "2026-10-19", "2026-10-19"))
        ],
    },
    {
        "id": "zero-without-stasis",
        "section": "science",
        "kind": "Working paper",
        "path": "papers/zero-without-stasis/",
        # The English title has no ". " or " : ", so only the Japanese title splits, as on its PDF's title page.
        "split_title": True,
        # Root-relative, because the Japanese page sits one folder deeper than the English page.
        "note_html": 'The computational companion to <a href="/papers/occurrence-theory/"><i>Something is happening: Occurrence '
                     'Theory</i></a>. The Zenodo record also holds the supplement and the code; the code is also on '
                     '<a href="https://github.com/BartlettCJ/zws-reversible-coarsening">GitHub</a>.',
        "note_swaps": {
            ("ja", "zh-Hans"): (
                "The Zenodo record also holds the supplement and the code; the code is also on ",
                'The Zenodo record also holds the supplement; the code is in the '
                '<a href="{english_doi}">English edition\'s record</a> and on '),
        },
        "editions": [{
            "lang": "en", "key": "zws", "dir": "",
            "pdf_src": Path(r"C:\MathUniPapers\repo\published\Zero_Without_Stasis_companion_v1.49_manuscript_published_2026-10-13.pdf"),
            "pdf_name": "zero-without-stasis.pdf",
            "date": "2026-10-13",
            "date_line": "Working paper, version 1.49, 13\u00a0October\u00a02026.",
            "licence": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
            "cite": "Bartlett C. Zero Without Stasis: Organisational Emergence in an Exactly Reversible "
                    "Signed-Charge-Conserving Block Cellular Automaton. Version 1.49. Zenodo, 13 October 2026.",
            # The Occurrence theory paperback, which includes this paper (owner, 2026-11-01).
            "amazon": "https://www.amazon.com/dp/B0HN56FK79",
        }, {
            # The Japanese translation, its own record (10.5281/zenodo.23423842), published by the owner on 17 October
            # 2026 and added here on 29 October at his request. There is no frozen copy in repo\published; this build
            # file matched the record's manuscript (md5 834c2649d0171c2ba7513a3b3a03e7c0) on 29 October.
            "lang": "ja", "key": "zws-ja", "dir": "ja",
            "pdf_src": Path(r"C:\MathUniPapers\repo\translations\ja\companion\build\Zero_Without_Stasis_companion_v1.49_ja.pdf"),
            "pdf_name": "zero-without-stasis-ja.pdf",
            "date": "2026-10-17",
            "date_line": "Working paper, version 1.49. Translation published 17\u00a0October\u00a02026.",
            "licence": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
            "cite": None, "version": "1.49", "cite_date": "17 October 2026",
            # The Japanese Occurrence theory paperback, which includes this paper (owner, 2026-11-01).
            "amazon": "https://www.amazon.co.jp/dp/B0HNDTMTLN",
        }, {
            # The Simplified Chinese translation, its own record (10.5281/zenodo.23875999), published by the owner on
            # 2 November 2026 and added here the same day at his request. The PDF is the exact copy of the record's
            # manuscript in C:\SiHMath\papers (md5 e812d767189a2d44d28bb405d19fbf77, checked against Zenodo).
            "lang": "zh-Hans", "key": "zws-zh-hans", "dir": "zh-hans",
            "pdf_src": Path(r"C:\SiHMath\papers\Zero_Without_Stasis\zh-Hans\companion_paper_v1.49_zh-Hans_manuscript.pdf"),
            "pdf_name": "zero-without-stasis-zh-hans.pdf",
            "date": "2026-11-02",
            "date_line": "Working paper, version 1.49. Translation published 2\u00a0November\u00a02026.",
            "licence": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
            "cite": None, "version": "1.49", "cite_date": "2 November 2026",
        }],
    },
    {
        "id": "one-ring",
        "section": "science",
        "kind": "Working paper",
        "path": "papers/one-ring-to-host-it-all/",
        # The English title has no ". " or " : ", so only the translations' titles split, as on their PDFs' title pages.
        "split_title": True,
        # The second line added on 11 November 2026 with the companion's page.
        "note_html": 'Motivated by <a href="/papers/occurrence-theory/"><i>Something is happening: Occurrence '
                     'Theory</i></a>. The Zenodo record also holds the archive: the LaTeX source and figures, '
                     'and the verification code (MIT licence).'
                     '<br>Its companions are <a href="/papers/return-of-the-ring/"><i>Return of the Ring</i></a> '
                     'and <a href="/papers/the-anchored-ring/"><i>The Anchored Ring</i></a>.',
        "note_swaps": {
            ("ja", "zh-Hans"): (
                "The Zenodo record also holds the archive: ",
                'The <a href="{english_doi}">English edition\'s Zenodo record</a> holds the archive: '),
        },
        "editions": [{
            "lang": "en", "key": "one-ring", "dir": "",
            "pdf_src": Path(r"C:\SiHMath\output\One_Ring_to_Host_It_All_v1.32.pdf"),
            "pdf_name": "one-ring-to-host-it-all.pdf",
            "date": "2026-10-29",
            "date_line": "Working paper, version 1.32, 29\u00a0October\u00a02026.",
            "licence": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
            "cite": "Bartlett C. One Ring to Host It All: Fixed-Capacity Circular Realizations of Finite Functional "
                    "Trajectories. Version 1.32. Zenodo, 29 October 2026.",
        }] + [
            # The Japanese and Simplified Chinese translations, each its own record (10.5281/zenodo.23874751 and
            # 10.5281/zenodo.23876142), published by the owner on 2 November 2026 and added here the same day at his
            # request. The PDFs are the exact copies of the records' files in C:\SiHMath\papers (md5 checked against
            # Zenodo).
            {
                "lang": lang, "key": "one-ring-" + sub, "dir": sub,
                "pdf_src": Path(r"C:\SiHMath\papers\One_Ring_to_Host_It_All") / lang / f"One_Ring_to_Host_It_All_v1.32_{lang}.pdf",
                "pdf_name": "one-ring-to-host-it-all-" + sub + ".pdf",
                "date": "2026-11-02",
                "date_line": "Working paper, version 1.32. Translation published 2\u00a0November\u00a02026.",
                "licence": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
                "cite": None, "version": "1.32", "cite_date": "2 November 2026",
            }
            for lang, sub in (("ja", "ja"), ("zh-Hans", "zh-hans"))
        ],
    },
    # Published on Zenodo by the owner on 11 November 2026 (10.5281/zenodo.24121981) and added here the same day at
    # his request. Version 1.01 replaced the record's files on 12 November 2026; the PDF is the record's own file
    # (md5 38ce8adb9c765b1ef0a1c03830ad1580, checked against Zenodo).
    {
        "id": "return-of-the-ring",
        "section": "science",
        "kind": "Working paper",
        "path": "papers/return-of-the-ring/",
        # As for One Ring: the English title has no " : ", so only the translations' titles split.
        "split_title": True,
        "note_html": 'Companion to <a href="/papers/one-ring-to-host-it-all/"><i>One Ring to Host It All</i></a>. '
                     'The Zenodo record also holds the archive: the LaTeX source, the checking programs with their '
                     'recorded outputs, and a Lean 4 project for the first theorem (code under the MIT licence); '
                     'the Lean proof is also on <a href="https://github.com/BartlettCJ/return-of-the-ring-lean">GitHub</a>.'
                     '<br>The third paper of the series is '
                     '<a href="/papers/the-anchored-ring/"><i>The Anchored Ring</i></a>.',
        "note_swaps": {
            ("ja", "zh-Hans"): (
                "The Zenodo record also holds the archive: ",
                'The <a href="{english_doi}">English edition\'s Zenodo record</a> holds the archive: '),
        },
        "editions": [{
            "lang": "en", "key": "return-of-the-ring", "dir": "",
            "pdf_src": Path(r"C:\SiHMath\output\Return_of_the_Ring_v1.01.pdf"),
            "pdf_name": "return-of-the-ring.pdf",
            "date": "2026-11-11",
            "date_line": "Working paper, version 1.01, 11\u00a0November\u00a02026.",
            "licence": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
            "cite": "Bartlett C. Return of the Ring: Whole-Number Certificates for Every Endpoint Total. "
                    "Version 1.01. Zenodo, 11 November 2026.",
        }] + [
            # The Japanese and Simplified Chinese translations, each its own record (10.5281/zenodo.24195709 and
            # 10.5281/zenodo.24195717), published by the owner on 13 November 2026 and added here the same day at his
            # request. The PDFs are the records' own files (md5 70fecb4df0699e1a971b85aa4313c49b and
            # cfca2a82bece121c55f891b3f9f80983, as uploaded and checked by Zenodo).
            {
                "lang": lang, "key": "return-of-the-ring-" + sub, "dir": sub,
                "pdf_src": Path(r"C:\SiHMath\output") / f"Return_of_the_Ring_v1.01_{lang}.pdf",
                "pdf_name": "return-of-the-ring-" + sub + ".pdf",
                "date": "2026-11-13",
                "date_line": "Working paper, version 1.01. Translation published 13\u00a0November\u00a02026.",
                "licence": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
                "cite": None, "version": "1.01", "cite_date": "13 November 2026",
            }
            for lang, sub in (("ja", "ja"), ("zh-Hans", "zh-hans"))
        ],
    },
    # Published on Zenodo by the owner on 3 December 2026 (10.5281/zenodo.24731159) and added here the same day at
    # his request. The PDF is the record's own file: first md5 21ebb462c32fbc5371e0bb27a23a680a; replaced the same
    # day, at his request, by the edition with figures, md5 74daa65fa9ee8a20569137f4b5560468 (same name and DOI).
    {
        "id": "the-anchored-ring",
        "section": "science",
        "kind": "Working paper",
        "path": "papers/the-anchored-ring/",
        "split_title": True,
        "note_html": 'Third paper of the series, after <a href="/papers/one-ring-to-host-it-all/"><i>One Ring to '
                     'Host It All</i></a> and <a href="/papers/return-of-the-ring/"><i>Return of the Ring</i></a>. '
                     'The Zenodo record also holds the archive: the LaTeX source, the checking programs with their '
                     'recorded outputs, and a Lean 4 project for Proposition 24.1 and the least supply of '
                     'Theorem 1.4 (code under the MIT licence); the Lean proofs are also on '
                     '<a href="https://github.com/BartlettCJ/anchored-ring-lean-repository">GitHub</a>.',
        "editions": [{
            "lang": "en", "key": "the-anchored-ring", "dir": "",
            "pdf_src": Path(r"C:\SiHMath\output\The_Anchored_Ring_v1.0.pdf"),
            "pdf_name": "the-anchored-ring.pdf",
            "date": "2026-12-03",
            "date_line": "Working paper, version 1.0, 3\u00a0December\u00a02026.",
            "licence": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
            "cite": "Bartlett C. The Anchored Ring: Least Supplies, Best Hosts and Random Arrangements. "
                    "Version 1.0. Zenodo, 3 December 2026.",
        }] + [
            # The Japanese and Simplified Chinese translations, each its own record (10.5281/zenodo.24784868 and
            # 10.5281/zenodo.24785196, dated 3 December 2026), published by the owner and added here at his request.
            # Each record also holds the English archive, unchanged. The PDFs are the records' own files
            # (md5 d6514cff7a6443c1f7bf87d411b62558 and 6b9f78a46880ea411f114901b850827c, checked against Zenodo).
            {
                "lang": lang, "key": "the-anchored-ring-" + sub, "dir": sub,
                "pdf_src": Path(r"C:\SiHMath\output") / f"The_Anchored_Ring_v1.0_{lang}.pdf",
                "pdf_name": "the-anchored-ring-" + sub + ".pdf",
                "date": "2026-12-03",
                "date_line": "Working paper, version 1.0. Translation published 3\u00a0December\u00a02026.",
                "licence": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
                "cite": None, "version": "1.0", "cite_date": "3 December 2026",
            }
            for lang, sub in (("ja", "ja"), ("zh-Hans", "zh-hans"))
        ],
    },
    # Published on Zenodo by the owner on 15 December 2026 (10.5281/zenodo.25148563 and 10.5281/zenodo.25148860,
    # version 1.029, with the Lean repositories made public) and added here the same day at his request. The PDFs are
    # the records' own files (md5 929e6649437f3072e808559e31ffdbe6 and c7cf2ce9505999fb0634b475e3a24f01, checked
    # against Zenodo).
    {
        "id": "delayed-information",
        "section": "science",
        "kind": "Working paper",
        "path": "papers/delayed-information/",
        "split_title": True,
        "note_html": 'Arising from ideas in <a href="/papers/occurrence-theory/"><i>Something is happening: '
                     'Occurrence Theory</i></a>. The Zenodo record also holds the archive: the LaTeX source and figure '
                     'program, the programs that check the finite examples with their recorded outputs, and a Lean 4 '
                     'project that proves every numbered result (code under the MIT licence); the Lean proofs are '
                     'also on <a href="https://github.com/BartlettCJ/delayed-information-lean">GitHub</a>.'
                     '<br>Its companion is <a href="/papers/the-price-of-repair/"><i>The Price of Repair</i></a>.',
        "editions": [{
            "lang": "en", "key": "delayed-information", "dir": "",
            "pdf_src": Path(r"C:\SiHMath\output\Delayed_Information_v1.029.pdf"),
            "pdf_name": "delayed-information.pdf",
            "date": "2026-12-15",
            "date_line": "Working paper, version 1.029, 15\u00a0December\u00a02026.",
            "licence": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
            "cite": "Bartlett C. Delayed Information and the Landauer Cost of Erasure: Reversible Clearing, Finite "
                    "Storage and the Value of Joint Encoding. Version 1.029. Zenodo, 15 December 2026.",
        }] + [
            # The Japanese and Simplified Chinese translations, each its own record (10.5281/zenodo.25208896 and
            # 10.5281/zenodo.25208937), published by the owner on 15 December 2026 and added here the same day at his
            # request. Each record also holds the English archive, unchanged. The PDFs are the records' own files
            # (md5 d4d961586de9f80e0adaf241b4598cfe and fac88942e5c62f20018945f60dbcad75, checked against Zenodo).
            {
                "lang": lang, "key": "delayed-information-" + sub, "dir": sub,
                "pdf_src": Path(r"C:\SiHMath\output") / f"Delayed_Information_v1.029_{lang}.pdf",
                "pdf_name": "delayed-information-" + sub + ".pdf",
                "date": "2026-12-15",
                "date_line": "Working paper, version 1.029. Translation published 15\u00a0December\u00a02026.",
                "licence": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
                "cite": None, "version": "1.029", "cite_date": "15 December 2026",
            }
            for lang, sub in (("ja", "ja"), ("zh-Hans", "zh-hans"))
        ],
    },
    {
        "id": "the-price-of-repair",
        "section": "science",
        "kind": "Working paper",
        "path": "papers/the-price-of-repair/",
        "split_title": True,
        "note_html": 'Arising from ideas in <a href="/papers/occurrence-theory/"><i>Something is happening: '
                     'Occurrence Theory</i></a>. The Zenodo record also holds the archive: the LaTeX source, the '
                     'program that checks the paper\'s numbers with its recorded output, and a Lean 4 project that '
                     'proves 18 of its 21 numbered results (code under the MIT licence); the Lean proofs are also on '
                     '<a href="https://github.com/BartlettCJ/price-of-repair-lean">GitHub</a>.'
                     '<br>Its companion is <a href="/papers/delayed-information/"><i>Delayed Information and the '
                     'Landauer Cost of Erasure</i></a>.',
        "editions": [{
            "lang": "en", "key": "the-price-of-repair", "dir": "",
            "pdf_src": Path(r"C:\SiHMath\output\The_Price_of_Repair_v1.029.pdf"),
            "pdf_name": "the-price-of-repair.pdf",
            "date": "2026-12-15",
            "date_line": "Working paper, version 1.029, 15\u00a0December\u00a02026.",
            "licence": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
            "cite": "Bartlett C. The Price of Repair: Exact Capacity of Reversible Memories under Repeated Faults. "
                    "Version 1.029. Zenodo, 15 December 2026.",
        }] + [
            # The Japanese and Simplified Chinese translations, each its own record (10.5281/zenodo.25209015 and
            # 10.5281/zenodo.25209109), published by the owner on 15 December 2026 and added here the same day at his
            # request. Each record also holds the English archive, unchanged. The PDFs are the records' own files
            # (md5 3755ae3f72a089e3a31d023b4d129d5a and 11fdb04908a775c3c4117891ebd5f098, checked against Zenodo).
            {
                "lang": lang, "key": "the-price-of-repair-" + sub, "dir": sub,
                "pdf_src": Path(r"C:\SiHMath\output") / f"The_Price_of_Repair_v1.029_{lang}.pdf",
                "pdf_name": "the-price-of-repair-" + sub + ".pdf",
                "date": "2026-12-15",
                "date_line": "Working paper, version 1.029. Translation published 15\u00a0December\u00a02026.",
                "licence": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
                "cite": None, "version": "1.029", "cite_date": "15 December 2026",
            }
            for lang, sub in (("ja", "ja"), ("zh-Hans", "zh-hans"))
        ],
    },
    # Published on Zenodo by the owner on 30 December 2026 (10.5281/zenodo.25757900, version 1.039, with the Lean
    # repository made public) and added here the same day at his request. The PDF is the record's own file
    # (md5 364f898d3f205ccfc3b4bb61960b467d, checked against Zenodo).
    {
        "id": "rare-histories",
        "section": "science",
        "kind": "Working paper",
        "path": "papers/rare-histories/",
        "split_title": True,
        "note_html": 'Arising from ideas in <a href="/papers/occurrence-theory/"><i>Something is happening: '
                     'Occurrence Theory</i></a>. The Zenodo record also holds the archive: the LaTeX source, the three '
                     'programs that check its finite examples with their recorded outputs, and a Lean 4 project that '
                     'proves every numbered result (code under the MIT licence); the Lean proofs are also on '
                     '<a href="https://github.com/BartlettCJ/rare-histories-lean">GitHub</a>.'
                     '<br>It cites the Ring papers: <a href="/papers/one-ring-to-host-it-all/"><i>One Ring to Host It '
                     'All</i></a>, <a href="/papers/return-of-the-ring/"><i>Return of the Ring</i></a> and '
                     '<a href="/papers/the-anchored-ring/"><i>The Anchored Ring</i></a>.',
        "editions": [{
            "lang": "en", "key": "rare-histories", "dir": "",
            "pdf_src": Path(r"C:\SiHMath\output\Rare_Histories_v1.039.pdf"),
            "pdf_name": "rare-histories.pdf",
            "date": "2026-12-30",
            "date_line": "Working paper, version 1.039, 30\u00a0December\u00a02026.",
            "licence": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
            "cite": "Bartlett C. Can a Fixed Future Look Like Chance? Rare Histories and the Price of Memory on a "
                    "Finite Cycle. Version 1.039. Zenodo, 30 December 2026.",
        }] + [
            # The Japanese and Simplified Chinese translations, each its own record (10.5281/zenodo.25794813 and
            # 10.5281/zenodo.25794874), published by the owner on 30 December 2026 and added here the same day at his
            # request. Each record also holds the English archive, unchanged. The PDFs are the records' own files
            # (md5 56e0bba108331ebbff02b89487a3cd6a and 245c0ee2f883a8fad985af5bc80c3849, checked against Zenodo).
            {
                "lang": lang, "key": "rare-histories-" + sub, "dir": sub,
                "pdf_src": Path(r"C:\SiHMath\output") / f"Rare_Histories_v1.039_{lang}.pdf",
                "pdf_name": "rare-histories-" + sub + ".pdf",
                "date": "2026-12-30",
                "date_line": "Working paper, version 1.039. Translation published 30\u00a0December\u00a02026.",
                "licence": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
                "cite": None, "version": "1.039", "cite_date": "30 December 2026",
            }
            for lang, sub in (("ja", "ja"), ("zh-Hans", "zh-hans"))
        ],
    },
]

# Works in order of importance, which sets the order of cards on the home page and on every section page (owner,
# 2026-10-19: "My top 4 important works are probably SiH, Prom1, Data in motion, ZWS, Courtly love and then the rest").
# Courtly Love is a book, listed after the works on its section page. A new work goes in this list, at his say.
IMPORTANCE = ["occurrence-theory", "prom1", "data-in-motion", "zero-without-stasis", "one-ring", "return-of-the-ring",
              "the-anchored-ring", "delayed-information", "the-price-of-repair",
              "rare-histories"]

# Order of the cards under "Recent work" on the home page (owner, 2026-10-09: PROM1 first; 2026-10-14: the two papers
# published that day first; 2026-10-19: by importance, as above).
RECENT_ORDER = IMPORTANCE

# Books: listed on their section page only (no PDF hosted here; the books are on sale).
BOOKS = [
    {
        "section": "other",
        "title": "Courtly Love: Lancelot of the Lake – The Tale of the Cart",
        # HTML allowed here (it is written by hand, not taken from a record).
        "summary_html": (
            "The first complete English translation of Gaston Paris's 1883 article on Lancelot and the "
            'Tale of the Cart (<cite>Romania</cite> 12, <span class="nowrap">459–534</span>), the article '
            "in which the expression <i lang=\"fr\">amour courtois</i> gained its currency. Translated and "
            "edited by C.J. Bartlett, with all 185 of Paris's notes and, in the paperback, the original "
            "French on facing pages."
        ),
        # Paperbacks only (owner, 2026-10-09). The first six were checked on Amazon.com that day by ISBN. The last three
        # were added 2026-12-16 at his request, with titles and ISBNs from C:\Courtly Love\translations (AMAZON_IDS.md
        # and the KDP sheets): Portuguese and French on sale since October, Polish published by him on 7 December.
        "editions": [
            ("en", "Courtly Love: Lancelot of the Lake – The Tale of the Cart", "979-8-1748-3268-8"),
            ("ja", "宮廷風恋愛: 湖のランスロ 荷車の物語", "979-8-1752-8571-1"),
            ("es", "Amor cortés: Lanzarote del Lago – El cuento de la carreta", "979-8-1768-1106-3"),
            ("ca", "Amor cortès: Lancelot del Llac – El conte de la carreta", "979-8-1768-0995-4"),
            ("de", "Höfische Liebe: Lancelot vom See – Die Erzählung vom Karren", "979-8-1786-1175-3"),
            ("it", "Amore cortese: Lancillotto del Lago – Il racconto della carretta", "979-8-1786-1789-2"),
            ("pt", "Amor cortês: Lancelote do Lago – O conto da carreta", "979-8-1613-8788-7"),
            ("fr", "L’Amour courtois\u00a0: Lancelot du Lac – Le Conte de la charrette", "979-8-1613-8122-9"),
            ("pl", "Miłość dworna: Lancelot z Jeziora – Opowieść o wózku", "979-8-1496-9426-6"),
        ],
    },
]

# Software: each project gets a page of its own and a card on its section page, after the books. The text is written
# by hand (HTML allowed), as there is no record to take it from. SiporaPDF added 2026-12-12 for its first public
# release; the downloads are on the project's GitHub Releases page, never hosted here.
SIPORAPDF_REPO = "https://github.com/BartlettCJ/SiporaPDF"
# The release the Download button fetches. The installer's file name carries the version, so update this with each
# release; the file must be attached to that release on GitHub.
SIPORAPDF_VERSION = "v1.053"
SIPORAPDF_INSTALLER = (f"{SIPORAPDF_REPO}/releases/download/{SIPORAPDF_VERSION}/"
                       f"SiporaPDF-{SIPORAPDF_VERSION}-64-install.exe")
SOFTWARE = [
    {
        "id": "siporapdf",
        "section": "other",
        "kind": "Software",
        "title": "SiporaPDF",
        "subtitle": "A high-performance fork of SumatraPDF",
        # A product page at the top level of the site (owner, 2026-12-12): papers are filed under papers/, a named
        # product gets its own short address.
        "path": "siporapdf/",
        "teaser": "A free document viewer for Windows, based on SumatraPDF and built for reading long and graphically "
                  "demanding documents: pages are rendered ahead of you, so turning the page is usually instant.",
        "description": "SiporaPDF is a free document viewer for 64-bit Windows, based on SumatraPDF and built for reading "
                       "long and graphically demanding documents. Download the installer for Windows.",
        # Static file in the page's folder (the About banner from the SiporaPDF repository, gfx/).
        "image": {"file": "siporapdf-banner.png", "width": 1248, "height": 480,
                  "alt": "SiporaPDF: a high-performance fork of SumatraPDF, with the Sipora flying squirrel"},
        # The opening paragraphs of the SiporaPDF read-me, in the owner's wording.
        "body_html": """
<p>SiporaPDF is a free document viewer for 64-bit Windows. It opens PDF, EPUB, Kindle (MOBI and AZW3), FictionBook,
comic book archives, DjVu, XPS, CHM and image files, and it is built for reading long and graphically demanding documents: pages are
rendered in advance ahead of you and cached for an extended period afterwards, so turning the page is usually instant,
and it keeps track of pages that went past before they were drawn.</p>
<p>SiporaPDF is a fork of <a href="https://www.sumatrapdfreader.org/">SumatraPDF</a>, based on the SumatraPDF 3.6.1
release and the fixes made since on its 3.6 maintenance branch. SiporaPDF adds key performance enhancements and brings
its libraries up to date, highlights are: <strong>vastly faster pre-caching of pages, enhanced 4K support, printers'
spread view, Kindle KF8, JPEG XL and RAR 5 support, security enhancements, no ads or telemetry.</strong> Forked originally for the
author's professional requirements, released as a non-commercial project to help anyone else working at speed with
large and complex publications.</p>
<p>SiporaPDF is named after the tropical island off the west coast of Sumatra and specifically the Sipora flying
squirrel which makes its home there clinging on to survival thanks to its speed and agility, as users of this app
likely do as well.</p>
""",
        "actions_html": (
            f'<a class="button" href="{SIPORAPDF_INSTALLER}" data-goatcounter-click="siporapdf-download" '
            'data-goatcounter-title="SiporaPDF: download the installer">Download for Windows</a> '
            f'<a class="button secondary" href="{SIPORAPDF_REPO}" data-goatcounter-click="siporapdf-github" '
            'data-goatcounter-title="SiporaPDF: GitHub">SiporaPDF on GitHub</a>'
        ),
        "note_html": (
            f'<p class="meta">Version {SIPORAPDF_VERSION[1:]}, for 64-bit Windows. The installer is not code-signed, so '
            'Windows may warn you the first time you run it: choose <em>More info</em>, then <em>Run anyway</em>.</p>'
        ),
    },
]

# Which Amazon store an "Amazon" button opens, from the time zone the visitor's browser reports (owner, 2026-11-01: "adjust
# the amazon link to the country people coming to our webpage are from"). No lookup, no cookie, nothing sent anywhere. Every
# store here lists both paperbacks under the same ASIN (the English one checked on all 14 stores, the Japanese on .com and
# .co.jp, 2026-11-01); other EU countries get Amazon.de, and anywhere else Amazon.com. Without JavaScript the button keeps
# the edition's own store.
AMAZON_STORES = {
    "co.jp": "Asia/Tokyo",
    "co.uk": "Europe/London Europe/Belfast Europe/Guernsey Europe/Jersey Europe/Isle_of_Man Europe/Gibraltar",
    "ie": "Europe/Dublin",
    "de": "Europe/Berlin Europe/Busingen Europe/Vienna Europe/Zurich Europe/Vaduz Europe/Prague Europe/Bratislava "
          "Europe/Budapest Europe/Ljubljana Europe/Zagreb Europe/Copenhagen Europe/Helsinki Europe/Mariehamn Europe/Oslo "
          "Europe/Tallinn Europe/Riga Europe/Vilnius Europe/Athens Europe/Sofia Europe/Bucharest Asia/Nicosia "
          "Europe/Nicosia Asia/Famagusta",
    "fr": "Europe/Paris Europe/Monaco Europe/Luxembourg",
    "com.be": "Europe/Brussels",
    "nl": "Europe/Amsterdam",
    "es": "Europe/Madrid Africa/Ceuta Atlantic/Canary Europe/Andorra Europe/Lisbon Atlantic/Madeira Atlantic/Azores",
    "it": "Europe/Rome Europe/Vatican Europe/San_Marino Europe/Malta",
    "pl": "Europe/Warsaw",
    "se": "Europe/Stockholm",
    "ca": "America/Toronto America/Montreal America/Vancouver America/Edmonton America/Winnipeg America/Halifax "
          "America/St_Johns America/Regina America/Moncton America/Glace_Bay America/Goose_Bay America/Whitehorse "
          "America/Dawson America/Dawson_Creek America/Fort_Nelson America/Creston America/Iqaluit America/Rankin_Inlet "
          "America/Resolute America/Cambridge_Bay America/Inuvik America/Yellowknife America/Swift_Current "
          "America/Atikokan America/Blanc-Sablon America/Nipigon America/Thunder_Bay America/Rainy_River "
          "America/Pangnirtung",
    "com.au": "Australia/Sydney Australia/Melbourne Australia/Brisbane Australia/Perth Australia/Adelaide "
              "Australia/Darwin Australia/Hobart Australia/Canberra Australia/ACT Australia/NSW Australia/Lord_Howe "
              "Australia/Broken_Hill Australia/Lindeman Australia/Eucla Australia/Currie Antarctica/Macquarie",
}
AMAZON_SCRIPT = (
    "<script>(function () { var z; try { z = Intl.DateTimeFormat().resolvedOptions().timeZone; } catch (e) { return; }"
    f" var s = {json.dumps({z: s for s, zones in AMAZON_STORES.items() for z in zones.split()}, separators=(',', ':'))}"
    "[z] || 'com'; document.querySelectorAll('a[data-asin]').forEach(function (a) {"
    " a.href = 'https://www.amazon.' + s + '/dp/' + a.getAttribute('data-asin'); }); })();</script>"
)

E = html.escape


def meta_for(key):
    rec = META[key]
    titles = [t for t in rec["titles"] if not t.get("titleType")]
    subtitle = next((t["title"] for t in rec["titles"] if t.get("titleType") == "Subtitle"), "")
    translated = next((t["title"] for t in rec["titles"] if t.get("titleType") == "TranslatedTitle"), "")
    abstract = next((d["description"] for d in rec["descriptions"] if d.get("descriptionType") == "Abstract"), "")
    return {
        "doi": rec["doi"],
        # ASCII hyphen in titles: easier to search for than the U+2010 hyphen in the records.
        "title": titles[0]["title"].replace("\u2010", "-"),
        "subtitle": subtitle.replace("\u2010", "-"),
        "translated": translated.replace("\u2010", "-"),
        "abstract": ABSTRACT_TEXT.get(key, abstract),
        "keywords": rec.get("subjects") or [],
    }


def shown_titles(work, m):
    """The title and subtitle as shown on the page and card (display only; the record's title stays in the tags)."""
    if work.get("split_title") and not m["subtitle"] and ". " in m["title"]:
        title, sub = m["title"].split(". ", 1)
        return title, sub
    if work.get("split_title") and not m["subtitle"] and " : " in m["title"]:
        # Chinese and Japanese records: Zenodo stores the full-width colon as " : ". Split at the last one, as the
        # English splits at its full stop, and show the colon full-width again.
        title, sub = m["title"].rsplit(" : ", 1)
        return title.replace(" : ", "："), sub
    if work.get("split_title") and not m["subtitle"] and "? " in m["title"]:
        # A title that asks a question splits after its question mark, which stays with the title (30 December 2026,
        # Rare Histories). Zenodo stores the Chinese full-width question mark as "?"; show it full-width again.
        title, sub = m["title"].split("? ", 1)
        return title + ("？" if any("\u3000" <= c <= "\u9fff" for c in title) else "?"), sub
    return m["title"], m["subtitle"]


def gene_italic(text):
    """Italicise the gene symbol PROM1 in a title, as the paper does."""
    return E(text).replace("PROM1", "<em>PROM1</em>")


def rel(depth):
    """The way up to the site's top folder. None is for the 404 page, which is served at whatever address was asked
    for, however deep, so its links start from the root of the site (2026-12-16: it lost its styling below the top)."""
    return "/" if depth is None else "../" * depth


def share_tags(title, description, canonical, has_image):
    """What X, LinkedIn, Facebook and the like show when a page is shared (Open Graph; X reads the same tags and needs
    only the card type of its own). Without them each site guesses. A page with a picture adds its own og:image."""
    if not canonical:
        return ""  # the 404 page
    name = title.removesuffix(f" | {SITE['name']}")
    tags = [("og:type", "website"), ("og:site_name", SITE["name"]), ("og:title", name),
            ("og:description", description), ("og:url", canonical)]
    out = "\n".join(f'<meta property="{p}" content="{E(v)}">' for p, v in tags if v)
    return out + f'\n<meta name="twitter:card" content="{"summary_large_image" if has_image else "summary"}">'


def page(title, body, depth, lang="en", head_extra="", description="", canonical=""):
    nav = "".join(f'<a href="{rel(depth)}{f}">{E(label)}</a>' for label, f in NAV)
    links = " · ".join(f'<a href="{u}" rel="me">{E(n)}</a>' for n, u in SITE["links"])
    canon = f'<link rel="canonical" href="{E(canonical)}">' if canonical else ""
    desc = f'<meta name="description" content="{E(description)}">' if description else ""
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
{desc}
{canon}
{share_tags(title, description, canonical, 'property="og:image"' in head_extra)}
<link rel="stylesheet" href="{rel(depth)}css/site.css">
{head_extra}
</head>
<body>
<a class="skip" href="#main" lang="en">Skip to content</a>
<header class="site" lang="en">
  <a class="brand" href="{rel(depth)}index.html">{E(SITE['name'])}</a>
  <nav aria-label="Sections">{nav}</nav>
</header>
<main id="main">
{body}
</main>
<footer class="site" lang="en">
  <p>{links}</p>
</footer>
{f'<script data-goatcounter="{GOATCOUNTER}" async src="https://gc.zgo.at/count.js"></script>' if GOATCOUNTER else ''}
</body>
</html>
"""


def edition_note(work, ed, field):
    """The work's note ("note" or "note_html") as it stands for this edition, with its record's own contents."""
    text = work[field]
    for langs, (old, new) in work.get("note_swaps", {}).items():
        if ed["lang"] in langs:
            if text.count(old) != 1:  # the note was reworded and its swap was not
                raise SystemExit(f"{work['id']} ({ed['lang']}): the note_swaps text is not in the note")
            english = "https://doi.org/" + meta_for(work["editions"][0]["key"])["doi"]
            text = text.replace(old, new.replace("{english_doi}", english))
    return text


def edition_url(work, ed):
    return SITE["url"] + "/" + work["path"] + (ed["dir"] + "/" if ed["dir"] else "")


def edition_cite(work, ed, m):
    if ed["cite"]:
        return ed["cite"]
    title = m["title"]
    if m["subtitle"]:
        sep = "：" if ed["lang"] in ("ja", "zh-Hans", "zh-Hant") else ": "
        title = f"{title}{sep}{m['subtitle'][0].lower() + m['subtitle'][1:] if ed['lang'] == 'en' else m['subtitle']}"
    if ed["lang"] in ("ja", "zh-Hans", "zh-Hant"):
        # Zenodo stores the full-width colon as " : "; show it full-width again, as shown_titles does (2026-12-15).
        title = title.replace(" : ", "：")
        # ... and the full-width question mark, stored as "? " (30 December 2026, the Chinese Rare Histories).
        title = title.replace("? ", "？")
    # PROM1's editions give no version or date of their own; later works do (2026-10-15).
    return f"Bartlett C. {title}. Version {ed.get('version', '1.90')}. Zenodo, {ed.get('cite_date', '21 September 2026')}."


def build_edition_page(work, ed):
    m = meta_for(ed["key"])
    out_dir = ROOT / work["path"] / ed["dir"] if ed["dir"] else ROOT / work["path"]
    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ed["pdf_src"], out_dir / ed["pdf_name"])
    depth = work["path"].count("/") + (1 if ed["dir"] else 0)
    url = edition_url(work, ed)
    pdf_url = url + ed["pdf_name"]
    y, mo, d = ed["date"].split("-")

    tags = [
        ("citation_title", m["title"]),
        ("citation_author", "Bartlett, Chris"),
        ("citation_publication_date", f"{y}/{mo}/{d}"),
        ("citation_pdf_url", pdf_url),
        ("citation_abstract_html_url", url),
        ("citation_doi", m["doi"]),
        ("citation_language", ed["lang"]),
    ] + [("citation_keywords", k.replace("\u2010", "-")) for k in m["keywords"]]
    head = "\n".join(f'<meta name="{n}" content="{E(v)}">' for n, v in tags)

    # Language alternates: every edition of this work points at every other.
    if len(work["editions"]) > 1:
        head += "\n" + "\n".join(
            f'<link rel="alternate" hreflang="{o["lang"]}" href="{E(edition_url(work, o))}">'
            for o in work["editions"]
        )
        head += f'\n<link rel="alternate" hreflang="x-default" href="{E(edition_url(work, work["editions"][0]))}">'

    ld = {
        "@context": "https://schema.org",
        "@type": "ScholarlyArticle",
        "name": m["title"],
        "headline": m["title"],
        "inLanguage": ed["lang"],
        "datePublished": ed["date"],
        "author": {"@type": "Person", "name": "Chris Bartlett",
                   "sameAs": [u for _n, u in SITE["links"]]},
        "identifier": "https://doi.org/" + m["doi"],
        "sameAs": "https://doi.org/" + m["doi"],
        "url": url,
        "encoding": {"@type": "MediaObject", "contentUrl": pdf_url, "encodingFormat": "application/pdf"},
        "license": ed["licence"][1],
    }
    if m["subtitle"]:
        ld["alternativeHeadline"] = m["subtitle"]
    if ed["lang"] != "en" and len(work["editions"]) > 1:
        ld["translationOfWork"] = {"@type": "ScholarlyArticle", "url": edition_url(work, work["editions"][0])}
    head += f'\n<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'

    others = ""
    if len(work["editions"]) > 1:
        items = "".join(
            f'<li{" aria-current=\"page\"" if o is ed else ""}><a href="{rel(depth)}{work["path"]}{o["dir"] + "/" if o["dir"] else ""}" '
            f'lang="{o["lang"]}">{E(LANG_NAMES[o["lang"]])}</a></li>'
            for o in work["editions"]
        )
        others = f'<section class="editions" lang="en"><h2>Read in</h2><ul class="langs">{items}</ul></section>'

    eng_title = ""
    translated = m["translated"]
    if ed["lang"] != "en" and not translated and len(work["editions"]) > 1:
        # A record without a translated title (Occurrence theory's translations): use the English record's title.
        translated = meta_for(work["editions"][0]["key"])["title"]
    if ed["lang"] != "en" and translated:
        eng_title = f'<p class="engtitle" lang="en">English title: {gene_italic(translated)}</p>'
    note = f'<p class="note" lang="en">{E(edition_note(work, ed, "note"))}</p>' if work.get("note") else ""
    if work.get("note_html"):  # written by hand, so HTML is allowed (2026-10-14)
        note_html = edition_note(work, ed, "note_html")
        if ed["lang"] != "en":
            # A link to another work opens that work's edition in this page's language, where there is one (owner,
            # 2026-10-30: the Japanese Occurrence theory page's companion link should open the Japanese companion).
            for other in WORKS:
                same = next((o for o in other["editions"] if o["lang"] == ed["lang"] and o["dir"]), None)
                if other is not work and same:
                    note_html = note_html.replace(f'href="/{other["path"]}"', f'href="/{other["path"]}{same["dir"]}/"')
        note = f'<p class="note" lang="en">{note_html}</p>'
    # An abstract's line breaks are its paragraphs (2026-10-14: the occurrence-theory record has five).
    abstract_html = "\n".join(f'<p class="abstract">{E(p)}</p>' for p in m["abstract"].split("\n") if p.strip())
    if ed["key"] in ABSTRACT_HTML:
        abstract_html = ABSTRACT_HTML[ed["key"]].replace("<p>", '<p class="abstract">').replace("</p><p", "</p>\n<p")
    figure_html = ""
    if ed.get("figure"):
        fig = ed["figure"]
        shutil.copyfile(fig["src"], out_dir / fig["name"])
        with Image.open(fig["src"]) as im:
            fw, fh = im.size
            # A web-sized copy is what the page shows, linking to the full-size PNG (owner, 2026-12-01: the
            # 5400-pixel, 2.8 MB original was the only image on the page, and Google Images had none of the site's
            # pictures). A light page and a normal-sized image are easier for image search to take up.
            web_name = Path(fig["name"]).stem + f"-{WEB_FIGURE_WIDTH}.jpg"
            ww, wh = WEB_FIGURE_WIDTH, round(fh * WEB_FIGURE_WIDTH / fw)
            web_path = out_dir / web_name
            if not web_path.exists() or web_path.stat().st_mtime < Path(fig["src"]).stat().st_mtime:
                im.convert("RGB").resize((ww, wh), Image.LANCZOS).save(
                    web_path, quality=88, optimize=True, progressive=True)
        # The description file: a three-line head (title, a note for screen-reader users, version and
        # licence), then a one-paragraph summary, then the panel-by-panel description.
        paras = [p.strip() for p in fig["desc"].read_text(encoding="utf-8-sig").replace("\r\n", "\n").split("\n\n")
                 if p.strip()]
        fig_title, summary, details = paras[0].split("\n")[0].strip(), " ".join(paras[1].split()), paras[2:]
        fig_url = url + fig["name"]
        figure_html = f"""
<figure class="paper-figure">
<a href="{E(fig['name'])}"><img src="{E(web_name)}" width="{ww}" height="{wh}" decoding="async" alt="{E(summary)}"></a>
<figcaption><strong>{gene_italic(fig_title)}</strong></figcaption>
</figure>
<details class="figure-description"><summary lang="en">Description of the figure</summary>
{"".join(f"<p>{gene_italic(' '.join(p.split()))}</p>" for p in [summary] + details)}
</details>
<p class="figure-download" lang="en"><a href="{E(fig['name'])}" download data-goatcounter-click="figure-{work['id']}-{ed['lang']}">Download the figure</a> (PNG, {fw}&#8239;×&#8239;{fh} pixels, {E(ed['licence'][0])})</p>"""
        ld["image"] = {"@type": "ImageObject", "contentUrl": fig_url, "url": fig_url, "name": fig_title,
                       "caption": summary, "width": fw, "height": fh, "encodingFormat": "image/png",
                       "inLanguage": ed["lang"], "license": ed["licence"][1], "thumbnailUrl": url + web_name,
                       # Google's image licence fields beyond "license" (owner, 2026-12-05: Search Console listed
                       # "4 non-critical issues" on the figure). The page itself states the licence and offers
                       # the download, so it is the page that explains how to use the image.
                       "creator": {"@type": "Person", "name": SITE["name"]}, "creditText": SITE["name"],
                       "copyrightNotice": f"© {ed['date'][:4]} {SITE['name']}", "acquireLicensePage": url}
        head = head.replace('<script type="application/ld+json">', f'<meta property="og:image" content="{E(fig_url)}">\n'
                            f'<meta property="og:image:alt" content="{E(fig_title)}">\n<script type="application/ld+json">', 1)
        head = head.rsplit('<script type="application/ld+json">', 1)[0] + \
            f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
        FIGURES[url] = (fig_url, fig_title, summary, url + web_name)
    cite = edition_cite(work, ed, m)
    shown_title, shown_sub = shown_titles(work, m)
    doi_link = f'<a href="https://doi.org/{m["doi"]}">https://doi.org/{m["doi"]}</a>'
    philarchive = (f'<a class="button secondary" href="{E(ed["philarchive"])}" data-goatcounter-click="philarchive-'
                   f'{work["id"]}-{ed["lang"]}" data-goatcounter-title="PhilArchive: {E(m["title"])} ({ed["lang"]})">'
                   f'PhilArchive</a> ') if ed.get("philarchive") else ""
    amazon = (f' <a class="button secondary" href="{E(ed["amazon"])}" data-asin="{E(ed["amazon"].rsplit("/dp/", 1)[1])}"'
              f' data-goatcounter-click="amazon-{work["id"]}-'
              f'{ed["lang"]}" data-goatcounter-title="Amazon: {E(m["title"])} ({ed["lang"]})">Amazon</a>') \
        if ed.get("amazon") else ""
    # Two columns on wide screens: the text on the left, the buttons, licence and languages on the
    # right. On a phone the right column comes first, so the buttons are at the top. Their order: PhilArchive (where
    # there is one), Zenodo, then "Read the PDF" (owner, 2026-10-31), then Amazon where there is a paperback (2026-11-01).
    body = f"""<article class="paper">
<header class="paper-head">
<p class="kind" lang="en">{E(work['kind'])}</p>
<h1>{gene_italic(shown_title)}</h1>
{f'<p class="subtitle">{gene_italic(shown_sub)}</p>' if shown_sub else ''}
{eng_title}
<p class="byline" lang="en">Chris Bartlett · <a href="https://orcid.org/{SITE['orcid']}">ORCID {SITE['orcid']}</a></p>
<p class="dateline" lang="en">{ed.get('date_line_html') or E(ed['date_line'])}</p>
</header>
<div class="paper-body">
<div class="paper-main">
{note}
<h2 lang="en">Abstract</h2>
{abstract_html}{figure_html}
<h2 lang="en">How to cite</h2>
<p class="cite">{gene_italic(cite)} {doi_link}</p>
</div>
<aside class="paper-side" lang="en">
<p class="actions">{philarchive}<a class="button secondary" href="https://doi.org/{m['doi']}" data-goatcounter-click="zenodo-{work['id']}-{ed['lang']}" data-goatcounter-title="Zenodo: {E(m['title'])} ({ed['lang']})">Zenodo</a> <a class="button" href="{E(ed['pdf_name'])}" data-goatcounter-click="pdf-{work['id']}-{ed['lang']}" data-goatcounter-title="PDF: {E(m['title'])} ({ed['lang']})">Read the PDF</a>{amazon}</p>
<p class="licence">Licence: <a href="{ed['licence'][1]}">{E(ed['licence'][0])}</a></p>
{others}
</aside>
</div>
</article>{AMAZON_SCRIPT if amazon else ''}"""
    title = f"{m['title']} | {SITE['name']}"
    (out_dir / "index.html").write_text(
        page(title, body, depth, lang=ed["lang"], head_extra=head,
             description=" ".join(m["abstract"].split())[:300], canonical=url),
        encoding="utf-8",
    )
    return url


def work_card(work, depth=0):
    en = work["editions"][0]
    m = meta_for(en["key"])
    teaser = work.get("teaser") or m["abstract"].split(". ")[0].rstrip(".") + "."
    shown_title, shown_sub = shown_titles(work, m)
    langs = ""
    if len(work["editions"]) > 1:
        langs = '<p class="langs-inline">Also in ' + ", ".join(
            f'<a href="{rel(depth)}{work["path"]}{o["dir"]}/" lang="{o["lang"]}">{E(LANG_NAMES[o["lang"]])}</a>'
            for o in work["editions"][1:]
        ) + "</p>"
    return f"""<article class="card">
<p class="kind">{E(work['kind'])}</p>
<h3><a href="{rel(depth)}{work['path']}">{gene_italic(shown_title)}</a></h3>
{f'<p class="subtitle">{gene_italic(shown_sub)}</p>' if shown_sub else ''}
<p class="dateline">{en.get('date_line_html') or E(en['date_line'])}</p>
<p>{E(teaser)}</p>
{langs}
</article>"""


def book_card(book):
    rows = []
    for lang, title, isbn in book["editions"]:
        rows.append(
            f'<li><span lang="{lang}">{E(title)}</span> <span class="meta">({E(LANG_NAMES[lang])}: '
            f'paperback, ISBN <a class="nowrap" href="https://www.amazon.com/s?k={isbn.replace("-", "")}">'
            f"{isbn}</a>)</span></li>"
        )
    return f"""<article class="card">
<p class="kind">Book</p>
<h3>{E(book['title'])}</h3>
<p>{book['summary_html']}</p>
<ul class="books">{''.join(rows)}</ul>
<p class="meta">On sale on every Amazon store.</p>
</article>"""


def build_software_page(sw):
    """A software project's page, in one column: its banner, a short introduction and the download buttons."""
    out_dir = ROOT / sw["path"]
    out_dir.mkdir(parents=True, exist_ok=True)
    depth = sw["path"].count("/")
    url = SITE["url"] + "/" + sw["path"]
    img = sw["image"]
    body = f"""<article class="paper">
<header class="paper-head">
<p class="kind">{E(sw['kind'])}</p>
<h1>{E(sw['title'])}</h1>
<p class="subtitle">{E(sw['subtitle'])}</p>
</header>
<figure class="paper-figure">
<img src="{E(img['file'])}" width="{img['width']}" height="{img['height']}" decoding="async" alt="{E(img['alt'])}">
</figure>
{sw['body_html']}
<p class="actions">{sw['actions_html']}</p>
{sw['note_html']}
</article>"""
    (out_dir / "index.html").write_text(
        page(f"{sw['title']} | {SITE['name']}", body, depth, description=sw["description"], canonical=url,
             head_extra=f'<meta property="og:image" content="{E(url + img["file"])}">\n'
                        f'<meta property="og:image:alt" content="{E(img["alt"])}">'),
        encoding="utf-8",
    )
    return url


def software_card(sw, depth=0):
    return f"""<article class="card">
<p class="kind">{E(sw['kind'])}</p>
<h3><a href="{rel(depth)}{sw['path']}">{E(sw['title'])}</a></h3>
<p>{E(sw['teaser'])}</p>
</article>"""


def build():
    built = []
    for work in WORKS:
        for ed in work["editions"]:
            built.append(build_edition_page(work, ed))
    for sw in SOFTWARE:
        built.append(build_software_page(sw))

    for sid, label, fname, blurb in SECTIONS:
        cards = [work_card(w) for w in sorted((w for w in WORKS if w["section"] == sid),
                                              key=lambda w: IMPORTANCE.index(w["id"]))]
        cards += [book_card(b) for b in BOOKS if b["section"] == sid]
        cards += [software_card(s) for s in SOFTWARE if s["section"] == sid]
        extra = f'<p class="lede">{SECTION_EXTRA[sid]}</p>\n' if sid in SECTION_EXTRA else ""
        lede = f'<p class="lede">{E(blurb)}</p>\n' if blurb else ""
        body = (f'<h1>{E(label)}</h1>\n{lede}{extra}'
                f'<div class="cards">\n' + "\n".join(cards) + "\n</div>")
        (ROOT / fname).write_text(
            page(f"{SECTION_TITLES.get(sid, label)} | {SITE['name']}", body, 0, description=SECTION_SEARCH.get(sid, blurb),
                 canonical=f"{SITE['url']}/{fname}"),
            encoding="utf-8",
        )
        built.append(f"{SITE['url']}/{fname}")

    # Google Search Console ownership tag (owner, 2026-10-09). Home page only; keep it.
    google_tag = '<meta name="google-site-verification" content="ygZ8V8BO74A-b_LHlyHhZnahsXH_fZKxxJRDIE5_980">'
    person = {
        "@context": "https://schema.org", "@type": "Person", "name": "Chris Bartlett",
        "alternateName": "C.J. Bartlett", "url": SITE["url"] + "/",
        "sameAs": [u for _n, u in SITE["links"]],
    }
    by_id = {w["id"]: w for w in WORKS}
    latest = "\n".join(work_card(by_id[i]) for i in RECENT_ORDER)
    # The introduction, with a small ORCID box beside it on wide screens (owner, 2026-10-09).
    id_box = (
        f'<aside class="id-box"><p class="kind">ORCID</p>'
        f'<p><a href="https://orcid.org/{SITE["orcid"]}">{SITE["orcid"]}</a></p>'
        f'<p class="kind">Substack</p>'
        f'<p><a href="{SITE["substack"]}">ASI Hopeium</a></p></aside>'
    )
    body = (
        '<div class="intro-row">\n<section class="intro">' + "".join(f"<p>{E(p)}</p>" for p in INTRO)
        + (f'<p class="site-note">{E(HOME_NOTE)}</p>' if HOME_NOTE else "")
        + f"</section>\n{id_box}\n</div>\n"
        f'<section><h2>Recent work</h2>\n<div class="cards">\n{latest}\n</div>\n</section>'
    )
    (ROOT / "index.html").write_text(
        page(HOME_TITLE, body, 0,
             head_extra=google_tag + f'\n<script type="application/ld+json">{json.dumps(person, ensure_ascii=False)}</script>',
             description=HOME_DESCRIPTION,
             canonical=SITE["url"] + "/"),
        encoding="utf-8",
    )
    built.insert(0, SITE["url"] + "/")

    # Contact page: the owner's text, then the email button at the bottom right.
    button = ""
    if CONTACT:
        v = ",".join(str(ord(c) + 7) for c in CONTACT)
        button = (
            f'<p class="contact-button"><button type="button" class="button secondary reveal" data-v="{v}">'
            "Show my email address</button></p>\n"
            "<script>document.querySelectorAll('.reveal').forEach(function (b) {"
            "b.addEventListener('click', function () {"
            "var s = String.fromCharCode.apply(null, b.dataset.v.split(',').map(function (n) { return n - 7; }));"
            "var a = document.createElement('a'); a.href = 'mail' + 'to:' + s; a.textContent = s;"
            "b.replaceWith(a); a.focus(); });});</script>"
        )
    body = '<h1>Contact</h1>\n<section class="contact-text">' + "".join(f"<p>{E(p)}</p>" for p in CONTACT_TEXT) + "</section>\n" + button
    (ROOT / "contact.html").write_text(
        page(f"Contact | {SITE['name']}", body, 0, description=CONTACT_TEXT[0],
             canonical=f"{SITE['url']}/contact.html"),
        encoding="utf-8",
    )
    built.append(f"{SITE['url']}/contact.html")

    (ROOT / "404.html").write_text(
        page(f"Page not found | {SITE['name']}", '<h1>Page not found</h1><p><a href="/">Go to the home page</a>.</p>', None),
        encoding="utf-8",
    )
    # Image entries let search engines find each language's figure (owner, 2026-10-25).
    sitemap = "".join(
        f"<url><loc>{E(u)}</loc>"
        + (f"<image:image><image:loc>{E(FIGURES[u][3])}</image:loc></image:image>"
           f"<image:image><image:loc>{E(FIGURES[u][0])}</image:loc></image:image>" if u in FIGURES else "")
        + "</url>" for u in built)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        f'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">{sitemap}</urlset>\n',
        encoding="utf-8",
    )
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE['url']}/sitemap.xml\n", encoding="utf-8")
    check_no_plain_emails()
    print(f"built {len(built)} pages into {ROOT}")


def check_no_plain_emails():
    """Owner's rule (2026-10-09): no email address in plain text on any page. The PDFs may carry one."""
    import re
    pattern = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    hits = []
    for path in ROOT.rglob("*"):
        if path.suffix.lower() in (".html", ".xml", ".txt", ".css", ".js") and "_build" not in path.parts:
            for m in pattern.finditer(path.read_text(encoding="utf-8", errors="replace")):
                hits.append(f"{path.relative_to(ROOT)}: {m.group(0)}")
    if hits:
        raise SystemExit("Plain-text email address on the site, refusing to finish:\n  " + "\n  ".join(hits))


if __name__ == "__main__":
    build()
