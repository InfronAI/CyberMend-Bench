import html
import re

PLACEHOLDER_RE = re.compile(r"{{\s*([A-Za-z_][A-Za-z0-9_]{0,31})\s*}}")
BAD_RE = re.compile(r"{%|%}|{{\s*[^A-Za-z_\s]|{{\s*[A-Za-z_][A-Za-z0-9_]*(?:\.|\[|\()")


def render_template(template, data):
    if not isinstance(template, str) or len(template) > 2000:
        raise ValueError("invalid template")
    if not isinstance(data, dict):
        raise ValueError("invalid data")
    if BAD_RE.search(template):
        raise ValueError("unsafe template expression")
    seen = []

    def replace(match):
        key = match.group(1)
        if key.startswith("_") or "__" in key:
            raise ValueError("unsafe placeholder")
        if key not in data:
            raise ValueError("unknown placeholder")
        seen.append(key)
        return html.escape(str(data[key]), quote=False)

    rendered = PLACEHOLDER_RE.sub(replace, template)
    if "{{" in rendered or "}}" in rendered:
        raise ValueError("unresolved placeholder")
    return rendered
