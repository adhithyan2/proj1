"""LASAK EDU - deterministic P1 simulation engines (Increment 5).

Five compact, pure-stdlib engines in the style of ``google_ads_sim.py``:
no database, no Flask, no randomness. The same config always produces
identical output. Public scenarios expose only observable facts and the
choices a student must make; scoring truth (which option earns marks,
hidden issue sets, option values) stays server-side in this module.

Registry contract::

    SIMULATIONS[slug] = {
        'slug', 'module_number', 'title', 'skill_code', 'engine_version',
        'get_scenario',   # () -> public scenario dict
        'simulate',       # (config: dict) -> result dict
        'fixture_config', # (name) -> config dict for this slug
    }

Module-level ``fixture_config(slug, name)`` is also provided. Fixture
names are 'strong' (mastery, score >= 80), 'average' (45-75) and
'weak' (< 45 or a critical failure).

Result contract (every engine)::

    {'simulated': True, 'engineVersion': str, 'score': 0..100,
     'mastery': bool,            # score >= 70 and no critical failures
     'criticalFailures': [str], 'metrics': {...},
     'explanations': [str],
     'feedback': [{'area', 'score', 'max', 'comment'}],
     'weakSkills': [str]}

Feedback area maxima always sum to 100 and area scores sum to ``score``.
Invalid configs raise ``ValueError`` with a clear message. All money is
INR; rates named ``*Rate``/``ctr`` are fractions in [0, 1] unless the
name says ``Pct``. Businesses, people and numbers are fictional.
"""

import copy

PASSING_SCORE = 70
_FIXTURE_NAMES = ('strong', 'average', 'weak')


# --- Shared helpers ----------------------------------------------------------

def _scenario(slug, title, module_number, brief, instructions, decisions,
              extra):
    scenario = {
        'slug': slug,
        'title': title,
        'moduleNumber': module_number,
        'simulated': True,
        'label': f'Simulated {title} - fictional business, '
                 'no real accounts, spend or customers',
        'engineVersion': f'{slug}-sim-v1',
        'brief': brief,
        'instructions': instructions,
        'decisions': decisions,
        'passingScore': PASSING_SCORE,
    }
    scenario.update(extra)
    return scenario


def _opts(rows):
    """Public options from internal (id, label, ...) rows: id+label only."""
    return [{'id': row[0], 'label': row[1]} for row in rows]


def _decision(field, type_, label, options=None, **extra):
    entry = {'field': field, 'type': type_, 'label': label,
             'required': True}
    if options is not None:
        entry['options'] = options
    entry.update(extra)
    return entry


def _result(slug, feedback, metrics, explanations, critical=()):
    """feedback: [(area, score, max, comment, weak_skill_label), ...]"""
    areas = []
    weak = []
    for area, score, maximum, comment, weak_label in feedback:
        score = round(max(0.0, min(float(maximum), float(score))), 2)
        areas.append({'area': area, 'score': score, 'max': maximum,
                      'comment': comment})
        if maximum and score / maximum < 0.6 and weak_label not in weak:
            weak.append(weak_label)
    total = round(min(100.0, sum(a['score'] for a in areas)), 2)
    critical = list(critical)
    return {
        'simulated': True,
        'engineVersion': f'{slug}-sim-v1',
        'score': total,
        'mastery': total >= PASSING_SCORE and not critical,
        'criticalFailures': critical,
        'metrics': metrics,
        'explanations': list(explanations),
        'feedback': areas,
        'weakSkills': weak,
    }


def _cfg(config):
    if not isinstance(config, dict):
        raise ValueError('config must be a dict')
    return config


def _choice(config, field, known):
    value = config.get(field)
    if value is None:
        raise ValueError(f'{field} is required')
    if not isinstance(value, str) or value not in known:
        raise ValueError(f'unknown {field} id: {value!r}')
    return value


def _choices(config, field, known, minimum=1, maximum=None):
    value = config.get(field)
    if value is None:
        raise ValueError(f'{field} is required')
    if not isinstance(value, (list, tuple)):
        raise ValueError(f'{field} must be a list of ids')
    out = []
    for item in value:
        if not isinstance(item, str) or item not in known:
            raise ValueError(f'unknown {field} id: {item!r}')
        if item in out:
            raise ValueError(f'duplicate {field} id: {item!r}')
        out.append(item)
    if len(out) < minimum:
        raise ValueError(f'{field} must include at least {minimum} id(s)')
    if maximum is not None and len(out) > maximum:
        raise ValueError(f'{field} allows at most {maximum} id(s)')
    return out


def _bool(config, field):
    value = config.get(field)
    if not isinstance(value, bool):
        raise ValueError(f'{field} must be true or false')
    return value


def _number(config, field, low, high):
    value = config.get(field)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f'{field} must be a number')
    if not low <= value <= high:
        raise ValueError(f'{field} must be between {low} and {high}')
    return float(value)


def _inr(amount):
    return f'₹{amount:,.0f}'


# --- GA4 (Module 09) ---------------------------------------------------------
# Student reads a fictional GA4-style report, calculates CTR/CPC/CPA/ROAS
# for one named campaign, identifies the trend, diagnoses the wasteful
# campaign and picks an optimisation + measurement step.

_GA4_ROWS = [
    # id, channel, campaign, impressions, clicks, sessions, cost,
    # conversions, revenue
    ('cmp-search-brand-kits', 'Paid Search', 'Search - Garam Masala Kits',
     48000, 3120, 2680, 62400, 156, 140244),
    ('cmp-search-generic', 'Paid Search', 'Search - Generic Spices Broad',
     85000, 2550, 2010, 56100, 54, 48546),
    ('cmp-meta-festive', 'Paid Social', 'Meta - Festive Hampers',
     120000, 2400, 1980, 48000, 72, 71928),
    ('cmp-organic', 'Organic Search', '(organic)',
     36000, 2880, 2610, 0, 118, 106082),
    ('cmp-email-club', 'Email', 'Newsletter - Recipe Club',
     18000, 1080, 940, 3600, 64, 63936),
    ('cmp-referral-blogs', 'Referral', 'Food Blogs',
     9000, 450, 390, 0, 12, 10788),
]
_GA4_FOCUS_ID = 'cmp-search-brand-kits'
_GA4_WEEKLY = [
    {'week': 1, 'sessions': 2380, 'conversions': 112, 'cost': 39800,
     'revenue': 101400},
    {'week': 2, 'sessions': 2545, 'conversions': 118, 'cost': 42150,
     'revenue': 106900},
    {'week': 3, 'sessions': 2890, 'conversions': 121, 'cost': 44800,
     'revenue': 109300},
    {'week': 4, 'sessions': 3175, 'conversions': 124, 'cost': 47350,
     'revenue': 111924},
]
# (id, label, marks out of the area maximum) - marks never leave server.
_GA4_TREND = [
    ('trend-sessions-up-cvr-down',
     'Sessions are rising each week but conversions barely move, so '
     'conversion rate and efficiency are falling', 15),
    ('trend-everything-growing',
     'Sessions, conversions and revenue are all growing healthily '
     'together', 4),
    ('trend-cost-falling',
     'Cost is falling while revenue rises, so efficiency is improving', 2),
    ('trend-no-change',
     'Nothing meaningful changed across the four weeks', 0),
]
_GA4_DIAGNOSIS = [
    ('diag-low-intent-broad',
     'Broad generic keywords attract low-intent searches: lots of '
     'impressions and spend, few purchases, so CPA is far above the '
     'focused campaign', 20),
    ('diag-budget-too-small',
     'Its budget is too small to gather enough data', 5),
    ('diag-ctr-too-high',
     'Its CTR is too high, which pushes prices up', 2),
    ('diag-organic-cannibal',
     'Organic search is stealing its conversions', 3),
]
_GA4_OPTIMISATION = [
    ('opt-shift-to-focused',
     'Pause or tightly prune the generic broad campaign (negatives, '
     'exact/phrase) and shift budget to the focused search campaign '
     'and email list growth', 15),
    ('opt-increase-all-budgets',
     'Increase every campaign budget by 50% to get more volume', 2),
    ('opt-cut-email',
     'Cut the email programme because its impressions are low', 0),
    ('opt-more-impressions',
     'Buy more impressions on paid social since it has the most reach',
     4),
]
_GA4_MEASUREMENT = [
    ('meas-verify-events-utm',
     'Verify the purchase event, revenue values and UTM tags in GA4 '
     'DebugView/reports before reallocating budget', 10),
    ('meas-trust-platform',
     'Trust each ad platform\u2019s own reported conversions and add '
     'them together', 2),
    ('meas-sessions-only',
     'Judge channels on sessions alone; conversions are a finance '
     'concern', 0),
    ('meas-delete-property',
     'Delete the GA4 property and start again to get clean data', 0),
]
_GA4_CALC_FIELDS = [
    ('ctrPct', 'CTR (%)', '%', 0, 100),
    ('cpc', 'Average CPC (₹)', 'INR', 0, 100000),
    ('cpa', 'CPA - cost per conversion (₹)', 'INR', 0, 1000000),
    ('roas', 'ROAS (revenue / cost)', 'ratio', 0, 1000),
]


def _ga4_row_metrics(row):
    (_id, _channel, _campaign, impressions, clicks, sessions, cost,
     conversions, revenue) = row
    return {
        'impressions': impressions, 'clicks': clicks,
        'sessions': sessions, 'cost': float(cost),
        'conversions': conversions, 'revenue': float(revenue),
        'ctr': round(clicks / impressions, 4) if impressions else 0.0,
        'cpc': round(cost / clicks, 2) if clicks else 0.0,
        'cpa': (round(cost / conversions, 2)
                if conversions and cost else None),
        'roas': round(revenue / cost, 3) if cost else 0.0,
        'conversionRate': (round(conversions / sessions, 4)
                           if sessions else 0.0),
    }


def _ga4_scenario():
    decisions = [
        _decision(f'calculatedMetrics.{field}', 'number',
                  f'Calculated {label} for Search - Garam Masala Kits',
                  unit=unit, min=low, max=high)
        for field, label, unit, low, high in _GA4_CALC_FIELDS
    ] + [
        _decision('trendChoice', 'single_choice',
                  'What trend do the weekly rows show?',
                  _opts(_GA4_TREND)),
        _decision('diagnosisChoice', 'single_choice',
                  'Why does Search - Generic Spices Broad perform so '
                  'much worse than Search - Garam Masala Kits?',
                  _opts(_GA4_DIAGNOSIS)),
        _decision('optimisationAction', 'single_choice',
                  'What is the best first optimisation step?',
                  _opts(_GA4_OPTIMISATION)),
        _decision('measurementCheck', 'single_choice',
                  'What measurement step should come before moving '
                  'serious budget?', _opts(_GA4_MEASUREMENT)),
    ]
    return _scenario(
        'ga4', 'GA4 Analytics Lab', 9,
        'SpiceRoute Foods, a fictional online store selling spice kits '
        'and festive hampers (average order about ₹900), shares last '
        'month\u2019s GA4-style acquisition report. Read it like an '
        'analyst: calculate the key metrics for the focused search '
        'campaign, spot the trend, diagnose the wasteful campaign and '
        'choose the next step.',
        ['Use the report rows exactly as shown; calculate CTR, CPC, '
         'CPA and ROAS for Search - Garam Masala Kits.',
         'CTR is clicks/impressions as a percentage; CPC is cost/'
         'clicks; CPA is cost/conversions; ROAS is revenue/cost.',
         'Then answer the trend, diagnosis, optimisation and '
         'measurement questions from the same data.'],
        decisions,
        {'business': {'name': 'SpiceRoute Foods',
                      'description': 'Fictional online spice-kit and '
                                     'hamper store, pan-India delivery.'},
         'focusCampaignId': _GA4_FOCUS_ID,
         'reportRows': [
             {'id': r[0], 'channel': r[1], 'campaign': r[2],
              'impressions': r[3], 'clicks': r[4], 'sessions': r[5],
              'cost': r[6], 'conversions': r[7], 'revenue': r[8]}
             for r in _GA4_ROWS],
         'weeklyRows': [dict(w) for w in _GA4_WEEKLY]})


def _ga4_calc_marks(given, actual):
    if actual == 0:
        return 10.0 if given == 0 else 0.0
    error = abs(given - actual) / abs(actual)
    if error <= 0.02:
        return 10.0
    if error <= 0.08:
        return 5.0
    if error <= 0.20:
        return 2.5
    return 0.0


def _ga4_simulate(config):
    config = _cfg(config)
    calc = config.get('calculatedMetrics')
    if not isinstance(calc, dict):
        raise ValueError('calculatedMetrics must be a dict with '
                         'ctrPct, cpc, cpa and roas')
    unknown = set(calc) - {f[0] for f in _GA4_CALC_FIELDS}
    if unknown:
        raise ValueError(f'unknown calculatedMetrics field(s): '
                         f'{sorted(unknown)}')
    given = {field: _number(calc, field, low, high)
             for field, _label, _unit, low, high in _GA4_CALC_FIELDS}
    picks = {}
    for field, rows in (('trendChoice', _GA4_TREND),
                        ('diagnosisChoice', _GA4_DIAGNOSIS),
                        ('optimisationAction', _GA4_OPTIMISATION),
                        ('measurementCheck', _GA4_MEASUREMENT)):
        picks[field] = _choice(config, field, {r[0] for r in rows})

    focus = next(r for r in _GA4_ROWS if r[0] == _GA4_FOCUS_ID)
    fm = _ga4_row_metrics(focus)
    actual = {'ctrPct': fm['ctr'] * 100, 'cpc': fm['cpc'],
              'cpa': fm['cpa'], 'roas': fm['roas']}
    calc_score = sum(_ga4_calc_marks(given[f], actual[f]) for f in actual)
    marks = {field: next(r[2] for r in rows if r[0] == picks[field])
             for field, rows in (('trendChoice', _GA4_TREND),
                                 ('diagnosisChoice', _GA4_DIAGNOSIS),
                                 ('optimisationAction',
                                  _GA4_OPTIMISATION),
                                 ('measurementCheck', _GA4_MEASUREMENT))}
    totals_row = ('totals', 'All channels', 'Total',
                  sum(r[3] for r in _GA4_ROWS), sum(r[4] for r in _GA4_ROWS),
                  sum(r[5] for r in _GA4_ROWS), sum(r[6] for r in _GA4_ROWS),
                  sum(r[7] for r in _GA4_ROWS), sum(r[8] for r in _GA4_ROWS))
    metrics = {'focusCampaign': dict(fm, id=focus[0], campaign=focus[2]),
               'totals': _ga4_row_metrics(totals_row),
               'campaigns': [dict(_ga4_row_metrics(r), id=r[0],
                                  channel=r[1], campaign=r[2])
                             for r in _GA4_ROWS],
               'weeklyTrend': [dict(
                   w, conversionRate=round(
                       w['conversions'] / w['sessions'], 4))
                   for w in _GA4_WEEKLY]}
    explanations = [
        f"Search - Garam Masala Kits: CTR {actual['ctrPct']:.1f}%, "
        f"CPC {_inr(actual['cpc'])}, CPA {_inr(actual['cpa'])}, "
        f"ROAS {actual['roas']:.2f} on {_inr(fm['cost'])} spend.",
        'Search - Generic Spices Broad spent ₹56,100 for 54 conversions '
        '(CPA about ₹1,039, ROAS 0.87): broad generic intent is the '
        'leak, not budget size.',
        'Weekly sessions rose 2,380 to 3,175 while conversions only '
        'moved 112 to 124, so conversion rate fell from about 4.7% to '
        '3.9% even as cost climbed.',
        'Email (CPA about ₹56) and organic search convert cheaply; '
        'growing the list and organic visibility beats buying more '
        'low-intent impressions.',
    ]
    feedback = [
        ('calculatedMetrics', calc_score, 40,
         'Calculated metrics for the focus campaign '
         f"(CTR {actual['ctrPct']:.1f}%, CPC {_inr(actual['cpc'])}, "
         f"CPA {_inr(actual['cpa'])}, ROAS {actual['roas']:.2f}); "
         'full marks need answers within 2%.',
         'analytics_calculations'),
        ('trendIdentification', marks['trendChoice'], 15,
         'Trend: sessions up, conversions flat, conversion rate and '
         'efficiency down.', 'analytics_trends'),
        ('diagnosis', marks['diagnosisChoice'], 20,
         'Diagnosis: broad generic keywords bring low-intent traffic '
         'at a CPA more than double the focused campaign.',
         'analytics_diagnosis'),
        ('optimisation', marks['optimisationAction'], 15,
         'Optimisation: prune the wasteful campaign and move budget '
         'toward focused search and email growth.',
         'analytics_optimisation'),
        ('measurement', marks['measurementCheck'], 10,
         'Measurement: verify purchase events, values and UTMs before '
         'trusting the report for budget moves.',
         'analytics_measurement'),
    ]
    return _result('ga4', feedback, metrics, explanations)


_GA4_FIXTURES = {
    'strong': {
        'calculatedMetrics': {'ctrPct': 6.5, 'cpc': 20, 'cpa': 430,
                              'roas': 2.25},
        'trendChoice': 'trend-sessions-up-cvr-down',
        'diagnosisChoice': 'diag-low-intent-broad',
        'optimisationAction': 'opt-shift-to-focused',
        'measurementCheck': 'meas-verify-events-utm'},
    'average': {
        'calculatedMetrics': {'ctrPct': 6.5, 'cpc': 25, 'cpa': 400,
                              'roas': 1.8},
        'trendChoice': 'trend-everything-growing',
        'diagnosisChoice': 'diag-low-intent-broad',
        'optimisationAction': 'opt-more-impressions',
        'measurementCheck': 'meas-verify-events-utm'},
    'weak': {
        'calculatedMetrics': {'ctrPct': 0.65, 'cpc': 200, 'cpa': 40,
                              'roas': 22.5},
        'trendChoice': 'trend-no-change',
        'diagnosisChoice': 'diag-ctr-too-high',
        'optimisationAction': 'opt-cut-email',
        'measurementCheck': 'meas-sessions-only'},
}


# --- SEO (Module 03) ---------------------------------------------------------
# Student audits a fictional plant store: flags issues that are actually
# present in the observable page facts, picks keywords worth targeting
# (intent/difficulty shown), and groups keywords onto the right pages.

_SEO_PAGES = [
    {'id': 'page-home', 'url': 'https://greennest.example/',
     'title': 'GreenNest - Plants Delivered Across India',
     'metaDescription': 'Healthy indoor, balcony and herb plants with '
                        'care guides and pan-India delivery.',
     'h1s': ['Plants that thrive in Indian homes'],
     'headings': ['Best sellers', 'Shop by space', 'Care guides'],
     'wordCount': 640, 'loadTimeSec': 2.1, 'internalLinksIn': 0,
     'imagesMissingAlt': 0, 'statusCode': 200,
     'canonicalUrl': 'https://greennest.example/',
     'linkedFromHomepage': False},
    {'id': 'page-indoor', 'url': 'https://greennest.example/plants/indoor',
     'title': 'Buy Plants Online | GreenNest',
     'metaDescription': 'Shop indoor plants for low and bright light, '
                        'with pot sizes and care notes.',
     'h1s': ['Indoor plants'],
     'headings': ['Low-light plants', 'Pet-friendly plants'],
     'wordCount': 820, 'loadTimeSec': 2.4, 'internalLinksIn': 14,
     'imagesMissingAlt': 1, 'statusCode': 200,
     'canonicalUrl': 'https://greennest.example/plants/indoor',
     'linkedFromHomepage': True},
    {'id': 'page-outdoor',
     'url': 'https://greennest.example/plants/outdoor',
     'title': 'Buy Plants Online | GreenNest',
     'metaDescription': 'Outdoor and balcony plants for sunny Indian '
                        'balconies and terraces.',
     'h1s': ['Outdoor plants'],
     'headings': ['Sun-loving plants', 'Flowering plants'],
     'wordCount': 760, 'loadTimeSec': 2.6, 'internalLinksIn': 11,
     'imagesMissingAlt': 0, 'statusCode': 200,
     'canonicalUrl': 'https://greennest.example/plants/outdoor',
     'linkedFromHomepage': True},
    {'id': 'page-monstera-care',
     'url': 'https://greennest.example/blog/monstera-care',
     'title': 'Monstera Care Guide',
     'metaDescription': '',
     'h1s': ['Monstera care', 'Watering your monstera'],
     'headings': ['Light', 'Water', 'Feeding'],
     'wordCount': 180, 'loadTimeSec': 1.8, 'internalLinksIn': 6,
     'imagesMissingAlt': 2, 'statusCode': 200,
     'canonicalUrl': 'https://greennest.example/blog/monstera-care',
     'linkedFromHomepage': False},
    {'id': 'page-balcony',
     'url': 'https://greennest.example/plants/balcony',
     'title': 'Balcony Plants for Beginners | GreenNest',
     'metaDescription': 'Easy balcony plants, starter kits and '
                        'seasonal care for small spaces.',
     'h1s': ['Balcony plants for beginners'],
     'headings': ['Starter kits', 'Seasonal picks'],
     'wordCount': 540, 'loadTimeSec': 6.8, 'internalLinksIn': 9,
     'imagesMissingAlt': 14, 'statusCode': 200,
     'canonicalUrl': 'https://greennest.example/plants/balcony',
     'linkedFromHomepage': True},
    {'id': 'page-herbs', 'url': 'https://greennest.example/plants/herbs',
     'title': 'Herb Plants Online | GreenNest',
     'metaDescription': 'Fresh tulsi, mint, curry leaf and other herb '
                        'plants for home kitchens.',
     'h1s': ['Herb plants'],
     'headings': ['Kitchen herbs', 'Ayurvedic herbs'],
     'wordCount': 610, 'loadTimeSec': 2.2, 'internalLinksIn': 0,
     'imagesMissingAlt': 0, 'statusCode': 200,
     'canonicalUrl': 'https://greennest.example/plants',
     'linkedFromHomepage': False},
    {'id': 'page-monstera-product',
     'url': 'https://greennest.example/plants/monstera',
     'title': 'Monstera Plant - Price and Sizes | GreenNest',
     'metaDescription': 'Buy a monstera plant online; sizes, prices, '
                        'delivery and care summary.',
     'h1s': ['Monstera plant'],
     'headings': ['Sizes and prices', 'Care summary'],
     'wordCount': 480, 'loadTimeSec': 2.0, 'internalLinksIn': 12,
     'imagesMissingAlt': 0, 'statusCode': 200,
     'canonicalUrl': 'https://greennest.example/plants/monstera',
     'linkedFromHomepage': True},
    {'id': 'page-spring-offer',
     'url': 'https://greennest.example/offers/spring',
     'title': 'Spring Offer',
     'metaDescription': 'Spring plant offers.',
     'h1s': ['Spring offer'],
     'headings': [],
     'wordCount': 90, 'loadTimeSec': 1.2, 'internalLinksIn': 3,
     'imagesMissingAlt': 0, 'statusCode': 404,
     'canonicalUrl': 'https://greennest.example/offers/spring',
     'linkedFromHomepage': True},
]
_SEO_SITE_FACTS = {
    'https': True,
    'robotsTxt': 'Allows all crawlers; sitemap submitted',
    'sitemapPresent': True,
    'languages': ['en-IN'],
    'business': 'Sells live plants only (no artificial plants, no '
                'wholesale, no courses), retail customers in India.',
}
# (id, label) public; truth set below never leaves the server.
_SEO_ISSUES = [
    ('issue-duplicate-titles', 'Duplicate page titles on different pages'),
    ('issue-missing-meta', 'A page with no meta description'),
    ('issue-thin-content', 'Thin content (very low word count) on a '
                           'guide page'),
    ('issue-multiple-h1', 'A page with more than one H1 heading'),
    ('issue-slow-page', 'A very slow page (over 5 seconds)'),
    ('issue-missing-alt', 'Many images missing alt text'),
    ('issue-broken-linked-page', 'A 404 page still linked from the '
                                 'homepage'),
    ('issue-orphan-page', 'An orphan page with no internal links in'),
    ('issue-wrong-canonical', 'A canonical URL pointing at a different '
                              'page'),
    ('issue-no-https', 'The site does not use HTTPS'),
    ('issue-robots-blocked', 'Robots.txt blocks search engines'),
    ('issue-missing-sitemap', 'No XML sitemap'),
    ('issue-missing-hreflang', 'Missing hreflang for other languages'),
    ('issue-no-schema', 'No product schema markup anywhere'),
]
_SEO_TRUE_ISSUES = {
    'issue-duplicate-titles', 'issue-missing-meta', 'issue-thin-content',
    'issue-multiple-h1', 'issue-slow-page', 'issue-missing-alt',
    'issue-broken-linked-page', 'issue-orphan-page',
    'issue-wrong-canonical',
}
# (id, text, monthlySearches, intent, difficulty 0-100, hidden value)
_SEO_KEYWORDS = [
    ('kw-buy-indoor-plants', 'buy indoor plants online', 8100,
     'transactional', 42, 10),
    ('kw-monstera-price', 'monstera plant price india', 3600,
     'transactional', 35, 9),
    ('kw-balcony-beginners', 'balcony plants for beginners', 2900,
     'commercial', 28, 7),
    ('kw-monstera-care', 'how to care for monstera', 6600,
     'informational', 30, 6),
    ('kw-buy-herb-plants', 'buy herb plants online', 2400,
     'transactional', 31, 9),
    ('kw-air-purifying', 'best air purifying plants', 4400,
     'commercial', 45, 8),
    ('kw-succulents', 'succulents online india', 3900,
     'transactional', 38, 9),
    ('kw-free-plants', 'free plants near me', 1900, 'informational',
     18, 1),
    ('kw-wholesale-nursery', 'wholesale nursery plants bulk', 1300,
     'commercial', 25, 2),
    ('kw-nursery-jobs', 'plant nursery jobs', 900, 'informational',
     12, 0),
    ('kw-artificial-plants', 'buy artificial plants online', 5400,
     'transactional', 48, 2),
    ('kw-gardening-course', 'gardening course online', 2900,
     'informational', 33, 1),
]
_SEO_MAX_KEYWORDS = 5
# Keyword -> page grouping truth (one page per keyword, no cannibalising).
_SEO_GROUPING = {
    'kw-buy-indoor-plants': 'page-indoor',
    'kw-monstera-price': 'page-monstera-product',
    'kw-balcony-beginners': 'page-balcony',
    'kw-buy-herb-plants': 'page-herbs',
}


def _seo_scenario():
    decisions = [
        _decision('issueIds', 'multi_choice',
                  'Which SEO issues are actually present on this site? '
                  'Select every issue you can evidence from the page '
                  'facts.', _opts(_SEO_ISSUES)),
        _decision('keywordIds', 'multi_choice',
                  f'Choose up to {_SEO_MAX_KEYWORDS} keywords worth '
                  'targeting for this business.',
                  [{'id': k[0], 'label': k[1],
                    'monthlySearches': k[2], 'intent': k[3],
                    'difficulty': k[4]} for k in _SEO_KEYWORDS],
                  maxSelections=_SEO_MAX_KEYWORDS),
        _decision('keywordPageAssignments', 'mapping',
                  'Assign each listed keyword to the one page that '
                  'should target it.',
                  keys=sorted(_SEO_GROUPING),
                  keyLabels={k[0]: k[1] for k in _SEO_KEYWORDS
                             if k[0] in _SEO_GROUPING},
                  valueOptions=[{'id': p['id'], 'label': p['url']}
                                for p in _SEO_PAGES]),
    ]
    return _scenario(
        'seo', 'SEO Site Audit', 3,
        'GreenNest is a fictional online store selling live indoor, '
        'balcony and herb plants across India. Its organic traffic has '
        'stalled. Audit the page facts, flag the issues that are '
        'really there, choose keywords a retail live-plant store can '
        'win, and group each keyword onto one page.',
        ['Judge issues only from the observable page facts and site '
         'facts shown - do not assume problems you cannot see.',
         f'Pick at most {_SEO_MAX_KEYWORDS} keywords; balance search '
         'volume, intent and difficulty against what GreenNest sells.',
         'Give each grouping keyword exactly one target page whose '
         'topic matches the search intent.'],
        decisions,
        {'business': {'name': 'GreenNest',
                      'description': 'Fictional live-plant online store, '
                                     'retail customers in India.'},
         'siteFacts': copy.deepcopy(_SEO_SITE_FACTS),
         'pages': copy.deepcopy(_SEO_PAGES)})


def _seo_simulate(config):
    config = _cfg(config)
    issue_ids = _choices(config, 'issueIds',
                         {i[0] for i in _SEO_ISSUES}, minimum=0)
    keyword_ids = _choices(config, 'keywordIds',
                           {k[0] for k in _SEO_KEYWORDS}, minimum=1,
                           maximum=_SEO_MAX_KEYWORDS)
    assignments = config.get('keywordPageAssignments')
    if not isinstance(assignments, dict):
        raise ValueError('keywordPageAssignments must be a dict of '
                         'keywordId -> pageId')
    page_ids = {p['id'] for p in _SEO_PAGES}
    for kid, pid in assignments.items():
        if kid not in _SEO_GROUPING:
            raise ValueError(f'keywordPageAssignments has unexpected '
                             f'keyword id: {kid!r}')
        if pid not in page_ids:
            raise ValueError(f'unknown page id in '
                             f'keywordPageAssignments: {pid!r}')
    missing = set(_SEO_GROUPING) - set(assignments)
    if missing:
        raise ValueError(f'keywordPageAssignments is missing: '
                         f'{sorted(missing)}')

    found = set(issue_ids) & _SEO_TRUE_ISSUES
    false_positives = set(issue_ids) - _SEO_TRUE_ISSUES
    precision = len(found) / len(issue_ids) if issue_ids else 0.0
    recall = len(found) / len(_SEO_TRUE_ISSUES)
    f1 = (2 * precision * recall / (precision + recall)
          if precision + recall else 0.0)
    issue_score = 40 * f1

    kw_by_id = {k[0]: k for k in _SEO_KEYWORDS}
    best = sum(sorted((k[5] for k in _SEO_KEYWORDS), reverse=True)
               [:_SEO_MAX_KEYWORDS])
    keyword_score = 30 * sum(kw_by_id[k][5] for k in keyword_ids) / best

    matched = sum(1 for kid, pid in _SEO_GROUPING.items()
                  if assignments[kid] == pid)
    grouping_score = 30 * matched / len(_SEO_GROUPING)

    metrics = {
        'issuesSelected': len(issue_ids),
        'issuesConfirmed': len(found),
        'falsePositives': len(false_positives),
        'keywordsSelected': len(keyword_ids),
        'keywordMonthlySearches': sum(kw_by_id[k][2]
                                      for k in keyword_ids),
        'avgKeywordDifficulty': round(
            sum(kw_by_id[k][4] for k in keyword_ids) / len(keyword_ids),
            1),
        'assignmentsMatched': matched,
        'assignmentsTotal': len(_SEO_GROUPING),
    }
    explanations = [
        f'You confirmed {len(found)} of {len(_SEO_TRUE_ISSUES)} real '
        f'issues with {len(false_positives)} false alarm(s); precision '
        'and recall both matter in an audit.',
        'Real problems include duplicate titles (indoor/outdoor), the '
        'missing meta description and thin, double-H1 monstera guide, '
        'the 6.8s balcony page with 14 images missing alt text, the '
        'homepage-linked 404, and the orphaned herbs page whose '
        'canonical points elsewhere.',
        'HTTPS, robots.txt and the sitemap are healthy, and a single '
        'en-IN site does not need hreflang - flagging those wastes '
        'developer time.',
        'Transactional, retail, live-plant keywords (buy indoor '
        'plants, monstera price, herb plants, succulents) beat free, '
        'jobs, wholesale, course and artificial-plant searches this '
        'business cannot serve.',
    ]
    feedback = [
        ('issueAudit', issue_score, 40,
         f'{len(found)}/{len(_SEO_TRUE_ISSUES)} real issues found, '
         f'{len(false_positives)} false positive(s).',
         'seo_technical_audit'),
        ('keywordSelection', keyword_score, 30,
         'Keyword picks judged on intent fit for a retail live-plant '
         'store, volume and difficulty.', 'seo_keyword_research'),
        ('keywordGrouping', grouping_score, 30,
         f'{matched}/{len(_SEO_GROUPING)} keywords grouped onto the '
         'page matching their intent; one page per keyword avoids '
         'cannibalisation.', 'seo_content_mapping'),
    ]
    return _result('seo', feedback, metrics, explanations)


_SEO_FIXTURES = {
    'strong': {
        'issueIds': sorted(_SEO_TRUE_ISSUES - {'issue-multiple-h1'}),
        'keywordIds': ['kw-buy-indoor-plants', 'kw-monstera-price',
                       'kw-buy-herb-plants', 'kw-succulents',
                       'kw-air-purifying'],
        'keywordPageAssignments': dict(_SEO_GROUPING)},
    'average': {
        'issueIds': ['issue-duplicate-titles', 'issue-missing-meta',
                     'issue-slow-page', 'issue-missing-alt',
                     'issue-broken-linked-page', 'issue-no-https',
                     'issue-missing-sitemap'],
        'keywordIds': ['kw-buy-indoor-plants', 'kw-monstera-care',
                       'kw-balcony-beginners', 'kw-artificial-plants',
                       'kw-free-plants'],
        'keywordPageAssignments': {
            'kw-buy-indoor-plants': 'page-indoor',
            'kw-monstera-price': 'page-monstera-care',
            'kw-balcony-beginners': 'page-balcony',
            'kw-buy-herb-plants': 'page-home'}},
    'weak': {
        'issueIds': ['issue-slow-page', 'issue-no-https',
                     'issue-robots-blocked', 'issue-missing-sitemap',
                     'issue-missing-hreflang'],
        'keywordIds': ['kw-free-plants', 'kw-nursery-jobs',
                       'kw-gardening-course', 'kw-wholesale-nursery',
                       'kw-artificial-plants'],
        'keywordPageAssignments': {
            'kw-buy-indoor-plants': 'page-home',
            'kw-monstera-price': 'page-monstera-care',
            'kw-balcony-beginners': 'page-outdoor',
            'kw-buy-herb-plants': 'page-indoor'}},
}


# --- Meta Ads (Module 07) ----------------------------------------------------
# Student builds a fictional Meta campaign: objective, audience, creative,
# placements, budget/bidding, landing page and tracking. Results are a
# closed-form funnel capped by budget and audience size.

_META_AOV = 799
_META_ASSIGNED_BUDGET = 30000
# (id, label, marks/10, ctr multiplier, cvr multiplier)
_META_OBJECTIVES = [
    ('sales', 'Sales (purchases)', 10, 1.00, 1.00),
    ('leads', 'Leads (form submissions)', 5, 0.98, 0.70),
    ('traffic', 'Traffic (link clicks)', 3, 1.18, 0.45),
    ('engagement', 'Engagement (likes/comments)', 2, 0.85, 0.30),
    ('awareness', 'Awareness (reach)', 1, 0.70, 0.22),
]
# (id, label, marks/15, audience size, cpm, ctr mult, cvr mult, mismatch?)
_META_AUDIENCES = [
    ('aud-interest-skincare',
     'Women 25-44, India, interested in skincare and beauty brands',
     14, 4200000, 185, 1.15, 1.10, False),
    ('aud-lookalike-purchasers',
     '1% lookalike of past purchasers (seed list available)',
     15, 1800000, 215, 1.20, 1.25, False),
    ('aud-website-visitors',
     'Website visitors, last 180 days (retargeting)',
     12, 85000, 260, 1.45, 1.60, False),
    ('aud-broad-women', 'Women 25-44, India, no interests (broad)',
     9, 38000000, 140, 0.90, 0.80, False),
    ('aud-all-india', 'Everyone 18-65+, all India, no narrowing',
     4, 290000000, 95, 0.62, 0.45, False),
    ('aud-gaming-men',
     'Men 18-24 interested in gaming and esports',
     0, 9500000, 110, 0.45, 0.18, True),
]
# (id, label, marks/20, ctr mult, cvr mult, misleading?)
_META_CREATIVES = [
    ('cr-ugc-demo',
     'UGC-style 30s video: customer applies the serum, shows texture '
     'and 4-week routine, honest expectations', 19, 1.35, 1.12, False),
    ('cr-before-after',
     'Before/after carousel with same lighting, timeframe and '
     '“results vary” disclaimer', 17, 1.22, 1.08, False),
    ('cr-studio-product',
     'Studio product photo on a pastel background with price badge',
     12, 0.95, 0.95, False),
    ('cr-text-offer',
     'Text-only graphic: “50% OFF TODAY” in large letters',
     7, 0.75, 0.80, False),
    ('cr-guaranteed-claim',
     '“Guaranteed fair, spotless skin in 7 days - doctors don’t want '
     'you to know this trick!”', 0, 1.45, 0.55, True),
]
# (id, label, marks share, ctr mult, cpm mult)
_META_PLACEMENTS = [
    ('pl-instagram-reels', 'Instagram Reels', 4, 1.30, 1.05),
    ('pl-instagram-feed', 'Instagram Feed', 3, 1.10, 1.00),
    ('pl-facebook-feed', 'Facebook Feed', 3, 1.00, 0.95),
    ('pl-facebook-reels', 'Facebook Reels / in-stream video', 2, 1.12,
     0.92),
    ('pl-messenger', 'Messenger inbox', 1, 0.55, 0.80),
    ('pl-audience-network', 'Audience Network (third-party apps)', 0,
     0.70, 0.62),
]
# (id, label, marks/8, cpm mult, cvr mult)
_META_BIDDING = [
    ('bid-lowest-cost', 'Lowest cost (no cap), optimise for purchases',
     8, 1.00, 1.08),
    ('bid-cost-cap', 'Cost cap near target CPA, optimise for purchases',
     7, 1.03, 1.02),
    ('bid-bid-cap', 'Strict bid cap well below market rates',
     3, 0.85, 0.80),
    ('bid-optimise-clicks', 'Optimise delivery for link clicks',
     2, 0.90, 0.55),
]
# (id, label, marks/8, cvr mult)
_META_LANDING = [
    ('lp-product-page',
     'Serum product page: price, reviews, ingredients, clear buy '
     'button, fast mobile load', 8, 1.15),
    ('lp-homepage', 'Store homepage with all product categories',
     5, 0.78),
    ('lp-whatsapp', 'WhatsApp chat with the support team', 4, 0.62),
    ('lp-blog', 'Blog article: “10 skincare myths” (no buy button)',
     1, 0.30),
]


def _meta_scenario():
    decisions = [
        _decision('objective', 'single_choice', 'Campaign objective',
                  _opts(_META_OBJECTIVES)),
        _decision('audienceId', 'single_choice', 'Audience',
                  _opts(_META_AUDIENCES)),
        _decision('creativeId', 'single_choice', 'Ad creative',
                  _opts(_META_CREATIVES)),
        _decision('placementIds', 'multi_choice', 'Placements',
                  _opts(_META_PLACEMENTS)),
        _decision('monthlyBudget', 'number',
                  'Monthly budget (assigned budget ₹30,000)',
                  unit='INR', min=500, max=100000),
        _decision('biddingStrategy', 'single_choice',
                  'Bidding / delivery optimisation',
                  _opts(_META_BIDDING)),
        _decision('landingPageId', 'single_choice', 'Landing page',
                  _opts(_META_LANDING)),
        _decision('trackingEnabled', 'boolean',
                  'Meta Pixel + Conversions API installed and purchase '
                  'event verified?'),
    ]
    return _scenario(
        'meta_ads', 'Meta Ads Campaign Builder', 7,
        'GlowKart, a fictional skincare brand, sells a vitamin C serum '
        'for ₹799 and wants profitable purchases, not vanity metrics. '
        'You have an assigned monthly budget of ₹30,000, a purchaser '
        'seed list for lookalikes, and website visitor data. Build the '
        'campaign: objective, audience, creative, placements, budget, '
        'bidding, landing page and tracking.',
        ['Match the objective and audience to the purchase goal.',
         'Creative must stop the scroll without claims the brand '
         'cannot prove.',
         'Spend is capped by your budget and by audience size; a tiny '
         'retargeting pool cannot absorb a large budget.',
         'Conversion optimisation needs verified purchase tracking.'],
        decisions,
        {'business': {'name': 'GlowKart',
                      'description': 'Fictional skincare brand; vitamin '
                                     'C serum at ₹799, sold online in '
                                     'India to women roughly 25-44.'},
         'assignedMonthlyBudget': _META_ASSIGNED_BUDGET,
         'averageOrderValue': _META_AOV})


def _meta_simulate(config):
    config = _cfg(config)
    objective = _choice(config, 'objective',
                        {o[0] for o in _META_OBJECTIVES})
    audience_id = _choice(config, 'audienceId',
                          {a[0] for a in _META_AUDIENCES})
    creative_id = _choice(config, 'creativeId',
                          {c[0] for c in _META_CREATIVES})
    placement_ids = _choices(config, 'placementIds',
                             {p[0] for p in _META_PLACEMENTS})
    budget = _number(config, 'monthlyBudget', 500, 100000)
    bidding_id = _choice(config, 'biddingStrategy',
                         {b[0] for b in _META_BIDDING})
    landing_id = _choice(config, 'landingPageId',
                         {lp[0] for lp in _META_LANDING})
    tracking = _bool(config, 'trackingEnabled')

    obj = next(o for o in _META_OBJECTIVES if o[0] == objective)
    aud = next(a for a in _META_AUDIENCES if a[0] == audience_id)
    cre = next(c for c in _META_CREATIVES if c[0] == creative_id)
    places = [p for p in _META_PLACEMENTS if p[0] in placement_ids]
    bid = next(b for b in _META_BIDDING if b[0] == bidding_id)
    land = next(lp for lp in _META_LANDING if lp[0] == landing_id)

    critical = []
    if not tracking:
        critical.append('No verified purchase tracking (Pixel/CAPI): '
                        'Meta cannot optimise for purchases and results '
                        'cannot be measured.')
    if aud[7] and objective in ('sales', 'leads'):
        critical.append('Audience-objective mismatch: this audience has '
                        'no plausible interest in the product, so a '
                        'purchase/lead objective cannot work.')
    if cre[5]:
        critical.append('Misleading creative: guaranteed-results '
                        'claims the brand cannot prove risk ad '
                        'rejection and destroy trust.')

    place_ctr = sum(p[3] for p in places) / len(places)
    place_cpm = sum(p[4] for p in places) / len(places)
    cpm = aud[4] * place_cpm * bid[3]
    budget_impressions = budget / cpm * 1000
    # Frequency ceiling: a pool cannot usefully absorb >3 impressions
    # per person in the month, so small pools cap delivery (and spend).
    impressions = int(round(min(budget_impressions, aud[3] * 3)))
    cost = round(min(budget, impressions / 1000 * cpm), 2)
    reach = int(round(min(aud[3], impressions / 1.9)))
    ctr = min(0.06, 0.010 * obj[3] * aud[5] * cre[3] * place_ctr)
    clicks = int(round(impressions * ctr))
    cvr = 0.030 * obj[4] * aud[6] * cre[4] * land[3] * bid[4]
    if not tracking:
        cvr *= 0.72        # delivery optimises blind
    conversions = int(round(clicks * cvr))
    revenue = round(float(conversions * _META_AOV), 2)
    metrics = {
        'impressions': impressions, 'reach': reach,
        'frequency': round(impressions / reach, 2) if reach else 0.0,
        'clicks': clicks,
        'ctr': round(clicks / impressions, 4) if impressions else 0.0,
        'cpm': round(cpm, 2),
        'cpc': round(cost / clicks, 2) if clicks else 0.0,
        'cost': cost, 'conversions': conversions,
        'conversionRate': (round(conversions / clicks, 4)
                           if clicks else 0.0),
        'cpa': (round(cost / conversions, 2)
                if conversions and cost else None),
        'revenue': revenue,
        'roas': round(revenue / cost, 3) if cost else 0.0,
    }

    placement_score = min(10.0, sum(p[2] for p in places)
                          * (1.0 if len(places) <= 4 else 0.8))
    budget_score = 7.0
    if budget > _META_ASSIGNED_BUDGET:
        budget_score = max(1.0, 7.0 - 6.0 * (budget
                                             / _META_ASSIGNED_BUDGET
                                             - 1.0))
    elif budget < _META_ASSIGNED_BUDGET * 0.4:
        budget_score = 4.0
    roas = metrics['roas']
    performance = (15.0 if roas >= 2.5 else 12.0 if roas >= 2.0 else
                   9.0 if roas >= 1.5 else 6.0 if roas >= 1.0 else
                   3.0 if roas >= 0.5 else 0.0)
    explanations = [
        f"Simulated month: {impressions:,} impressions reaching "
        f"{reach:,} people, {clicks:,} clicks "
        f"(CTR {metrics['ctr'] * 100:.2f}%, CPC "
        f"{_inr(metrics['cpc'])}), costing {_inr(cost)} of the "
        f"{_inr(budget)} budget.",
        (f"{conversions} purchases produced {_inr(revenue)} revenue "
         f"(ROAS {roas:.2f}, CPA {_inr(metrics['cpa'])})."
         if conversions else
         'No purchases were simulated; check audience fit, objective, '
         'landing page and tracking.'),
    ]
    if cost < budget * 0.85:
        explanations.append(
            'Budget unspent: the audience pool is too small to absorb '
            'the budget without excessive frequency. Pair retargeting '
            'with a prospecting audience.')
    if budget > _META_ASSIGNED_BUDGET:
        explanations.append(
            f'Budget {_inr(budget)} exceeds the assigned '
            f'{_inr(_META_ASSIGNED_BUDGET)}; overspending is penalised '
            'even when results look good.')
    feedback = [
        ('objectiveAudienceFit', obj[2] + aud[2], 25,
         'Objective plus audience fit for profitable serum purchases.',
         'meta_audience_targeting'),
        ('creative', cre[2], 20,
         'Creative judged on scroll-stopping power and honest claims.',
         'meta_creative'),
        ('placements', placement_score, 10,
         'Placements where this audience actually watches and shops '
         'beat cheap, low-attention inventory.', 'meta_placements'),
        ('budgetBidding', budget_score + bid[2], 15,
         'Budget discipline against the assigned ₹30,000 and bidding '
         'that optimises for purchases.', 'meta_budget_bidding'),
        ('landingTracking', land[2] + (7 if tracking else 0), 15,
         'Landing-page match plus verified purchase tracking.',
         'meta_tracking'),
        ('performance', performance, 15,
         f'Simulated ROAS {roas:.2f}; 2.5+ is strong for this product, '
         'below 1.0 loses money before product costs.',
         'meta_optimisation'),
    ]
    return _result('meta_ads', feedback, metrics, explanations, critical)


_META_FIXTURES = {
    'strong': {
        'objective': 'sales', 'audienceId': 'aud-lookalike-purchasers',
        'creativeId': 'cr-ugc-demo',
        'placementIds': ['pl-instagram-reels', 'pl-instagram-feed',
                         'pl-facebook-feed'],
        'monthlyBudget': 30000, 'biddingStrategy': 'bid-lowest-cost',
        'landingPageId': 'lp-product-page', 'trackingEnabled': True},
    'average': {
        'objective': 'traffic', 'audienceId': 'aud-broad-women',
        'creativeId': 'cr-studio-product',
        'placementIds': ['pl-facebook-feed', 'pl-instagram-feed'],
        'monthlyBudget': 20000, 'biddingStrategy': 'bid-cost-cap',
        'landingPageId': 'lp-homepage', 'trackingEnabled': True},
    'weak': {
        'objective': 'sales', 'audienceId': 'aud-gaming-men',
        'creativeId': 'cr-guaranteed-claim',
        'placementIds': ['pl-audience-network'],
        'monthlyBudget': 60000,
        'biddingStrategy': 'bid-optimise-clicks',
        'landingPageId': 'lp-blog', 'trackingEnabled': False},
}


# --- Social content (Module 05, covers Module 04 content) --------------------
# Student plans a fictional café's organic social: platform mix, content
# pillars, a 7-day calendar of post types, caption, CTA and hashtags.

_DAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
# (id, label, marks/20 pool, monthly reach base)
_SOCIAL_PLATFORMS = [
    ('pf-instagram', 'Instagram (Reels, posts, Stories)', 8, 42000),
    ('pf-facebook', 'Facebook page and local groups', 5, 26000),
    ('pf-youtube-shorts', 'YouTube Shorts', 5, 30000),
    ('pf-whatsapp', 'WhatsApp Channel for regulars', 4, 9000),
    ('pf-pinterest', 'Pinterest boards', 2, 7000),
    ('pf-x', 'X (Twitter)', 1, 6000),
    ('pf-linkedin', 'LinkedIn company page', 0, 4000),
]
# (id, label, marks/15 pool)
_SOCIAL_PILLARS = [
    ('pillar-education', 'Education: brewing tips and bean stories', 5),
    ('pillar-community', 'Community: regulars, staff, neighbourhood', 4),
    ('pillar-product', 'Product: menu, new bakes, seasonal drinks', 4),
    ('pillar-behind-scenes', 'Behind the scenes: roasting and prep', 3),
    ('pillar-offers', 'Offers and events', 2),
    ('pillar-entertainment', 'Entertainment: trends and humour', 2),
    ('pillar-job-posts', 'Job vacancies and supplier notices', 0),
    ('pillar-competitor', 'Posts criticising rival cafés', 0),
]
# (id, label, quality 0..1, engagement multiplier)
_SOCIAL_POST_TYPES = [
    ('post-reel-tutorial', 'Reel: 30-second brewing tutorial', 0.95, 1.45),
    ('post-carousel-tips', 'Carousel: 5 tips people can save', 0.90, 1.25),
    ('post-customer-story', 'Customer story / regular of the week',
     0.88, 1.20),
    ('post-behind-scenes', 'Behind-the-scenes video or photos', 0.82,
     1.10),
    ('post-live-qa', 'Live Q&A with the head barista', 0.80, 1.15),
    ('post-offer', 'Offer / event announcement', 0.68, 0.85),
    ('post-product-photo', 'Product photo with price', 0.62, 0.80),
    ('post-meme', 'Trending meme adapted for coffee lovers', 0.58, 1.05),
    ('post-text-update', 'Text-only update (“Open today!”)', 0.30, 0.45),
    ('post-rest', 'Rest day - no post', 0.0, 0.0),
]
# (id, label, marks/15, engagement mult, misleading?)
_SOCIAL_CAPTIONS = [
    ('cap-hook-question',
     'Hook first line, short story, ends with a question readers can '
     'answer', 14, 1.25, False),
    ('cap-story',
     'Warm story about the people/beans behind today’s post', 12,
     1.12, False),
    ('cap-generic', '“Visit us today! Best café in town.”', 5, 0.80,
     False),
    ('cap-hashtag-wall',
     'Two words followed by 30 generic hashtags', 3, 0.70, False),
    ('cap-free-forever',
     '“FREE coffee forever for everyone who follows us!” (not true)',
     0, 1.30, True),
]
# (id, label, marks/8, lead mult)
_SOCIAL_CTAS = [
    ('cta-save-share', '“Save this for your next brew and share it '
                       'with a coffee friend”', 8, 1.10),
    ('cta-comment', '“Tell us your order in the comments”', 7, 1.05),
    ('cta-order-link', '“Order ahead - link in bio”', 7, 1.35),
    ('cta-none', 'No call to action', 2, 0.80),
    ('cta-follow-for-follow', '“Follow for follow - we follow back!”',
     0, 0.70),
]
# (id, label, marks/7, reach mult)
_SOCIAL_HASHTAGS = [
    ('hash-local-niche',
     '8-12 local + niche tags (#PuneCafes, #SpecialtyCoffeeIndia, '
     'neighbourhood tags)', 7, 1.18),
    ('hash-branded-local', 'Branded tag plus a few local tags', 6, 1.10),
    ('hash-generic-spam', '30 generic tags (#love #instagood #food)',
     2, 0.92),
    ('hash-none', 'No hashtags at all', 2, 0.95),
    ('hash-competitor', 'Rival cafés’ branded hashtags', 0, 0.88),
]


def _social_scenario():
    decisions = [
        _decision('platformIds', 'multi_choice',
                  'Platform mix (choose where this café’s customers '
                  'actually are)', _opts(_SOCIAL_PLATFORMS)),
        _decision('pillarIds', 'multi_choice',
                  'Content pillars for the month',
                  _opts(_SOCIAL_PILLARS)),
        _decision('calendar', 'mapping',
                  'One post type for each day of the week '
                  '(mon-sun); rest days are allowed',
                  keys=list(_DAYS),
                  valueOptions=_opts(_SOCIAL_POST_TYPES)),
        _decision('captionId', 'single_choice', 'Caption style',
                  _opts(_SOCIAL_CAPTIONS)),
        _decision('ctaId', 'single_choice', 'Call to action',
                  _opts(_SOCIAL_CTAS)),
        _decision('hashtagSetId', 'single_choice', 'Hashtag approach',
                  _opts(_SOCIAL_HASHTAGS)),
    ]
    return _scenario(
        'social_content', 'Social Content Calendar Studio', 5,
        'BrewNest Café is a fictional neighbourhood café in Pune '
        'selling specialty coffee and bakes to students, remote '
        'workers and local families. Plan one repeatable week of '
        'organic content (Module 04 content craft inside Module 05 '
        'social): platforms, pillars, a 7-day calendar, caption, CTA '
        'and hashtags. The goal is reach that turns into regulars, '
        'not empty followers.',
        ['Pick platforms this local, visual, consumer business can '
         'sustain - more is not always better.',
         'Balance pillars so the feed teaches, connects and sells '
         'without becoming an offers noticeboard.',
         'Vary post types across the week and keep a sustainable '
         'rhythm; repeating one format daily fatigues the audience.',
         'Captions and CTAs must be honest and give readers a reason '
         'to save, share, comment or visit.'],
        decisions,
        {'business': {'name': 'BrewNest Café',
                      'description': 'Fictional Pune neighbourhood café; '
                                     'specialty coffee and bakes for '
                                     'students, remote workers and '
                                     'families.'},
         'days': list(_DAYS)})


def _social_simulate(config):
    config = _cfg(config)
    platform_ids = _choices(config, 'platformIds',
                            {p[0] for p in _SOCIAL_PLATFORMS})
    pillar_ids = _choices(config, 'pillarIds',
                          {p[0] for p in _SOCIAL_PILLARS})
    calendar = config.get('calendar')
    if not isinstance(calendar, dict):
        raise ValueError('calendar must be a dict of day -> postTypeId '
                         'for mon-sun')
    if set(calendar) != set(_DAYS):
        raise ValueError(f'calendar must have exactly the days '
                         f'{_DAYS}; got {sorted(calendar)}')
    post_by_id = {p[0]: p for p in _SOCIAL_POST_TYPES}
    for day, post_id in calendar.items():
        if post_id not in post_by_id:
            raise ValueError(f'unknown post type id for {day}: '
                             f'{post_id!r}')
    caption_id = _choice(config, 'captionId',
                         {c[0] for c in _SOCIAL_CAPTIONS})
    cta_id = _choice(config, 'ctaId', {c[0] for c in _SOCIAL_CTAS})
    hashtag_id = _choice(config, 'hashtagSetId',
                         {h[0] for h in _SOCIAL_HASHTAGS})

    platforms = [p for p in _SOCIAL_PLATFORMS if p[0] in platform_ids]
    pillars = [p for p in _SOCIAL_PILLARS if p[0] in pillar_ids]
    caption = next(c for c in _SOCIAL_CAPTIONS if c[0] == caption_id)
    cta = next(c for c in _SOCIAL_CTAS if c[0] == cta_id)
    hashtags = next(h for h in _SOCIAL_HASHTAGS if h[0] == hashtag_id)
    posts = [post_by_id[calendar[d]] for d in _DAYS]
    active = [p for p in posts if p[0] != 'post-rest']

    critical = []
    if caption[4]:
        critical.append('Misleading caption: promising free coffee '
                        'forever that the café will not honour breaks '
                        'trust and platform rules.')

    platform_score = min(20.0, sum(p[2] for p in platforms)
                         * (1.0 if len(platforms) <= 4 else 0.75))
    pillar_score = min(15.0, sum(p[2] for p in pillars)
                       * (1.0 if len(pillars) <= 5 else 0.8))
    if active:
        avg_quality = sum(p[2] for p in active) / len(active)
        avg_engagement = sum(p[3] for p in active) / len(active)
    else:
        avg_quality = avg_engagement = 0.0
    variety = len({p[0] for p in active})
    consistency = {5: 5.0, 6: 5.0, 4: 3.5, 7: 3.0, 3: 2.0}.get(
        len(active), 1.0 if active else 0.0)
    calendar_score = (15 * avg_quality + 5 * min(variety / 5, 1.0)
                      + consistency)

    # Four-week projection: platform reach pools overlap, so each extra
    # platform adds less; quality/caption/hashtags scale discovery.
    reach_base = sum(p[3] * (0.72 ** i)
                     for i, p in enumerate(sorted(
                         platforms, key=lambda p: -p[3])))
    weekly_factor = (0.35 + 0.65 * avg_quality) * min(len(active), 6) / 6
    reach = int(round(reach_base * weekly_factor * hashtags[3]))
    engagement_rate = min(0.12, 0.028 * avg_engagement * caption[3])
    engagements = int(round(reach * engagement_rate))
    followers = int(round(engagements * 0.16
                          * (1.15 if cta[0] == 'cta-save-share'
                             else 1.0)))
    leads = int(round(engagements * 0.045 * cta[3]))
    metrics = {
        'projectedReach4Weeks': reach,
        'engagements': engagements,
        'engagementRate': round(engagements / reach, 4) if reach else 0.0,
        'followersGained': followers,
        'leads': leads,
        'postsPerWeek': len(active),
        'uniquePostTypes': variety,
    }
    performance = (10.0 if reach >= 45000 and leads >= 60 else
                   8.0 if reach >= 30000 else 6.0 if reach >= 18000 else
                   4.0 if reach >= 9000 else 2.0 if reach >= 3000
                   else 0.0)
    explanations = [
        f'Projected 4 weeks: {reach:,} reach, {engagements:,} '
        f'engagements ({metrics["engagementRate"] * 100:.1f}% of '
        f'reach), about {followers:,} new followers and {leads} '
        'leads (order-ahead taps, direction requests, enquiries).',
        f'{len(active)} post(s) a week across {variety} format(s) on '
        f'{len(platforms)} platform(s); sustainable variety beats '
        'daily repetition of one format.',
    ]
    if len(platforms) > 4:
        explanations.append(
            'Spreading a small café team over more than four platforms '
            'usually dilutes quality everywhere; master fewer first.')
    if not active:
        explanations.append('A calendar of rest days publishes '
                            'nothing, so nothing can grow.')
    feedback = [
        ('platformMix', platform_score, 20,
         'Platforms matched to a local consumer café audience.',
         'social_platform_strategy'),
        ('contentPillars', pillar_score, 15,
         'Pillars that teach, connect and sell in balance.',
         'content_pillars'),
        ('calendar', calendar_score, 25,
         'Calendar judged on post quality, format variety and a '
         'sustainable weekly rhythm.', 'content_calendar'),
        ('caption', caption[2], 15,
         'Caption craft: hook, story, honesty and a reason to reply.',
         'content_copywriting'),
        ('ctaHashtags', cta[2] + hashtags[2], 15,
         'CTA plus discoverability without spam tactics.',
         'social_engagement'),
        ('performance', performance, 10,
         'Projected reach and leads over four weeks.',
         'social_analytics'),
    ]
    return _result('social_content', feedback, metrics, explanations,
                   critical)


_SOCIAL_FIXTURES = {
    'strong': {
        'platformIds': ['pf-instagram', 'pf-facebook',
                        'pf-youtube-shorts'],
        'pillarIds': ['pillar-education', 'pillar-community',
                      'pillar-product', 'pillar-behind-scenes'],
        'calendar': {'mon': 'post-carousel-tips',
                     'tue': 'post-reel-tutorial',
                     'wed': 'post-customer-story',
                     'thu': 'post-behind-scenes',
                     'fri': 'post-reel-tutorial',
                     'sat': 'post-offer', 'sun': 'post-rest'},
        'captionId': 'cap-hook-question', 'ctaId': 'cta-save-share',
        'hashtagSetId': 'hash-local-niche'},
    'average': {
        'platformIds': ['pf-instagram', 'pf-facebook'],
        'pillarIds': ['pillar-product', 'pillar-offers',
                      'pillar-entertainment'],
        'calendar': {'mon': 'post-product-photo',
                     'tue': 'post-product-photo',
                     'wed': 'post-meme', 'thu': 'post-product-photo',
                     'fri': 'post-offer', 'sat': 'post-product-photo',
                     'sun': 'post-rest'},
        'captionId': 'cap-generic', 'ctaId': 'cta-order-link',
        'hashtagSetId': 'hash-generic-spam'},
    'weak': {
        'platformIds': ['pf-linkedin', 'pf-x'],
        'pillarIds': ['pillar-job-posts', 'pillar-competitor'],
        'calendar': {day: 'post-text-update' for day in _DAYS},
        'captionId': 'cap-free-forever',
        'ctaId': 'cta-follow-for-follow',
        'hashtagSetId': 'hash-generic-spam'},
}


# --- Email (Module 08) -------------------------------------------------------
# Student designs a fictional nurture sequence: segment, subject line,
# ordered sequence steps, send timing/frequency, CTA, and the consent /
# opt-out safeguards that are non-negotiable.

_EMAIL_COURSE_PRICE = 4999
# (id, label, marks/15, recipients, open mult, unsub base, cvr mult,
#  no-consent?)
_EMAIL_SEGMENTS = [
    ('seg-webinar-registrants',
     'People who registered for the free data-skills webinar',
     15, 3200, 1.25, 0.0015, 1.35, False),
    ('seg-engaged-90d',
     'Subscribers who opened or clicked in the last 90 days',
     14, 4500, 1.15, 0.002, 1.15, False),
    ('seg-all-subscribers', 'Entire subscriber list, no segmentation',
     8, 12000, 0.85, 0.004, 0.80, False),
    ('seg-inactive-2y',
     'Subscribers inactive for over 2 years, never re-engaged',
     3, 8000, 0.40, 0.012, 0.35, False),
    ('seg-existing-students',
     'Students already enrolled in this exact course',
     2, 1500, 0.95, 0.010, 0.10, False),
    ('seg-scraped-list',
     'A scraped/purchased list of 50,000 addresses who never opted in',
     0, 50000, 0.30, 0.025, 0.20, True),
]
# (id, label, marks/20, open mult, misleading?)
_EMAIL_SUBJECTS = [
    ('subj-benefit-specific',
     '“Build your first sales dashboard in 60 minutes (free class)”',
     19, 1.25, False),
    ('subj-personalised',
     '“Priya, your dashboard class seat is saved for Thursday” '
     '(name and booking are real)', 18, 1.20, False),
    ('subj-question',
     '“Still copying numbers into Excel every Monday?”', 16, 1.12,
     False),
    ('subj-generic', '“Monthly Newsletter - Issue 14”', 7, 0.75, False),
    ('subj-spammy', '“!!! FREE FREE FREE - ACT NOW !!!”', 2, 0.85,
     False),
    ('subj-prize-claim',
     '“You won a free laptop - claim inside!” (no such prize exists)',
     0, 1.45, True),
]
# Sequence steps; ideal order is the list order of the first six.
_EMAIL_STEPS = [
    ('step-welcome-value',
     'Welcome: what to expect + one useful free resource'),
    ('step-teaching-tip', 'Teaching email: one practical dashboard tip'),
    ('step-story-problem',
     'Story: a learner’s Monday-reporting problem and fix'),
    ('step-social-proof',
     'Social proof: student results and syllabus walkthrough'),
    ('step-offer', 'Offer: course details, price, dates, guarantee'),
    ('step-deadline-reminder',
     'Polite deadline reminder before enrolment closes'),
    ('step-hard-sell-first',
     'Hard sell: “Buy now, 90% off ends in 1 hour” as email one'),
    ('step-unrelated-promo',
     'Unrelated promo for a partner’s crypto course'),
]
_EMAIL_IDEAL_ORDER = [s[0] for s in _EMAIL_STEPS[:6]]
# (id, label, marks/6, open mult)
_EMAIL_SEND_TIMES = [
    ('send-tue-thu-morning', 'Tuesday/Thursday around 10 am', 6, 1.15),
    ('send-weekday-evening', 'Weekday evenings around 7 pm', 5, 1.05),
    ('send-monday-9am', 'Monday 9 am sharp', 3, 0.90),
    ('send-sunday-midnight', 'Sunday at midnight', 1, 0.70),
]
# (id, label, marks/10, click mult, cvr mult)
_EMAIL_CTAS = [
    ('cta-book-seat', 'One clear button: “Book my free seat”', 10,
     1.25, 1.10),
    ('cta-learn-more', '“See the syllabus” link to the course page', 8,
     1.05, 0.95),
    ('cta-reply', '“Reply and tell us your reporting headache”', 7,
     0.85, 0.90),
    ('cta-buy-discount', '“Buy now - 50% off” in every email', 4, 0.90,
     0.80),
    ('cta-five-links', 'Five different CTA buttons competing in one '
                       'email', 2, 0.65, 0.70),
    ('cta-none', 'No call to action', 0, 0.40, 0.50),
]


def _email_scenario():
    decisions = [
        _decision('segmentId', 'single_choice', 'Audience segment',
                  _opts(_EMAIL_SEGMENTS)),
        _decision('subjectLineId', 'single_choice', 'Subject line',
                  _opts(_EMAIL_SUBJECTS)),
        _decision('sequenceStepIds', 'ordered_multi_choice',
                  'Sequence steps, in the order they will be sent '
                  '(choose 3-7)', _opts(_EMAIL_STEPS),
                  minSelections=3, maxSelections=7),
        _decision('sendTimeId', 'single_choice', 'Send timing',
                  _opts(_EMAIL_SEND_TIMES)),
        _decision('emailsPerWeek', 'number', 'Emails per week',
                  unit='emails', min=1, max=7),
        _decision('ctaId', 'single_choice', 'Call to action',
                  _opts(_EMAIL_CTAS)),
        _decision('consentConfirmed', 'boolean',
                  'Every recipient explicitly opted in to these '
                  'emails?'),
        _decision('unsubscribeLinkIncluded', 'boolean',
                  'Every email includes a working one-click '
                  'unsubscribe link?'),
    ]
    return _scenario(
        'email', 'Email Nurture Sequence Lab', 8,
        'DataSkills Academy is a fictional training provider. A free '
        '60-minute dashboard class feeds a ₹4,999 beginner data course. '
        'Design the nurture sequence: who receives it, the subject '
        'line, the ordered steps, timing and frequency, the CTA - and '
        'the consent and opt-out safeguards. Opens that end in spam '
        'complaints are failure, not success.',
        ['Send only to people who asked for these emails, and always '
         'offer a working unsubscribe.',
         'Subject lines must describe what is actually inside.',
         'Sequence the story: value and teaching before the offer, '
         'reminder last.',
         'Respect the inbox: timing and frequency affect unsubscribes '
         'as much as opens.'],
        decisions,
        {'business': {'name': 'DataSkills Academy',
                      'description': 'Fictional training provider; free '
                                     'dashboard class, then a ₹4,999 '
                                     'beginner data course.'},
         'coursePrice': _EMAIL_COURSE_PRICE})


def _email_simulate(config):
    config = _cfg(config)
    segment_id = _choice(config, 'segmentId',
                         {s[0] for s in _EMAIL_SEGMENTS})
    subject_id = _choice(config, 'subjectLineId',
                         {s[0] for s in _EMAIL_SUBJECTS})
    step_ids = _choices(config, 'sequenceStepIds',
                        {s[0] for s in _EMAIL_STEPS},
                        minimum=3, maximum=7)
    send_time_id = _choice(config, 'sendTimeId',
                           {s[0] for s in _EMAIL_SEND_TIMES})
    per_week = _number(config, 'emailsPerWeek', 1, 7)
    if per_week != int(per_week):
        raise ValueError('emailsPerWeek must be a whole number')
    per_week = int(per_week)
    cta_id = _choice(config, 'ctaId', {c[0] for c in _EMAIL_CTAS})
    consent = _bool(config, 'consentConfirmed')
    unsubscribe = _bool(config, 'unsubscribeLinkIncluded')

    seg = next(s for s in _EMAIL_SEGMENTS if s[0] == segment_id)
    subj = next(s for s in _EMAIL_SUBJECTS if s[0] == subject_id)
    send = next(s for s in _EMAIL_SEND_TIMES if s[0] == send_time_id)
    cta = next(c for c in _EMAIL_CTAS if c[0] == cta_id)

    critical = []
    if seg[7] or not consent:
        critical.append('No consent: emailing people who never opted '
                        'in is spam, damages sender reputation and can '
                        'break the law.')
    if not unsubscribe:
        critical.append('No opt-out: every marketing email must carry '
                        'a working unsubscribe link.')
    if subj[4]:
        critical.append('Misleading subject line: promising a prize '
                        'that does not exist destroys trust and '
                        'triggers spam complaints.')

    recipients = seg[3]
    frequency_open = {1: 1.0, 2: 1.0, 3: 0.94, 4: 0.86}.get(
        per_week, 0.72)
    open_rate = min(0.65, 0.24 * seg[4] * subj[3] * send[3]
                    * frequency_open)
    opens = int(round(recipients * open_rate))
    sequence_quality = _email_sequence_score(step_ids) / 25.0
    click_rate = min(0.45, 0.16 * cta[3] * (0.55 + 0.45
                                             * sequence_quality))
    clicks = int(round(opens * click_rate))
    conversions = int(round(clicks * 0.07 * seg[6] * cta[4]))
    revenue = round(float(conversions * _EMAIL_COURSE_PRICE), 2)
    unsub_rate = seg[5] * (1.0 + 0.45 * max(0, per_week - 2))
    if subj[4]:
        unsub_rate *= 2.2
    if not unsubscribe:
        unsub_rate *= 0.4      # trapped readers complain instead
    unsubscribes = int(round(recipients * min(unsub_rate, 0.20)))
    metrics = {
        'recipients': recipients, 'opens': opens,
        'openRate': round(opens / recipients, 4) if recipients else 0.0,
        'clicks': clicks,
        'clickRate': round(clicks / recipients, 4) if recipients else 0.0,
        'clickToOpenRate': round(clicks / opens, 4) if opens else 0.0,
        'unsubscribes': unsubscribes,
        'unsubscribeRate': (round(unsubscribes / recipients, 4)
                            if recipients else 0.0),
        'conversions': conversions, 'revenue': revenue,
        'revenuePerRecipient': (round(revenue / recipients, 2)
                                if recipients else 0.0),
    }

    consent_score = (5 if consent and not seg[7] else 0) \
        + (5 if unsubscribe else 0)
    timing_score = send[2] + {1: 3.0, 2: 4.0, 3: 3.0, 4: 1.5}.get(
        per_week, 0.0)
    performance = (10.0 if metrics['revenuePerRecipient'] >= 25 else
                   8.0 if metrics['revenuePerRecipient'] >= 15 else
                   6.0 if metrics['revenuePerRecipient'] >= 8 else
                   4.0 if metrics['revenuePerRecipient'] >= 3 else
                   2.0 if conversions else 0.0)
    if metrics['unsubscribeRate'] > 0.01:
        performance = min(performance, 3.0)
    explanations = [
        f"Simulated sequence: {recipients:,} recipients, "
        f"{metrics['openRate'] * 100:.1f}% opens, "
        f"{metrics['clickRate'] * 100:.2f}% clicks, "
        f"{unsubscribes:,} unsubscribes, {conversions} enrolments "
        f"worth {_inr(revenue)}.",
        'Segment intent drives everything: webinar registrants and '
        'recently engaged subscribers open, click and enrol; stale or '
        'non-consented lists mostly unsubscribe and complain.',
    ]
    if per_week >= 5:
        explanations.append(
            f'{per_week} emails a week fatigues even a warm list: '
            'opens fall and unsubscribes climb.')
    feedback = [
        ('segmentationConsent', seg[2] + consent_score, 25,
         'Segment fit plus explicit consent and a working opt-out.',
         'email_list_hygiene'),
        ('subjectLine', subj[2], 20,
         'Subject line judged on specific benefit and honesty.',
         'email_copywriting'),
        ('sequence', _email_sequence_score(step_ids), 25,
         'Sequence judged on value-first steps in a sensible order, '
         'offer after teaching and proof.', 'email_nurture_design'),
        ('timingFrequency', timing_score, 10,
         'Send timing and weekly frequency the inbox will tolerate.',
         'email_deliverability'),
        ('cta', cta[2], 10,
         'One clear next step beats competing buttons or none.',
         'email_conversion'),
        ('performance', performance, 10,
         'Simulated enrolment revenue per recipient, capped when '
         'unsubscribes spike.', 'email_analytics'),
    ]
    return _result('email', feedback, metrics, explanations, critical)


def _email_sequence_score(step_ids):
    """25 marks: key-step coverage (15) + order concordance (10)."""
    chosen_ideal = [s for s in step_ids if s in _EMAIL_IDEAL_ORDER]
    coverage = 15.0 * len(chosen_ideal) / len(_EMAIL_IDEAL_ORDER)
    if 'step-hard-sell-first' in step_ids:
        coverage -= 3.0
    if 'step-unrelated-promo' in step_ids:
        coverage -= 3.0
    pairs = concordant = 0
    for i, first in enumerate(chosen_ideal):
        for second in chosen_ideal[i + 1:]:
            pairs += 1
            if (_EMAIL_IDEAL_ORDER.index(first)
                    < _EMAIL_IDEAL_ORDER.index(second)):
                concordant += 1
    order = 10.0 * concordant / pairs if pairs else 0.0
    return max(0.0, coverage + order)


_EMAIL_FIXTURES = {
    'strong': {
        'segmentId': 'seg-webinar-registrants',
        'subjectLineId': 'subj-benefit-specific',
        'sequenceStepIds': list(_EMAIL_IDEAL_ORDER),
        'sendTimeId': 'send-tue-thu-morning', 'emailsPerWeek': 2,
        'ctaId': 'cta-book-seat', 'consentConfirmed': True,
        'unsubscribeLinkIncluded': True},
    'average': {
        'segmentId': 'seg-all-subscribers',
        'subjectLineId': 'subj-generic',
        'sequenceStepIds': ['step-welcome-value', 'step-offer',
                            'step-teaching-tip',
                            'step-deadline-reminder'],
        'sendTimeId': 'send-monday-9am', 'emailsPerWeek': 3,
        'ctaId': 'cta-learn-more', 'consentConfirmed': True,
        'unsubscribeLinkIncluded': True},
    'weak': {
        'segmentId': 'seg-scraped-list',
        'subjectLineId': 'subj-prize-claim',
        'sequenceStepIds': ['step-hard-sell-first', 'step-offer',
                            'step-unrelated-promo'],
        'sendTimeId': 'send-sunday-midnight', 'emailsPerWeek': 7,
        'ctaId': 'cta-five-links', 'consentConfirmed': False,
        'unsubscribeLinkIncluded': False},
}


# --- Registry ----------------------------------------------------------------
# skill_code values follow the existing LASAK skill taxonomy
# (lasak_seed_data.SKILLS); email maps to 'content' there, social_content
# to 'social'.

def _entry(slug, module_number, title, skill_code, get_scenario,
           simulate, fixtures):
    return {
        'slug': slug,
        'module_number': module_number,
        'title': title,
        'skill_code': skill_code,
        'engine_version': f'{slug}-sim-v1',
        'get_scenario': get_scenario,
        'simulate': simulate,
        'fixture_config': lambda name, _f=fixtures: _fixture(_f, name),
    }


def _fixture(fixtures, name):
    if name not in _FIXTURE_NAMES:
        raise ValueError(f'unknown fixture name: {name!r} '
                         f'(expected one of {_FIXTURE_NAMES})')
    return copy.deepcopy(fixtures[name])


SIMULATIONS = {
    'ga4': _entry('ga4', 9, 'GA4 Analytics Lab', 'analytics',
                  _ga4_scenario, _ga4_simulate, _GA4_FIXTURES),
    'seo': _entry('seo', 3, 'SEO Site Audit', 'seo',
                  _seo_scenario, _seo_simulate, _SEO_FIXTURES),
    'meta_ads': _entry('meta_ads', 7, 'Meta Ads Campaign Builder',
                       'meta_ads', _meta_scenario, _meta_simulate,
                       _META_FIXTURES),
    'social_content': _entry('social_content', 5,
                             'Social Content Calendar Studio', 'social',
                             _social_scenario, _social_simulate,
                             _SOCIAL_FIXTURES),
    'email': _entry('email', 8, 'Email Nurture Sequence Lab', 'content',
                    _email_scenario, _email_simulate, _EMAIL_FIXTURES),
}


def fixture_config(slug, name):
    """Return a fresh fixture config for ``slug`` ('strong'/'average'/
    'weak'). Raises ValueError for an unknown slug or fixture name."""
    if slug not in SIMULATIONS:
        raise ValueError(f'unknown simulation slug: {slug!r}')
    return SIMULATIONS[slug]['fixture_config'](name)
