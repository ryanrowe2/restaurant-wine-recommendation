"""Credential-free, read-only WSGI demo; never imports provider or queue clients."""
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server
import re

from pipeline import (Preferences, load_catalog, select_candidates,
                      create_deterministic_recommendations,
                      validate_recommendation_contract, validate_selection_priority,
                      InsufficientCandidates, InputError, ContractError, CatalogDataError)
from email_render import render_email

PAGE = Template(Path(__file__).with_name('demo.html').read_text(encoding='utf-8'))
MAX_BODY = 4096
VENUES = {'venue_a': 'Valley Table', 'venue_b': 'Harbor House', 'venue_sparse': 'Single Oak Café (limited inventory)'}
CHOICES = {
    'venue': VENUES,
    'category': {'': 'Any style', 'red': 'Red', 'white': 'White', 'sparkling': 'Sparkling', 'rose': 'Rosé'},
    'sweetness': {'': 'Any sweetness', 'dry': 'Dry', 'semi-dry': 'Semi-dry', 'semi-sweet': 'Semi-sweet', 'sweet': 'Sweet'},
    'serving_format': {'glass': 'By the glass', 'bottle': 'By the bottle', 'either': 'Either'},
    'pairing': {'': 'Any meal', 'red_meat': 'Red meat', 'fish': 'Fish', 'spicy_food': 'Spicy food', 'dessert': 'Dessert'},
}
TAGS = ('bold', 'spice', 'berries', 'floral', 'fruity', 'refreshing', 'light', 'fresh', 'rich')
DEFAULTS = {'venue': 'venue_a', 'category': 'red', 'sweetness': 'dry', 'serving_format': 'glass', 'pairing': 'red_meat', 'characteristics': ('bold', 'spice')}
LABELS = {'venue': 'Restaurant', 'category': 'Wine style', 'sweetness': 'Sweetness', 'serving_format': 'Serving format', 'pairing': 'Meal pairing'}


def read_form(environ):
    if environ.get('CONTENT_TYPE', '').split(';', 1)[0].strip().lower() != 'application/x-www-form-urlencoded':
        raise InputError('Unsupported form encoding.')
    raw_length = environ.get('CONTENT_LENGTH', '')
    if not re.fullmatch(r'[0-9]{1,5}', raw_length):
        raise InputError('Invalid request length.')
    length = int(raw_length)
    if not 0 < length <= MAX_BODY:
        raise InputError('Invalid request length.')
    raw = environ['wsgi.input'].read(length)
    if len(raw) != length:
        raise InputError('Incomplete request.')
    try:
        query = parse_qs(raw.decode('utf-8', 'strict'), keep_blank_values=True,
                         strict_parsing=True, encoding='utf-8', errors='strict', max_num_fields=20)
    except (UnicodeError, ValueError) as exc:
        raise InputError('Invalid preference form.') from exc
    if set(query) - (set(CHOICES) | {'characteristics'}):
        raise InputError('Unknown preference field.')
    values = {}
    for key, options in CHOICES.items():
        val = query.get(key, [])
        if len(val) != 1 or val[0] not in options:
            raise InputError('Invalid preference selection.')
        values[key] = val[0]
    tags = query.get('characteristics', [])
    if len(tags) != len(set(tags)) or any(tag not in TAGS for tag in tags):
        raise InputError('Invalid characteristics.')
    values['characteristics'] = tuple(tags)
    return values


def recommend(values, catalog):
    prefs = Preferences(category=values['category'], sweetness=values['sweetness'],
                        characteristics=values['characteristics'], serving_format=values['serving_format'],
                        pairing=values['pairing'])
    selection = select_candidates(catalog, values['venue'], prefs)
    recs = create_deterministic_recommendations(selection, prefs)
    validate_recommendation_contract(recs, selection.wines, values['venue'], preferences=prefs)
    validate_selection_priority(recs, selection)
    return recs, selection


def fields(values):
    out = []
    for key, options in CHOICES.items():
        css = 'wide' if key == 'venue' else ''
        opts = ''.join(f'<option value="{escape(value, quote=True)}"' + (' selected' if values[key] == value else '') + f'>{escape(label)}</option>' for value, label in options.items())
        out.append(f'<div class="{css}"><label for="{key}">{LABELS[key]}</label><select id="{key}" name="{key}">{opts}</select></div>')
    chips = ''.join(f'<label class="chip"><input type="checkbox" name="characteristics" value="{tag}"' + (' checked' if tag in values['characteristics'] else '') + f'> {tag.capitalize()}</label>' for tag in TAGS)
    out.append(f'<fieldset class="wide"><legend class="field-label">Taste characteristics</legend><div class="chips">{chips}</div></fieldset>')
    return ''.join(out)


def email_panel(recs):
    return '<details><summary>Email preview <span>· Actual rendered template</span></summary>' + f'<iframe class="email-frame" title="Recommendation email preview" sandbox srcdoc="{escape(render_email(recs), quote=True)}"></iframe></details>'


def page(values, catalog, *, error=None):
    form = fields(values)
    if error:
        return PAGE.substitute(form_fields=form, result_title='Check your preferences', result_subtitle='', badge='', result_content=f'<div class="notice" role="alert">{escape(error)}</div>', extra='')
    try:
        recs, selection = recommend(values, catalog)
    except InsufficientCandidates:
        return PAGE.substitute(form_fields=form, result_title='Not enough eligible wines', result_subtitle=escape(VENUES[values['venue']]), badge='', result_content='<div class="notice"><h3>No invented recommendations.</h3>We could not find three wines at this restaurant for your selected serving format. Try a different restaurant or format.</div>', extra=email_panel([]))
    cards = []
    for i, rec in enumerate(recs, 1):
        h = {k: escape(v, quote=True) for k, v in rec.items()}
        label = ('Top choice', 'Second choice', 'Third choice')[i - 1]
        cards.append(f'<article class="wine-card" data-wine-id="{h["wine_id"]}"><div class="rank" aria-hidden="true">0{i}</div><div><div class="label">{label}</div><h3>{h["wine_name"]}</h3><p class="meta">{h["origin"]} · {h["type"].capitalize()} · {h["pronunciation"]}</p><p class="desc">{h["description"]}</p></div></article>')
    trace = ''.join(f'<li>{escape(stage)}</li>' for stage in selection.stages_visited)
    extra = '<details><summary>How these matches were selected <span>· Engine trace</span></summary><p class="small">Restaurant and serving format stay fixed. Softer preferences are relaxed only as needed.</p><ol class="trace">'+trace+'</ol></details>'+email_panel(recs)
    return PAGE.substitute(form_fields=form, result_title='Your wine matches are in.', result_subtitle=escape(VENUES[values['venue']])+' · Deterministic catalog ranking', badge='<span class="result-badge">3 verified matches</span>', result_content='<div class="result-list">'+''.join(cards)+'</div>', extra=extra)


def create_app(catalog=None):
    wines = tuple(load_catalog() if catalog is None else catalog)
    def app(environ, start_response):
        def reply(status, body, headers=()):
            data = body.encode('utf-8')
            start_response(status, [('Content-Type', 'text/html; charset=utf-8'), ('Content-Length', str(len(data))),
                ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff'), ('Referrer-Policy', 'no-referrer'),
                ('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; frame-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"),
                *headers])
            return [data]
        if environ.get('PATH_INFO') != '/':
            return reply('404 Not Found', 'Not found.')
        method = environ.get('REQUEST_METHOD')
        if method not in ('GET', 'POST'):
            return reply('405 Method Not Allowed', 'Method not allowed.', [('Allow', 'GET, POST')])
        values = dict(DEFAULTS)
        if method == 'POST':
            try:
                values = read_form(environ)
            except InputError:
                return reply('400 Bad Request', page(values, wines, error='Choose valid options from the preference form.'))
        try:
            return reply('200 OK', page(values, wines))
        except (CatalogDataError, ContractError, InputError):
            return reply('503 Service Unavailable', page(values, wines, error='The catalog could not be verified. Please try again later.'))
    return app


if __name__ == '__main__':
    with make_server('127.0.0.1', 8000, create_app()) as server:
        print('Wine recommendation demo: http://127.0.0.1:8000', flush=True)
        server.serve_forever()
