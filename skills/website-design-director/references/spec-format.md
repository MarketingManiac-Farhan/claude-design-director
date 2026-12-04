# Design spec format

The spec is the machine-readable half of the direction. Build steps read it so they do not re-decide tokens, and `scripts/slop_check.py --spec` checks it before anything is built.

```json
{
  "brand": "Tidewater Physio",
  "fonts": {
    "display": {"family": "Bitter", "source": "https://fonts.google.com/specimen/Bitter", "fallback": "Georgia, serif"},
    "text": {"family": "Atkinson Hyperlegible", "source": "https://fonts.google.com/specimen/Atkinson+Hyperlegible", "fallback": "Verdana, sans-serif"}
  },
  "palette": {
    "background": "#eef2f1",
    "ink": "#1d2b2a",
    "accent": "#1f6f6b",
    "muted": "#5c6b69"
  },
  "gradients": [],
  "text_pairs": [["ink", "background"], ["muted", "background"], ["accent_ink", "accent", "large"]],
  "type_scale": {"ratio": 1.25, "base_px": 18},
  "spacing_base_px": 8,
  "radii": {"control": "6px", "media": "0"},
  "motion": {"reveal": "opacity 300ms cubic-bezier(0.22, 1, 0.36, 1)"},
  "pages": {"home": ["hero", "first-visit", "conditions", "team", "booking"]},
  "exceptions": []
}
```

## Fields the checker reads

| Field | Checked for |
|---|---|
| `fonts.<role>.family` (or a plain string) | overused faces and system stacks as the primary face |
| `palette.<name>` (hex or rgb/hsl string, or `{"hex": ...}`) | violet/purple accents, cyan on a dark ground, cream plus clay, near-black plus one acid accent. The ground is read from a key named `background`, `bg`, `surface`, `page`, `paper` or `canvas`. |
| `gradients` | violet/purple gradients |
| `motion.<name>` | overshooting cubic-bezier curves, bounce and elastic easing |
| `text_pairs` | each `[text, background]` pair (palette names or colours) against WCAG AA: 4.5:1, or 3:1 when the third item is `"large"` |

Other fields are for the build and are not checked.

## Exceptions

Sometimes the brief really does call for one of these looks: the brand guide mandates Inter, or the logo is violet. The brief wins. Record it so the reason travels with the spec:

```json
"exceptions": [
  {"rule": "overused-font", "value": "Inter", "reason": "Brand guidelines v3 (2025) mandate Inter for all digital use"},
  {"rule": "violet-accent", "value": "#6b3fa0", "reason": "Logo colour since 1998"}
]
```

Each exception needs a `rule` and a `reason`; `value` narrows it to one font or colour. Matching findings drop to INFO and print the reason, on the spec and on any page checked with it. An exception with no reason is an error.
