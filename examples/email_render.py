"""Self-contained, escaped email renderer shared by preview and provider adapter."""
from html import escape
from pathlib import Path
from string import Template

from pipeline import ContractError, REQUIRED_FIELDS

_TEMPLATE = Template(Path(__file__).with_name('email_template.html').read_text(encoding='utf-8'))


def render_email(recs: list[dict[str, str]]) -> str:
    """Render verified recommendations, or an honest insufficient-inventory notice."""
    if not isinstance(recs, list) or len(recs) not in (0, 3):
        raise ContractError('Only verified three-item recommendations may be rendered')
    if not recs:
        return _TEMPLATE.substitute(
            title='Wine recommendation update', heading='Wine recommendation update',
            intro='An availability update for your selection.',
            sections='<p style="line-height:1.6;">We could not find three eligible wines at this venue for your selection. No recommendations have been invented.</p><p style="line-height:1.6;">Please ask the restaurant for an updated wine list or speak to the staff.</p>')
    sections = []
    for i, rec in enumerate(recs, 1):
        if not isinstance(rec, dict) or set(rec) != set(REQUIRED_FIELDS):
            raise ContractError('Only verified three-item recommendations may be rendered')
        if any(not isinstance(rec[k], str) for k in REQUIRED_FIELDS):
            raise ContractError('Invalid email field')
        h = {key: escape(value, quote=True) for key, value in rec.items()}
        display_type = escape(' '.join(word.capitalize() for word in rec['type'].replace('_', ' ').split()), quote=True)
        label = ('TOP CHOICE', 'SECOND CHOICE', 'THIRD CHOICE')[i - 1]
        divider = 'border-top:3px solid #80003d;' if i > 1 else ''
        sections.append(
            f'<section style="{divider}padding:22px 4px;">'
            f'<p style="font-size:11px;letter-spacing:2px;font-weight:bold;color:#80003d;margin:0 0 6px;">{label}</p>'
            f'<h2>{i}. {h["wine_name"]}</h2>'
            f'<p style="font-size:14px;color:#655345;margin:0 0 8px;">{h["origin"]} &middot; {display_type}</p>'
            f'<p style="font-size:13px;margin:0 0 10px;">Pronunciation: {h["pronunciation"]}</p>'
            f'<p style="font-size:15px;line-height:1.6;margin:0;">{h["description"]}</p></section>')
    return _TEMPLATE.substitute(title='Wine suggestions', heading='Your wine suggestions',
                                intro='Three curated matches for your dining preferences.',
                                sections=''.join(sections))
