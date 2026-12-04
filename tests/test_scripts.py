"""Tests for slop_check.py and rationale_lint.py. Run: python3 -m unittest discover tests"""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "website-design-director", "scripts")
EX = os.path.join(ROOT, "examples")
sys.path.insert(0, SCRIPTS)
import slop_check  # noqa: E402
import rationale_lint  # noqa: E402


def run(mod, args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = mod.main(args)
    return code, out.getvalue(), err.getvalue()


def findings(args):
    code, out, _ = run(slop_check, args + ["--json"])
    return code, json.loads(out)["findings"] if out.strip().startswith("{") else []


class Tmp(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d)

    def write(self, name, text):
        p = os.path.join(self.d, name)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
        return p

    def page(self, css, body):
        return self.write("p.html", "<html><head><style>%s</style></head><body>%s</body></html>" % (css, body))


def rules(fs, level=None):
    return set(f["rule"] for f in fs if level is None or f["level"] == level)


class SlopExamples(unittest.TestCase):
    def test_before_page_fails_on_the_documented_tells(self):
        code, fs = findings([os.path.join(EX, "tidewater-before.html")])
        self.assertEqual(code, 2)
        expected = {"ai-gradient", "cyan-on-dark", "em-dash", "eyebrow-label", "glow", "gradient-text",
                    "nested-cards", "overused-font", "side-stripe"}
        self.assertTrue(expected <= rules(fs, "FAIL"), expected - rules(fs, "FAIL"))
        warns = {"bounce-easing", "buzzword", "fade-up-everywhere", "icon-tile", "middot-meta",
                 "numbered-markers", "same-shadow-everywhere", "arrow-suffix", "violet-accent"}
        self.assertTrue(warns <= rules(fs, "WARN"), warns - rules(fs, "WARN"))

    def test_after_page_and_spec_are_clean(self):
        code, fs = findings([os.path.join(EX, "tidewater-after.html"), "--spec", os.path.join(EX, "tidewater_design-spec.json")])
        self.assertEqual(code, 0)
        self.assertEqual(fs, [])

    def test_strict_fails_on_warn(self):
        code, _ = findings([os.path.join(EX, "tidewater-before.html"), "--strict"])
        self.assertEqual(code, 2)


class SlopRules(Tmp):
    def test_hairline_rule_is_not_a_side_stripe(self):
        p = self.page(".a{border-bottom:1px solid #ccc} .b{border-top:2px solid #333}", "<div class=a>x</div><div class=b>y</div>")
        self.assertNotIn("side-stripe", rules(findings([p])[1]))

    def test_side_stripe_by_border_and_by_inset_shadow(self):
        p = self.page(".a{border-left:3px solid #c00;border-radius:8px} .b{box-shadow: inset 4px 0 0 #c00;background:#fff}", "<div class=a>x</div><div class=b>y</div>")
        fs = [f for f in findings([p])[1] if f["rule"] == "side-stripe"]
        self.assertEqual(len(fs), 2)

    def test_css_triangles_and_width_overrides_are_not_stripes(self):
        css = (".caret{width:0;height:0;border-top:6px solid #333;border-left:6px solid transparent;border-right:6px solid transparent}"
               ".arrow:before{border-right-width:15px;border-left-width:0}")
        p = self.page(css, "<span class=caret></span>")
        self.assertNotIn("side-stripe", rules(findings([p])[1]))

    def test_focus_rings_do_not_count_as_shared_shadows(self):
        css = "".join(".i%d:focus{box-shadow:0 0 0 3px rgba(0,0,0,.2)}" % i for i in range(5))
        p = self.page(css, "<input class=i1>")
        self.assertNotIn("same-shadow-everywhere", rules(findings([p])[1]))

    def test_line_numbers_survive_comments(self):
        p = self.page("/* one\ntwo\nthree */\n.q{border-left:4px solid #c00}", "<div class=q>x</div>")
        f = [f for f in findings([p])[1] if f["rule"] == "side-stripe"][0]
        self.assertIn("line 4", f["where"])

    def test_full_border_is_not_a_stripe(self):
        p = self.page(".a{border:3px solid #c00;border-left-width:3px}", "<div class=a>x</div>")
        self.assertNotIn("side-stripe", rules(findings([p])[1]))

    def test_var_resolution_with_fallback(self):
        p = self.page(":root{--f:'Roboto', sans-serif} body{font-family:var(--f)} h1{font-family:var(--missing, 'Space Grotesk')}", "<h1>x</h1>")
        fs = findings([p])[1]
        details = " ".join(f["detail"] for f in fs if f["rule"] == "overused-font")
        self.assertIn("Roboto", details)
        self.assertIn("Space Grotesk", details)

    def test_system_stack_and_font_shorthand(self):
        p = self.page("body{font: 16px/1.5 system-ui, sans-serif} h1{font: 700 3rem 'Plus Jakarta Sans', sans-serif}", "<h1>x</h1>")
        r = rules(findings([p])[1], "FAIL")
        self.assertIn("system-font-stack", r)
        self.assertIn("overused-font", r)

    def test_eyebrow_only_when_directly_above_a_heading(self):
        css = ".k{text-transform:uppercase;letter-spacing:.15em;font-size:12px}"
        yes = self.page(css, "<p class=k>New</p><h2>Title</h2>")
        self.assertIn("eyebrow-label", rules(findings([yes])[1]))
        no = self.page(css, "<h2>Title</h2><p class=k>Caption</p>")
        self.assertNotIn("eyebrow-label", rules(findings([no])[1]))

    def test_em_dash_label_fails_and_running_copy_warns(self):
        p = self.page("", "<p>Care \u2014 your way</p><p>We open early because most of our patients work shifts, and that matters \u2014 a lot of them say so in reviews.</p>")
        fs = [f for f in findings([p])[1] if f["rule"] == "em-dash"]
        self.assertEqual(sorted(f["level"] for f in fs), ["FAIL", "WARN"])

    def test_cyan_on_dark_alone_warns_with_violet_fails(self):
        a = self.page("body{background:#0a0a0a} a{color:#22d3ee}", "<a>x</a>")
        self.assertEqual([f["level"] for f in findings([a])[1] if f["rule"] == "cyan-on-dark"], ["WARN"])
        b = self.page("body{background:#0a0a0a} a{color:#22d3ee} b{color:#8b5cf6}", "<a>x</a><b>y</b>")
        self.assertEqual([f["level"] for f in findings([b])[1] if f["rule"] == "cyan-on-dark"], ["FAIL"])

    def test_neutral_shadow_is_not_a_glow(self):
        p = self.page(".a{box-shadow:0 2px 8px rgba(0,0,0,.12)} .b{box-shadow:0 0 20px rgba(16,185,129,.6)}", "<div class=a></div>")
        fs = [f for f in findings([p])[1] if f["rule"] == "glow"]
        self.assertEqual(len(fs), 1)
        self.assertIn(".b", fs[0]["where"])

    def test_cream_with_clay_is_the_claude_default(self):
        p = self.page("body{background:#f4f1ea} .btn{background:#d97757}", "<a class=btn>x</a>")
        self.assertIn("claude-default-palette", rules(findings([p])[1], "FAIL"))

    def test_linked_local_stylesheet_is_read(self):
        self.write("s.css", ".h{background:linear-gradient(#7c3aed,#4f46e5)}")
        p = self.write("p.html", "<html><head><link rel=stylesheet href=s.css></head><body><div class=h>x</div></body></html>")
        self.assertIn("ai-gradient", rules(findings([p])[1]))

    def test_media_queries_are_read(self):
        p = self.page("@media (min-width: 600px){ .q{border-left:5px solid red} }", "<div class=q>x</div>")
        self.assertIn("side-stripe", rules(findings([p])[1]))


class SlopSpec(Tmp):
    def spec(self, data):
        return self.write("spec.json", json.dumps(data))

    def test_spec_fonts_palette_motion(self):
        s = self.spec({"fonts": {"display": {"family": "Geist"}, "text": "Inter"},
                       "palette": {"background": "#0b0b0f", "accent": "#22d3ee", "accent2": "#a855f7"},
                       "gradients": ["linear-gradient(#a855f7, #6366f1)"],
                       "motion": {"pop": "transform 300ms cubic-bezier(.34,1.56,.64,1)"}})
        code, fs = findings(["--spec", s])
        self.assertEqual(code, 2)
        self.assertTrue({"overused-font", "cyan-on-dark", "ai-gradient"} <= rules(fs, "FAIL"))
        self.assertTrue({"violet-accent", "bounce-easing"} <= rules(fs, "WARN"))

    def test_exception_downgrades_to_info_and_needs_a_reason(self):
        s = self.spec({"fonts": {"text": "Inter"}, "palette": {"background": "#ffffff", "ink": "#222222"},
                       "exceptions": [{"rule": "overused-font", "value": "Inter", "reason": "Brand guide v3 mandates Inter"}]})
        code, fs = findings(["--spec", s])
        self.assertEqual(code, 0)
        self.assertEqual([f["level"] for f in fs], ["INFO"])
        self.assertIn("Brand guide v3", fs[0]["detail"])
        bad = self.spec({"fonts": {"text": "Inter"}, "palette": {"bg": "#fff"}, "exceptions": [{"rule": "overused-font"}]})
        code, _, err = run(slop_check, ["--spec", bad])
        self.assertEqual(code, 1)
        self.assertIn("reason", err)

    def test_empty_spec_fails(self):
        code, fs = findings(["--spec", self.spec({})])
        self.assertEqual(code, 2)
        self.assertIn("spec-missing", rules(fs))

    def test_bad_input_exits_1(self):
        code, _, _ = run(slop_check, [os.path.join(self.d, "nope.html")])
        self.assertEqual(code, 1)
        code, _, _ = run(slop_check, ["--spec", self.write("x.json", "[1,2]")])
        self.assertEqual(code, 1)


GOOD_DECISION = """### Decision: Typography system
**Choice:** Bitter and Atkinson Hyperlegible on a 1.25 ratio
**Evidence:** [R1] and https://fonts.google.com/specimen/Bitter
**Brand:** sturdy, matches straight-talking
**Niche:** legible for readers in pain
**Vision:** feels local at first glance
**Rejected:** Inter, used by most competitors and on the overused list
"""


def doc(decisions=GOOD_DECISION, arch="1. **Hero**: Job: answer the question | Why here: it is first", qa="slop_check: 0 FAIL, 0 WARN"):
    research = "\n".join("- [R%d] https://site%d.example: note" % (i, i) for i in range(1, 7))
    return "# X\n\n## Brief\nb\n\n## Research\n%s\n\n## Decisions\n%s\n## Page architecture\n### Page: Home\n%s\n\n## QA record\n%s\n" % (
        research, decisions, arch, qa)


class Lint(Tmp):
    def lint(self, text):
        code, out, _ = run(rationale_lint, [self.write("r.md", text), "--json"])
        return code, json.loads(out)["findings"]

    def test_worked_example_passes(self):
        code, out, _ = run(rationale_lint, [os.path.join(EX, "Tidewater_Design_Rationale.md")])
        self.assertEqual(code, 0, out)

    def test_good_minimal_doc_has_no_fail(self):
        code, fs = self.lint(doc())
        self.assertEqual(code, 0)
        self.assertEqual(rules(fs, "FAIL"), set())
        self.assertIn("missing-topic", rules(fs, "WARN"))

    def test_missing_evidence_field(self):
        code, fs = self.lint(doc(GOOD_DECISION.replace("**Evidence:** [R1] and https://fonts.google.com/specimen/Bitter\n", "")))
        self.assertEqual(code, 2)
        self.assertIn("missing-field", rules(fs, "FAIL"))

    def test_evidence_without_source_and_with_hedge(self):
        code, fs = self.lint(doc(GOOD_DECISION.replace("[R1] and https://fonts.google.com/specimen/Bitter", "I think serif generally feels trustworthy")))
        self.assertTrue({"no-source", "assumption"} <= rules(fs, "FAIL"))

    def test_unknown_source_id(self):
        code, fs = self.lint(doc(GOOD_DECISION.replace("[R1]", "[R99]")))
        self.assertIn("unknown-source", rules(fs, "FAIL"))

    def test_vague_words_warn_only_without_a_source_on_the_line(self):
        code, fs = self.lint(doc(GOOD_DECISION.replace("sturdy, matches straight-talking", "modern and premium")))
        self.assertIn("vague-word", rules(fs, "WARN"))
        code, fs = self.lint(doc(GOOD_DECISION.replace("sturdy, matches straight-talking", "premium, as [R2] shows")))
        self.assertNotIn("vague-word", rules(fs))

    def test_section_needs_job_and_why_here(self):
        code, fs = self.lint(doc(arch="1. **Hero**: big headline and a button\n2. **Proof**: Job: show reviews | Why here: trust"))
        bad = [f for f in fs if f["rule"] == "section-unjustified"]
        self.assertEqual(len(bad), 2)
        self.assertTrue(all("Hero" in f["where"] for f in bad))

    def test_missing_section_and_dirty_qa(self):
        code, fs = self.lint(doc(qa="slop_check: 3 FAIL").replace("## Brief\nb\n", ""))
        self.assertTrue({"missing-section", "qa-not-clean"} <= rules(fs, "FAIL"))


if __name__ == "__main__":
    unittest.main()


class ReviewRegressions(Tmp):
    """One test per fix from the 4 December 2026 expert review."""

    def r(self, css, body, level=None):
        return rules(findings([self.page(css, body)])[1], level)

    def test_optional_end_tags_do_not_crash(self):
        p = self.page("", "<ul>" + "<li>item" * 1500 + "</ul><table>" + "<tr><td>a<td>b" * 500 + "</table>")
        code, fs = findings([p])
        self.assertEqual(code, 0)

    def test_charset_and_import_keep_the_next_rule(self):
        self.assertIn("overused-font", self.r('@charset "UTF-8"; body{font-family:Inter}', "<p>x</p>"))
        css = ("@import url('https://fonts.googleapis.com/css2?family=Inter&display=swap');"
               ":root{--accent:#8b5cf6} .h{background:linear-gradient(var(--accent),#111)}")
        fs = self.r(css, "<div class=h>x</div>")
        self.assertTrue({"ai-gradient", "overused-font"} <= fs)

    def test_root_relative_and_unread_stylesheets(self):
        os.makedirs(os.path.join(self.d, "assets"))
        self.write("assets/main.css", "body{font-family:Inter}")
        p = self.write("p.html", '<link rel=stylesheet href="/assets/main.css"><link rel=stylesheet href="https://cdn.example/x.css"><p>x</p>')
        fs = rules(findings([p])[1])
        self.assertIn("overused-font", fs)
        self.assertIn("stylesheet-not-read", fs)

    def test_exception_covers_only_its_own_colour(self):
        spec = self.write("s.json", json.dumps({"fonts": {"t": "Bitter"}, "palette": {"background": "#ffffff"},
                                                "exceptions": [{"rule": "violet-accent", "value": "#6b3fa0", "reason": "logo colour"}]}))
        p = self.page(".a{color:rgb(107,63,160)} .b{color:#8b5cf6}", "<p class=a>x</p><p class=b>y</p>")
        fs = findings([p, "--spec", spec])[1]
        levels = sorted(f["level"] for f in fs if f["rule"] == "violet-accent")
        self.assertEqual(levels, ["INFO", "WARN"])

    def test_vars_last_wins_and_keep_case(self):
        css = ":root{--brand:#0d6efd} :root{--brand:#8b5cf6} .h{background:linear-gradient(var(--brand),#000)} :root{--Accent:#22d3ee}"
        self.assertIn("ai-gradient", self.r(css, "<div class=h>x</div>"))
        p = self.page(":root{--Accent:'Space Grotesk'} body{font-family:var(--Accent)}", "<p>x</p>")
        self.assertIn("overused-font", rules(findings([p])[1]))

    def test_spec_type_errors_exit_1(self):
        bad = [{"fonts": ["Inter"]}, {"palette": ["#fff"]}, {"motion": "cubic-bezier(0,0,1,1)"},
               {"exceptions": [{"rule": "violet-accent", "value": 1998, "reason": "x"}]},
               {"exceptions": [{"rule": "violet-acent", "reason": "typo"}]}, {"gradients": "linear-gradient(red,blue)"},
               {"fonts": {"t": {"family": ["Inter"]}}}]
        for b in bad:
            code, _, err = run(slop_check, ["--spec", self.write("b.json", json.dumps(b))])
            self.assertEqual(code, 1, b)
            self.assertIn("ERROR", err)

    def test_spec_with_bom_is_read(self):
        p = os.path.join(self.d, "bom.json")
        with open(p, "w", encoding="utf-8-sig") as fh:
            fh.write(json.dumps({"fonts": {"t": "Bitter"}, "palette": {"background": "#ffffff"}}))
        self.assertEqual(run(slop_check, ["--spec", p])[0], 0)

    def test_output_survives_a_narrow_console_encoding(self):
        import subprocess
        p = self.page("", "<a class=btn>Go \u2192</a><a class=btn>Next \u2192</a><p>Care \u2014 here</p>")
        env = dict(os.environ, PYTHONIOENCODING="cp1252")
        for extra in ([], ["--json"]):
            out = subprocess.run([sys.executable, os.path.join(SCRIPTS, "slop_check.py"), p] + extra,
                                 env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(out.returncode, 2, out.stderr)

    def test_colour_words_in_urls_are_ignored(self):
        css = ".h{background:linear-gradient(rgba(0,0,0,.4),rgba(0,0,0,.4)),url(img/purple-lavender-field.jpg)}"
        self.assertNotIn("ai-gradient", self.r(css, "<div class=h>x</div>"))

    def test_modern_colour_syntax_and_named_colours(self):
        self.assertIn("ai-gradient", self.r(".h{background:linear-gradient(oklch(0.606 0.25 292.717), oklch(0.715 0.143 215.221))}", "<div class=h></div>"))
        self.assertIn("ai-gradient", self.r(".h{background:linear-gradient(rebeccapurple, blueviolet)}", "<div class=h></div>"))
        self.assertIn("ai-gradient", self.r(".h{background:linear-gradient(lch(45% 80 300), #000)}", "<div class=h></div>"))

    def test_tailwind_and_logical_stripes(self):
        css = "*{border-style:solid;border-width:0} .card{background:#fff;border-radius:8px} .border-l-4{border-left-width:4px} .border-violet-500{border-color:#8b5cf6}"
        self.assertIn("side-stripe", self.r(css, "<div class='card border-l-4 border-violet-500'>x</div>", "FAIL"))
        self.assertIn("side-stripe", self.r(".n{background:#eee;padding:8px;border-radius:6px;border-inline-start:4px solid #0a7}", "<div class=n>x</div>", "FAIL"))

    def test_ordinary_rules_are_not_stripes(self):
        css = ("nav a[aria-current]{border-bottom:3px solid #c00} th{border-bottom:3px solid #222} "
               "blockquote.q{border-left:2px solid #999} nav a.active{border-bottom:3px solid #c00}")
        body = ("<nav><a aria-current=page>Home</a><a class=active>Now</a></nav>"
                "<table><tr><th>a</th></tr></table><blockquote class=q>q</blockquote>")
        self.assertNotIn("side-stripe", self.r(css, body))

    def test_form_controls_inside_a_panel_are_not_nested_cards(self):
        css = ".panel{background:#fff;border:1px solid #ddd;border-radius:8px} textarea,select{background:#fff;border:1px solid #ccc;border-radius:6px}"
        self.assertNotIn("nested-cards", self.r(css, "<form class=panel><textarea></textarea><select></select></form>"))

    def test_breadcrumbs_are_not_eyebrows(self):
        css = ".bc{text-transform:uppercase;letter-spacing:.12em;font-size:12px}"
        body = '<nav aria-label="Breadcrumb" class=bc>Home / Guides</nav><h1>Title</h1>'
        self.assertNotIn("eyebrow-label", self.r(css, body))

    def test_editorial_kicker_on_h2_warns_hero_kicker_fails(self):
        css = ".k{text-transform:uppercase;letter-spacing:.08em;font-size:13px}"
        fs = findings([self.page(css, "<p class=k>Case study</p><h2>How we rebuilt it</h2><p class=k>Clinic</p><h1>Title</h1>")])[1]
        self.assertEqual(sorted(f["level"] for f in fs if f["rule"] == "eyebrow-label"), ["FAIL", "WARN"])

    def test_text_inside_code_and_svg_is_skipped(self):
        body = "<pre><code><span>// retry \u2014 then fail</span></code></pre><svg><text>01</text><text>02</text><text>03</text></svg>"
        fs = self.r("", body)
        self.assertFalse({"em-dash", "numbered-markers"} & fs)

    def test_dark_body_set_by_class(self):
        css = ".bg-slate-950{background-color:#020617} a{color:#22d3ee}"
        p = self.write("d.html", "<html><head><style>%s</style></head><body class=bg-slate-950><a>x</a></body></html>" % css)
        self.assertIn("cyan-on-dark", rules(findings([p])[1]))

    def test_font_name_variants(self):
        for css in ("body{font-family:'Inter var',sans-serif}", "body{font-family:InterVariable}",
                    "h1{font:700 2rem Inter}"):
            self.assertIn("overused-font", self.r(css, "<h1>x</h1>"), css)
        p = self.write("p.html", '<link href="https://fonts.googleapis.com/css?family=Roboto|Lora:400" rel=stylesheet><p>x</p>')
        self.assertIn("overused-font", rules(findings([p])[1]))

    def test_helvetica_neue_is_a_choice(self):
        self.assertFalse({"system-font-stack", "overused-font"} & self.r("body{font-family:'Helvetica Neue',Helvetica,Arial,sans-serif}", "<p>x</p>"))

    def test_native_nesting(self):
        css = ".card{background:#fff;border-radius:8px; & .q{background:#fff;padding:4px;border-left:4px solid #c00} .k{text-transform:uppercase;letter-spacing:.2em;font-size:11px}}"
        fs = self.r(css, "<div class=card><div class=q>x</div><p class=k>New</p><h1>T</h1></div>")
        self.assertTrue({"side-stripe", "eyebrow-label"} <= fs)

    def test_new_tells(self):
        css = (".pill{border-radius:999px;background:#eef} .g{backdrop-filter:blur(12px)} "
               ".btn-primary{background:#0a7;color:#fff} .btn-ghost{background:transparent;border:1px solid #0a7}")
        body = ("<section><span class=pill>New: v2</span><h1>Title</h1><div class=g>x</div>"
                "<a class='btn btn-primary'>Start</a><a class='btn btn-ghost'>Docs</a></section>")
        self.assertTrue({"pill-badge", "glass", "button-pair"} <= self.r(css, body))

    def test_monospace_prices_are_fine(self):
        self.assertNotIn("mono-labels", self.r(".p{font-family:'IBM Plex Mono',monospace;font-size:12px}", "<p class=p>$12</p><p class=p>3.5 kg</p>"))

    def test_spec_contrast_pairs(self):
        spec = {"fonts": {"t": "Bitter"}, "palette": {"background": "#eef0ec", "signal": "#f0691d", "ink": "#13253b"},
                "text_pairs": [["ink", "background"], ["signal", "background"], ["signal", "background", "large"]]}
        fs = findings(["--spec", self.write("s.json", json.dumps(spec))])[1]
        bad = [f for f in fs if f["rule"] == "low-contrast"]
        self.assertEqual(len(bad), 2)
        self.assertIn("2.7", bad[0]["detail"])


class LintRegressions(Tmp):
    def lint(self, text):
        code, out, _ = run(rationale_lint, [self.write("r.md", text), "--json"])
        return code, json.loads(out)["findings"] if out.strip().startswith("{") else []

    def test_bom_and_bad_encoding(self):
        p = os.path.join(self.d, "bom.md")
        with open(p, "w", encoding="utf-8-sig") as fh:
            fh.write(doc())
        code, out, _ = run(rationale_lint, [p, "--json"])
        self.assertNotIn("missing-section", rules(json.loads(out)["findings"]))
        q = os.path.join(self.d, "latin.md")
        with open(q, "wb") as fh:
            fh.write(doc().encode("utf-8") + b"\xe9\xff")
        self.assertEqual(run(rationale_lint, [q])[0], 1)

    def test_fenced_heading_and_qa_subsection_still_fail(self):
        code, fs = self.lint(doc(qa="```\n# final scan\nslop_check: 3 FAIL, 2 WARN\n```"))
        self.assertIn("qa-not-clean", rules(fs, "FAIL"))
        code, fs = self.lint(doc(qa="text\n### slop_check output\n2 FAIL, 0 WARN"))
        self.assertIn("qa-not-clean", rules(fs, "FAIL"))

    def test_before_and_after_scan_reads_the_last(self):
        code, fs = self.lint(doc(qa="slop_check first comp: 9 FAIL, 3 WARN. After: 0 FAIL, 0 WARN. contrast 7:1"))
        self.assertNotIn("qa-not-clean", rules(fs))

    def test_bold_list_inside_a_field(self):
        d = GOOD_DECISION.replace("**Choice:** Bitter and Atkinson Hyperlegible on a 1.25 ratio",
                                  "**Choice:**\n- **Display:** Bitter\n- **Text:** Atkinson Hyperlegible")
        d = d.replace("**Rejected:** Inter, used by most competitors and on the overused list",
                      "**Rejected:**\n- **Inter**: used by most competitors and on the overused list")
        code, fs = self.lint(doc(d))
        self.assertNotIn("missing-field", rules(fs))

    def test_quoted_hedge_is_not_an_assumption(self):
        d = GOOD_DECISION.replace("[R1] and https://fonts.google.com/specimen/Bitter", 'patients in [R1] write "I assumed physio would hurt"')
        self.assertNotIn("assumption", rules(self.lint(doc(d))[1]))

    def test_bold_job_labels_and_grouped_refs(self):
        code, fs = self.lint(doc(arch="1. **Hero**: **Job**: answer it | **Why here**: first"))
        self.assertNotIn("section-unjustified", rules(fs))
        d = GOOD_DECISION.replace("[R1] and https://fonts.google.com/specimen/Bitter", "[R1, R2] and [r3]")
        self.assertFalse({"no-source", "unknown-source"} & rules(self.lint(doc(d))[1]))


class RoundTwoRegressions(Tmp):
    def r(self, css, body, level=None):
        return rules(findings([self.page(css, body)])[1], level)

    def test_dark_mode_media_does_not_darken_a_light_page(self):
        css = (":root{--bg:#fff;--accent:#0e7490} body{background:var(--bg)} a{color:var(--accent)} "
               ".c{box-shadow:0 0 12px rgba(14,116,144,.15)} "
               "@media (prefers-color-scheme:dark){:root{--bg:#0b0f10;--accent:#22d3ee}}")
        self.assertFalse({"glow", "cyan-on-dark"} & self.r(css, "<a>x</a><div class=c>y</div>"))

    def test_qa_reads_the_last_run_of_each_tool(self):
        qa = "slop_check:\n2 FAIL, 0 WARN, 0 INFO\nrationale_lint:\n0 FAIL, 0 WARN\ncontrast 7:1"
        code, out, _ = run(rationale_lint, [self.write("r.md", doc(qa=qa)), "--json"])
        self.assertIn("qa-not-clean", rules(json.loads(out)["findings"], "FAIL"))

    def test_contrast_counts_alpha_and_rejects_translucent_ground(self):
        spec = {"fonts": {"t": "Bitter"}, "palette": {"background": "#ffffff", "muted": "rgba(0,0,0,.3)", "veil": "#1d2b2a80"},
                "text_pairs": [["muted", "background"], ["veil", "background"]]}
        fs = findings(["--spec", self.write("s.json", json.dumps(spec))])[1]
        self.assertEqual(len([f for f in fs if f["rule"] == "low-contrast"]), 2)
        spec["text_pairs"] = [["background", "muted"]]
        self.assertEqual(run(slop_check, ["--spec", self.write("t.json", json.dumps(spec))])[0], 1)

    def test_faint_tint_with_coloured_stripe_is_a_box(self):
        css = ".callout{background:rgba(139,92,246,.08);border-left:4px solid #8b5cf6;padding:12px}"
        self.assertIn("side-stripe", self.r(css, "<div class=callout>x</div>", "FAIL"))

    def test_braces_inside_strings_and_data_uris(self):
        css = ('.q::before{content:"{"} .i{background:url(data:image/svg+xml;utf8,<svg><style>.a{}</style></svg>)} '
               ".callout{background:#f5f3ff;border-left:4px solid #8b5cf6;border-radius:6px}")
        self.write("x.css", css)
        p = self.write("x.html", "<link rel=stylesheet href=x.css><div class=callout>x</div>")
        self.assertIn("side-stripe", rules(findings([p])[1], "FAIL"))

    def test_button_pair_stays_in_the_hero(self):
        css = ".menu-toggle{background:transparent;border:1px solid #333} .btn{background:#0a7;color:#fff}"
        body = ("<header><h1>Site</h1><button class=menu-toggle aria-expanded=false>Menu</button></header>"
                "<article><p>Text</p><div><a class=btn>Buy</a></div></article>")
        self.assertNotIn("button-pair", self.r(css, body))

    def test_pill_chip_above_a_post_h2_is_fine(self):
        self.assertNotIn("pill-badge", self.r(".chip{border-radius:999px;background:#eee}", "<span class=chip>Guides</span><h2>Post</h2>"))

    def test_font_exception_covers_its_variants(self):
        spec = self.write("s.json", json.dumps({"fonts": {"t": "Bitter"}, "palette": {"background": "#ffffff"},
                                                "exceptions": [{"rule": "overused-font", "value": "Inter", "reason": "brand guide"}]}))
        p = self.page("body{font-family:'Inter var'} h1{font-family:InterVariable}", "<h1>x</h1>")
        code, fs = findings([p, "--spec", spec])
        self.assertEqual(code, 0)
        self.assertTrue(all(f["level"] == "INFO" for f in fs if f["rule"] == "overused-font"))

    def test_featured_card_with_active_class_still_checked(self):
        css = ".card{background:#fff;border-radius:8px;border-left:4px solid #8b5cf6}"
        self.assertIn("side-stripe", self.r(css, "<div class='card active'>Pro</div>", "FAIL"))


class RoundThreeFollowUps(Tmp):
    def test_dark_first_site_with_light_override(self):
        css = "body{background:#0a0a0a} a{color:#22d3ee} @media (prefers-color-scheme: light){body{background:#fff}}"
        self.assertIn("cyan-on-dark", rules(findings([self.page(css, "<a>x</a>")])[1]))

    def test_not_print_is_read(self):
        css = "@media not print{.c{background:#fff;border-radius:6px;border-left:4px solid #8b5cf6}}"
        self.assertIn("side-stripe", rules(findings([self.page(css, "<div class=c>x</div>")])[1], "FAIL"))
