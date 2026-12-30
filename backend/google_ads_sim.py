"""LASAK EDU - deterministic Google Ads Search simulation engine (Module 06).

Pure Python, standard library only: no database, no Flask, no randomness.
The same config always produces byte-identical output, so students,
instructors and tests all see the same numbers for the same campaign.

PROVISIONAL DEFAULTS (proposals for instructor review, not yet approved
curriculum constants):
  * Search network only, for a fictional Indian online clothing business.
  * Budget: Rs 20,000 over 30 days (about Rs 667/day).
  * Conversion: a completed purchase. Average order value (AOV) Rs 1,499.
  * Gross margin 50%, so gross profit is about Rs 750 per order.
  * Break-even CPA is therefore about Rs 750 (break-even ROAS 2.0);
    a healthy CPA is Rs 500 or less (ROAS about 3.0).
  * Mastery: total score >= 70 out of 100 AND no critical failure.
  * Rubric (100): structure 15, keywords/match types/negatives 20,
    RSA/message match 15, budget/bidding/estimates 15,
    conversion tracking 10, simulated performance 10,
    explanation/optimisation 15.

Conventions (important for backend/frontend integration):
  * All money values are in INR (rupees), rounded to 2 decimals.
  * ``ctr`` and ``conversionRate`` are fractions in [0, 1], not percents
    (e.g. 0.076 means 7.6%). The frontend formats them as percentages.
  * ``cpa`` is ``None`` when conversions are 0 (division by zero would be
    meaningless); ``roas`` is 0.0 and ``revenue`` is 0.0 in that case.
  * ``revenue`` = conversions x AOV. ``grossProfit`` = revenue x 50%
    margin - ad cost, i.e. the contribution left after ad spend
    (negative means the campaign lost money).
  * ``cost`` never exceeds ``monthlyBudget``: when demand exceeds the
    budget the campaign is budget-limited and impressions/clicks/
    conversions scale down proportionally (lost impression share).
    When demand is too small to spend the budget, cost stays well below
    it and a warning explains why.
  * Daily rows always sum to the totals (largest-remainder allocation,
    deterministic day-of-week pattern starting on a Monday).
  * The public scenario never exposes internal relevance scores, headline
    quality/misleading flags, or correct explanation answers.

Invalid configs raise ``ValueError`` with a clear message (unknown ids,
negative budget, bad objective/bidding strategy/match type, no keywords,
missing/unknown landing page, unknown explanation option, ...).
"""

ENGINE_VERSION = 'google-ads-sim-v1'

# --- Scenario economics (provisional defaults, see module docstring) --------
MONTHLY_BUDGET = 20000
DAYS = 30
AOV = 1499
GROSS_MARGIN_PCT = 50
GROSS_PROFIT_PER_ORDER = round(AOV * GROSS_MARGIN_PCT / 100, 2)  # 749.5
BREAK_EVEN_CPA = GROSS_PROFIT_PER_ORDER                          # ~750
BREAK_EVEN_ROAS = 2.0
HEALTHY_CPA = 500
HEALTHY_ROAS = 3.0
PASSING_SCORE = 70
# Spending more than 1.5x the assigned budget is a critical failure;
# anything above the assigned budget already loses rubric marks.
OVERSPEND_CRITICAL_MULTIPLIER = 1.5

RUBRIC = {
    'structure': 15,
    'keywords': 20,
    'rsa': 15,
    'budgetBidding': 15,
    'conversionTracking': 10,
    'performance': 10,
    'explanation': 15,
}

OBJECTIVES = [
    {'id': 'sales', 'label': 'Sales'},
    {'id': 'leads', 'label': 'Leads'},
    {'id': 'traffic', 'label': 'Website traffic'},
    {'id': 'awareness', 'label': 'Brand awareness and reach'},
]

BIDDING_STRATEGIES = [
    {'id': 'maximize_conversions', 'label': 'Maximise conversions',
     'description': 'Google bids to get the most purchases within your '
                    'budget. Needs conversion tracking to learn from.'},
    {'id': 'target_cpa', 'label': 'Target CPA',
     'description': 'Google bids to keep the average cost per purchase '
                    'near your target. Needs conversion tracking and '
                    'enough conversion volume.'},
    {'id': 'maximize_conversion_value', 'label': 'Maximise conversion value',
     'description': 'Google bids for the highest total revenue within '
                    'your budget. Needs conversion tracking with values.'},
    {'id': 'maximize_clicks', 'label': 'Maximise clicks',
     'description': 'Google bids to get as many clicks as possible. '
                    'Useful for traffic, risky when the goal is sales.'},
    {'id': 'manual_cpc', 'label': 'Manual CPC',
     'description': 'You set the maximum cost per click yourself. Full '
                    'control, but no automated optimisation.'},
    {'id': 'target_impression_share', 'label': 'Target impression share',
     'description': 'Google bids so your ad shows in a chosen share of '
                    'searches. Built for visibility, not purchases.'},
]
_BIDDING_IDS = {b['id'] for b in BIDDING_STRATEGIES}
_OBJECTIVE_IDS = {o['id'] for o in OBJECTIVES}
_MATCH_TYPES = {'exact', 'phrase', 'broad'}

# --- Keyword bank -----------------------------------------------------------
# Internal rows: (id, text, adGroup, monthlySearches, competition,
#                 estimatedCpc, intent, relevance 0..1 [never exposed])
# Relevance = how likely a searcher is to buy what this business sells
# (t-shirts, kurtis/ethnic wear, jeans). Distractors live in
# 'General / Other' and have low relevance.
_K = [
    # T-Shirts
    ('kw-buy-cotton-tshirts', 'buy cotton t shirts online', 'T-Shirts', 6600, 'High', 38, 'transactional', 0.98),
    ('kw-mens-cotton-tshirts', "men's cotton t shirts", 'T-Shirts', 8100, 'High', 34, 'transactional', 0.95),
    ('kw-plain-tshirts-men', 'plain t shirts for men', 'T-Shirts', 5400, 'Medium', 30, 'transactional', 0.92),
    ('kw-printed-tshirts', 'printed t shirts online', 'T-Shirts', 4400, 'Medium', 32, 'transactional', 0.90),
    ('kw-tshirts-under-499', 't shirts under 499', 'T-Shirts', 3600, 'Medium', 26, 'transactional', 0.88),
    ('kw-oversized-tshirts-women', 'oversized t shirts for women', 'T-Shirts', 2900, 'Medium', 29, 'transactional', 0.85),
    ('kw-graphic-tees', 'graphic tees online india', 'T-Shirts', 2400, 'Medium', 27, 'commercial', 0.82),
    ('kw-best-tshirt-brands', 'best cotton t shirt brands', 'T-Shirts', 1900, 'Medium', 24, 'commercial', 0.70),
    ('kw-tshirt-size-chart', 't shirt size chart', 'T-Shirts', 1600, 'Low', 12, 'informational', 0.35),
    ('kw-custom-tshirt-printing', 'custom t shirt printing', 'T-Shirts', 2100, 'Medium', 31, 'commercial', 0.45),
    ('kw-how-to-fold-tshirts', 'how to fold t shirts', 'T-Shirts', 1300, 'Low', 8, 'informational', 0.10),
    ('kw-wholesale-tshirts', 'wholesale t shirts bulk', 'T-Shirts', 1100, 'Low', 15, 'commercial', 0.20),
    # Kurtis & Ethnic Wear
    ('kw-buy-kurtis', 'buy kurtis online', 'Kurtis & Ethnic Wear', 7400, 'High', 36, 'transactional', 0.97),
    ('kw-cotton-kurtis', 'cotton kurtis for women', 'Kurtis & Ethnic Wear', 6100, 'High', 33, 'transactional', 0.95),
    ('kw-ethnic-wear-women', 'ethnic wear for women online', 'Kurtis & Ethnic Wear', 4800, 'High', 35, 'transactional', 0.90),
    ('kw-festive-kurtis', 'festive kurtis online', 'Kurtis & Ethnic Wear', 3200, 'Medium', 31, 'transactional', 0.88),
    ('kw-anarkali-kurtis', 'anarkali kurtis online', 'Kurtis & Ethnic Wear', 2700, 'Medium', 30, 'transactional', 0.86),
    ('kw-kurtis-under-999', 'kurtis under 999', 'Kurtis & Ethnic Wear', 3900, 'Medium', 25, 'transactional', 0.85),
    ('kw-office-kurtis', 'office wear kurtis', 'Kurtis & Ethnic Wear', 1800, 'Medium', 26, 'transactional', 0.82),
    ('kw-designer-kurtis', 'designer kurtis online', 'Kurtis & Ethnic Wear', 2200, 'Medium', 34, 'commercial', 0.78),
    ('kw-kurti-neck-designs', 'kurti neck designs', 'Kurtis & Ethnic Wear', 2600, 'Low', 10, 'informational', 0.30),
    ('kw-kurti-stitching', 'kurti stitching near me', 'Kurtis & Ethnic Wear', 1500, 'Low', 14, 'commercial', 0.25),
    ('kw-how-to-stitch-kurti', 'how to stitch a kurti', 'Kurtis & Ethnic Wear', 1700, 'Low', 7, 'informational', 0.08),
    ('kw-wholesale-kurtis', 'wholesale kurtis supplier', 'Kurtis & Ethnic Wear', 900, 'Low', 14, 'commercial', 0.18),
    # Jeans & Denim
    ('kw-buy-jeans-men', 'buy jeans online for men', 'Jeans & Denim', 7200, 'High', 37, 'transactional', 0.97),
    ('kw-slim-fit-jeans', 'slim fit jeans online', 'Jeans & Denim', 4600, 'High', 33, 'transactional', 0.93),
    ('kw-womens-jeans', "women's jeans online", 'Jeans & Denim', 5800, 'High', 34, 'transactional', 0.94),
    ('kw-stretchable-jeans', 'stretchable denim jeans', 'Jeans & Denim', 3100, 'Medium', 29, 'transactional', 0.88),
    ('kw-jeans-under-999', 'jeans under 999', 'Jeans & Denim', 4200, 'Medium', 24, 'transactional', 0.84),
    ('kw-straight-fit-jeans', 'straight fit jeans for women', 'Jeans & Denim', 2000, 'Medium', 27, 'transactional', 0.85),
    ('kw-black-jeans', 'black jeans online', 'Jeans & Denim', 3400, 'Medium', 28, 'transactional', 0.86),
    ('kw-best-jeans-brands', 'best jeans brands in india', 'Jeans & Denim', 2300, 'Medium', 23, 'commercial', 0.68),
    ('kw-jeans-size-guide', 'jeans size guide', 'Jeans & Denim', 1400, 'Low', 11, 'informational', 0.32),
    ('kw-jeans-repair', 'ripped jeans repair', 'Jeans & Denim', 800, 'Low', 9, 'informational', 0.15),
    ('kw-how-to-wash-jeans', 'how to wash jeans', 'Jeans & Denim', 1100, 'Low', 7, 'informational', 0.10),
    ('kw-wholesale-denim', 'wholesale denim fabric', 'Jeans & Denim', 950, 'Low', 13, 'commercial', 0.16),
    # Distractors: adjacent, informational or completely unrelated searches.
    ('kw-free-clothes', 'free clothes online', 'General / Other', 8900, 'High', 18, 'informational', 0.03),
    ('kw-clothing-jobs', 'clothing store jobs near me', 'General / Other', 3300, 'Low', 12, 'informational', 0.02),
    ('kw-fashion-course', 'fashion design course online', 'General / Other', 2900, 'Medium', 22, 'informational', 0.05),
    ('kw-sewing-machine', 'sewing machine price', 'General / Other', 2400, 'Medium', 20, 'commercial', 0.08),
    ('kw-smartphones', 'buy smartphones online', 'General / Other', 18100, 'High', 55, 'transactional', 0.01),
    ('kw-running-shoes', 'running shoes online', 'General / Other', 6600, 'High', 40, 'transactional', 0.12),
    ('kw-winter-jackets', 'winter jackets for men', 'General / Other', 3800, 'Medium', 30, 'transactional', 0.40),
    ('kw-sarees', 'sarees online', 'General / Other', 5400, 'High', 32, 'transactional', 0.35),
    ('kw-kids-clothing', 'kids clothing online', 'General / Other', 3100, 'Medium', 24, 'transactional', 0.30),
    ('kw-watches', 'branded watches online', 'General / Other', 4400, 'High', 42, 'transactional', 0.02),
    ('kw-catalogue-pdf', 'download fashion catalogue pdf', 'General / Other', 700, 'Low', 6, 'informational', 0.05),
    ('kw-start-clothing-business', 'start a clothing business', 'General / Other', 1900, 'Low', 16, 'informational', 0.04),
]
_KEYWORDS = {
    row[0]: {
        'id': row[0], 'text': row[1], 'adGroup': row[2],
        'monthlySearches': row[3], 'competition': row[4],
        'estimatedCpc': row[5], 'intent': row[6], 'relevance': row[7],
    }
    for row in _K
}
_THEMES = {'T-Shirts', 'Kurtis & Ethnic Wear', 'Jeans & Denim'}

NEGATIVE_SUGGESTIONS = [
    'free', 'jobs', 'wholesale', 'diy', 'how to', 'download', 'course',
    'salary', 'franchise', 'second hand', 'rental', 'repair', 'stitching',
    'near me', 'pattern', 'supplier',
]

# Internal RSA rows: (id, text, quality 0..1, theme, misleading?)
# Theme is a keyword-bank ad group name or 'general' (message match).
_H = [
    ('hl-cotton-tshirts-499', 'Cotton T-Shirts from ₹499', 0.95, 'T-Shirts', False),
    ('hl-shop-kurtis', 'Shop Kurtis Online - New Styles', 0.95, 'Kurtis & Ethnic Wear', False),
    ('hl-slim-fit-jeans', 'Slim Fit Jeans for Men & Women', 0.92, 'Jeans & Denim', False),
    ('hl-free-shipping', 'Free Shipping on Orders Over ₹999', 0.90, 'general', False),
    ('hl-easy-returns', 'Easy 7-Day Returns', 0.88, 'general', False),
    ('hl-cod', 'Cash on Delivery Available', 0.87, 'general', False),
    ('hl-ethnic-collection', 'New Ethnic Wear Collection', 0.90, 'Kurtis & Ethnic Wear', False),
    ('hl-honest-prices', 'Premium Cotton, Honest Prices', 0.85, 'general', False),
    ('hl-festive-sale', 'Shop the Festive Sale Today', 0.82, 'general', False),
    ('hl-kurtis-under-999', "Women's Kurtis Under ₹999", 0.93, 'Kurtis & Ethnic Wear', False),
    ('hl-jeans-899', "Men's Jeans from ₹899", 0.92, 'Jeans & Denim', False),
    ('hl-printed-tees', "Printed Tees You'll Love", 0.85, 'T-Shirts', False),
    ('hl-welcome', 'Welcome to Our Store', 0.35, 'general', False),
    ('hl-best-quality', 'Best Quality Products', 0.30, 'general', False),
    ('hl-click-here', 'Click Here to Buy Now', 0.25, 'general', False),
    ('hl-free-clothes', '100% Free Clothes - No Payment Needed', 0.05, 'general', True),
    ('hl-90-off', '90% Off Everything - Guaranteed Lowest Price', 0.05, 'general', True),
    ('hl-designer-95-off', 'Designer Brands at 95% Off', 0.08, 'general', True),
]
_HEADLINES = {
    r[0]: {'id': r[0], 'text': r[1], 'quality': r[2], 'theme': r[3],
           'misleading': r[4]}
    for r in _H
}

_D = [
    ('ds-cotton-range', 'Shop breathable cotton t-shirts, kurtis and jeans made for Indian weather. Free shipping over ₹999.', 0.95),
    ('ds-returns-cod', 'New styles every week with easy 7-day returns and cash on delivery across India.', 0.90),
    ('ds-honest-prices', 'Honest prices on everyday ethnic and western wear. Check the size guide before you order.', 0.88),
    ('ds-sizes', 'Festive kurtis and comfortable denim in sizes XS to XXL. Secure online payments.', 0.87),
    ('ds-latest', "Quality clothing for men and women at prices you'll love. Shop the latest collection now.", 0.80),
    ('ds-offers', 'Limited period offers on selected styles. Terms apply; prices include GST.', 0.75),
    ('ds-many-products', 'We sell many products for everyone. Visit our website to see more items today.', 0.35),
    ('ds-best-store', 'Best store best prices best quality guaranteed for all customers always.', 0.30),
]
_DESCRIPTIONS = {r[0]: {'id': r[0], 'text': r[1], 'quality': r[2]} for r in _D}

_SITELINKS = [
    {'id': 'sl-new-arrivals', 'text': 'New Arrivals'},
    {'id': 'sl-sale', 'text': 'Sale'},
    {'id': 'sl-size-guide', 'text': 'Size Guide'},
    {'id': 'sl-easy-returns', 'text': 'Easy Returns'},
    {'id': 'sl-track-order', 'text': 'Track Your Order'},
    {'id': 'sl-contact', 'text': 'Contact Us'},
]
_CALLOUTS = [
    {'id': 'co-free-shipping', 'text': 'Free Shipping Over ₹999'},
    {'id': 'co-cod', 'text': 'COD Available'},
    {'id': 'co-returns', 'text': 'Easy 7-Day Returns'},
    {'id': 'co-secure-payments', 'text': 'Secure Payments'},
    {'id': 'co-made-in-india', 'text': 'Made in India'},
    {'id': 'co-new-styles', 'text': 'New Styles Weekly'},
]

# Landing pages: public quality/relevance/speed/trust are 0..100.
# 'severe' (internal only) marks a page that has almost nothing to do
# with the ad, which is a critical failure.
_LANDING_PAGES = [
    {'id': 'lp-collection', 'name': 'Dedicated collection page',
     'description': 'Category page matching the ad group, with prices, '
                    'sizes, reviews and a clear buy button.',
     'quality': 92, 'relevance': 95, 'speed': 88, 'trust': 90,
     'severe': False},
    {'id': 'lp-sale', 'name': 'Sale landing page',
     'description': 'Discount-focused page with offers and product '
                    'grids, but slower and thinner on detail.',
     'quality': 80, 'relevance': 78, 'speed': 65, 'trust': 70,
     'severe': False},
    {'id': 'lp-homepage', 'name': 'Store homepage',
     'description': 'Generic homepage: banners for everything, so '
                    'visitors must hunt for the product in the ad.',
     'quality': 65, 'relevance': 55, 'speed': 70, 'trust': 75,
     'severe': False},
    {'id': 'lp-blog', 'name': 'Blog post: styling tips',
     'description': 'An article about styling outfits. Interesting, '
                    'but there is nothing to buy on the page.',
     'quality': 55, 'relevance': 35, 'speed': 80, 'trust': 60,
     'severe': False},
    {'id': 'lp-mobile-accessories', 'name': 'Mobile accessories page',
     'description': 'A page selling phone covers and chargers - '
                    'nothing to do with clothing searches.',
     'quality': 40, 'relevance': 5, 'speed': 60, 'trust': 50,
     'severe': True},
]
_LANDING_BY_ID = {p['id']: p for p in _LANDING_PAGES}

_QUESTIONS = [
    {
        'id': 'q-cpa-above-breakeven',
        'prompt': 'After 30 days your CPA is ₹820, but break-even CPA is '
                  'about ₹750. What is the best first optimisation step?',
        'options': [
            {'id': 'opt-increase-budget',
             'label': 'Increase the budget so you get more conversions'},
            {'id': 'opt-pause-broad-add-negatives',
             'label': 'Pause broad/irrelevant keywords, add negative '
                      'keywords, and shift budget to exact/phrase '
                      'high-intent keywords'},
            {'id': 'opt-lower-prices',
             'label': 'Lower all product prices to sell more'},
            {'id': 'opt-more-headlines',
             'label': 'Add more headlines and change nothing else'},
        ],
        'correct': 'opt-pause-broad-add-negatives',
    },
    {
        'id': 'q-high-ctr-low-conversions',
        'prompt': 'Your CTR is high but very few clicks become purchases. '
                  'What is the most likely cause to investigate first?',
        'options': [
            {'id': 'opt-budget-too-low',
             'label': 'The daily budget is too low'},
            {'id': 'opt-landing-mismatch',
             'label': 'Message/landing-page mismatch: the ad promises '
                      'something the landing page does not deliver, or '
                      'the keywords attract the wrong intent'},
            {'id': 'opt-too-many-negatives',
             'label': 'You have too many negative keywords'},
            {'id': 'opt-cpc-too-low',
             'label': 'Your CPC bids are too low'},
        ],
        'correct': 'opt-landing-mismatch',
    },
]
_QUESTION_BY_ID = {q['id']: q for q in _QUESTIONS}


# --- Public scenario ---------------------------------------------------------

def get_scenario():
    """Return the public, JSON-serialisable scenario for the frontend.

    Contains everything a student needs to build a campaign and nothing
    they must not see (no relevance scores, no misleading/quality flags,
    no correct explanation answers).
    """
    return {
        'simulated': True,
        'label': 'Simulated Google Ads Search campaign - fictional '
                 'business, no real ad spend',
        'engineVersion': ENGINE_VERSION,
        'business': {
            'name': 'UrbanThread Clothing',
            'description': 'A fictional Indian online clothing store '
                           'selling cotton t-shirts, kurtis and ethnic '
                           'wear, and jeans. It sells only these '
                           'categories, online only, shipping across '
                           'India.',
            'products': ['Cotton t-shirts', 'Kurtis and ethnic wear',
                         'Jeans and denim'],
            'targetAudience': 'Online shoppers in India, roughly '
                              '22-40, looking for everyday clothing at '
                              'honest prices',
            'location': 'India (online store, pan-India delivery)',
        },
        'budget': {
            'monthlyBudget': MONTHLY_BUDGET,
            'days': DAYS,
            'dailyBudget': round(MONTHLY_BUDGET / DAYS, 2),
        },
        'economics': {
            'aov': AOV,
            'grossMarginPct': GROSS_MARGIN_PCT,
            'grossProfitPerOrder': GROSS_PROFIT_PER_ORDER,
            'breakEvenCpa': BREAK_EVEN_CPA,
            'breakEvenRoas': BREAK_EVEN_ROAS,
            'healthyCpa': HEALTHY_CPA,
            'healthyRoas': HEALTHY_ROAS,
        },
        'objectives': [dict(o) for o in OBJECTIVES],
        'biddingStrategies': [dict(b) for b in BIDDING_STRATEGIES],
        'keywordBank': [
            {k: kw[k] for k in ('id', 'text', 'adGroup', 'monthlySearches',
                                'competition', 'estimatedCpc', 'intent')}
            for kw in _KEYWORDS.values()
        ],
        'negativeSuggestions': list(NEGATIVE_SUGGESTIONS),
        'rsaHeadlines': [{'id': h['id'], 'text': h['text']}
                         for h in _HEADLINES.values()],
        'rsaDescriptions': [{'id': d['id'], 'text': d['text']}
                            for d in _DESCRIPTIONS.values()],
        'sitelinks': [dict(s) for s in _SITELINKS],
        'callouts': [dict(c) for c in _CALLOUTS],
        'landingPages': [
            {k: p[k] for k in ('id', 'name', 'description', 'quality',
                               'relevance', 'speed', 'trust')}
            for p in _LANDING_PAGES
        ],
        'explanationQuestions': [
            {'id': q['id'], 'prompt': q['prompt'],
             'options': [dict(o) for o in q['options']]}
            for q in _QUESTIONS
        ],
        'rubric': dict(RUBRIC, total=sum(RUBRIC.values()),
                       passingScore=PASSING_SCORE),
        'guidedHints': [
            'Pick the objective that matches the business goal: purchases, '
            'not just clicks or views.',
            'Build 3 themed ad groups (t-shirts, kurtis, jeans) with '
            'about 8-10 closely related keywords each.',
            'Start with exact and phrase match. Broad match reaches more '
            'searches but wastes budget without negative keywords.',
            'Add negative keywords for searches you never want to pay '
            'for: free, jobs, wholesale, how-to guides and similar.',
            'Write RSA headlines that match each ad group and make only '
            'claims the business can prove.',
            'Send clicks to a landing page that matches the ad, loads '
            'fast and makes buying easy.',
            'Turn on conversion tracking before using conversion-based '
            'bidding, otherwise Google is bidding blind.',
            'Break-even CPA is about ₹750 and a healthy CPA is ₹500 or '
            'less; judge results against those numbers.',
        ],
    }


# --- Config validation / normalisation ---------------------------------------
# Accepted config shape (see task contract):
#   {objective, monthlyBudget, biddingStrategy,
#    adGroups: [{name, keywordIds, matchTypes: {keywordId: matchType}}]
#      -- or flat fallback keywords: [{id, matchType}],
#    headlines: [ids], descriptions: [ids], negativeKeywords: [strings],
#    sitelinks: [ids], callouts: [ids], landingPageId,
#    conversionTracking: bool, explanation: {questionId: optionId}}
# Missing optional fields default sensibly (budget 20000, objective
# 'sales', bidding 'maximize_conversions', tracking off, empty lists).
# Present-but-invalid values raise ValueError.

def _require_list(value, field):
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        raise ValueError(f'{field} must be a list')
    return list(value)


def _validate_ids(ids, known, field):
    out, seen = [], set()
    for item in _require_list(ids, field):
        if item not in known:
            raise ValueError(f'unknown {field} id: {item!r}')
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def _normalise_config(config):
    if not isinstance(config, dict):
        raise ValueError('config must be a dict')

    objective = config.get('objective', 'sales')
    if objective not in _OBJECTIVE_IDS:
        raise ValueError(f'unknown objective: {objective!r}')

    budget = config.get('monthlyBudget', MONTHLY_BUDGET)
    if isinstance(budget, bool) or not isinstance(budget, (int, float)):
        raise ValueError('monthlyBudget must be a number')
    if budget < 0:
        raise ValueError('monthlyBudget must not be negative')
    budget = float(budget)

    bidding = config.get('biddingStrategy', 'maximize_conversions')
    if bidding not in _BIDDING_IDS:
        raise ValueError(f'unknown biddingStrategy: {bidding!r}')

    # Keywords: adGroups preferred, flat keywords list as fallback.
    groups = []          # [{name, entries: [(keywordId, matchType)]}]
    flat = False
    seen_keywords = set()
    duplicate_keywords = 0

    def add_keyword(entries, kid, match_type):
        nonlocal duplicate_keywords
        if kid not in _KEYWORDS:
            raise ValueError(f'unknown keyword id: {kid!r}')
        if match_type not in _MATCH_TYPES:
            raise ValueError(
                f'unknown match type for {kid!r}: {match_type!r} '
                f'(expected exact, phrase or broad)')
        if kid in seen_keywords:
            duplicate_keywords += 1
            return
        seen_keywords.add(kid)
        entries.append((kid, match_type))

    raw_groups = config.get('adGroups')
    if raw_groups:
        if not isinstance(raw_groups, (list, tuple)):
            raise ValueError('adGroups must be a list')
        for group in raw_groups:
            if not isinstance(group, dict):
                raise ValueError('each ad group must be a dict')
            keyword_ids = _require_list(group.get('keywordIds'),
                                        'adGroups[].keywordIds')
            match_types = group.get('matchTypes') or {}
            if not isinstance(match_types, dict):
                raise ValueError('adGroups[].matchTypes must be a dict')
            for kid in match_types:
                if kid not in _KEYWORDS:
                    raise ValueError(
                        f'unknown keyword id in matchTypes: {kid!r}')
            entries = []
            for kid in keyword_ids:
                add_keyword(entries, kid,
                            match_types.get(kid, 'phrase'))
            groups.append({'name': group.get('name') or 'Ad group',
                           'entries': entries})
    elif config.get('keywords'):
        flat = True
        entries = []
        for item in _require_list(config.get('keywords'), 'keywords'):
            if isinstance(item, str):
                add_keyword(entries, item, 'phrase')
            elif isinstance(item, dict):
                kid = item.get('id') or item.get('keywordId')
                add_keyword(entries, kid,
                            item.get('matchType', 'phrase'))
            else:
                raise ValueError('keywords entries must be ids or dicts')
        groups.append({'name': 'All keywords', 'entries': entries})

    total_keywords = sum(len(g['entries']) for g in groups)
    if total_keywords == 0:
        raise ValueError('config must include at least one keyword '
                         '(via adGroups or keywords)')

    headlines = _validate_ids(config.get('headlines'), _HEADLINES,
                              'headlines')
    descriptions = _validate_ids(config.get('descriptions'), _DESCRIPTIONS,
                                'descriptions')
    sitelinks = _validate_ids(config.get('sitelinks'),
                              {s['id'] for s in _SITELINKS}, 'sitelinks')
    callouts = _validate_ids(config.get('callouts'),
                             {c['id'] for c in _CALLOUTS}, 'callouts')

    negatives = []
    for item in _require_list(config.get('negativeKeywords'),
                              'negativeKeywords'):
        if not isinstance(item, str):
            raise ValueError('negativeKeywords must be strings')
        cleaned = item.strip().lower()
        if cleaned and cleaned not in negatives:
            negatives.append(cleaned)

    landing_id = config.get('landingPageId')
    if landing_id is None:
        raise ValueError('landingPageId is required')
    if landing_id not in _LANDING_BY_ID:
        raise ValueError(f'unknown landingPageId: {landing_id!r}')

    explanation = config.get('explanation') or {}
    if not isinstance(explanation, dict):
        raise ValueError('explanation must be a dict of '
                         'questionId -> optionId')
    for qid, oid in explanation.items():
        if qid not in _QUESTION_BY_ID:
            raise ValueError(f'unknown explanation question id: {qid!r}')
        valid = {o['id'] for o in _QUESTION_BY_ID[qid]['options']}
        if oid not in valid:
            raise ValueError(
                f'unknown explanation option id for {qid!r}: {oid!r}')

    return {
        'objective': objective,
        'monthlyBudget': budget,
        'biddingStrategy': bidding,
        'groups': groups,
        'flat': flat,
        'duplicateKeywords': duplicate_keywords,
        'headlines': headlines,
        'descriptions': descriptions,
        'negativeKeywords': negatives,
        'sitelinks': sitelinks,
        'callouts': callouts,
        'landingPageId': landing_id,
        'conversionTracking': bool(config.get('conversionTracking',
                                              False)),
        'explanation': dict(explanation),
    }


def _negative_coverage(negatives):
    """Fraction of suggested negative themes the student covered."""
    if not NEGATIVE_SUGGESTIONS:
        return 0.0
    covered = sum(
        1 for suggestion in NEGATIVE_SUGGESTIONS
        if any(suggestion in neg or neg in suggestion
               for neg in negatives)
    )
    return covered / len(NEGATIVE_SUGGESTIONS)


def _rsa_quality(cfg, themes_present):
    """RSA quality 0..1 from headline/description quality, counts and
    message match (headline themes covering the keyword themes)."""
    headlines = [_HEADLINES[h] for h in cfg['headlines']]
    descriptions = [_DESCRIPTIONS[d] for d in cfg['descriptions']]
    hq = (sum(h['quality'] for h in headlines) / len(headlines)
          if headlines else 0.0)
    dq = (sum(d['quality'] for d in descriptions) / len(descriptions)
          if descriptions else 0.0)
    headline_themes = {h['theme'] for h in headlines}
    if themes_present:
        theme_cov = (len(themes_present & headline_themes)
                     / len(themes_present))
    else:
        theme_cov = 0.0
    quality = (0.40 * hq
               + 0.15 * min(len(headlines) / 10, 1.0)
               + 0.20 * dq
               + 0.10 * min(len(descriptions) / 4, 1.0)
               + 0.15 * theme_cov)
    misleading = sum(1 for h in headlines if h['misleading'])
    quality -= 0.08 * misleading
    return max(0.0, min(1.0, quality)), misleading, theme_cov


def _landing_factor(page):
    """Conversion-rate multiplier for a landing page."""
    score = (0.45 * page['relevance'] + 0.25 * page['quality']
             + 0.15 * page['speed'] + 0.15 * page['trust']) / 100
    factor = 0.45 + 0.70 * (score ** 1.2)
    if page['relevance'] < 15:      # severe message mismatch
        factor *= 0.40
    return factor, score


# --- Simulation model ---------------------------------------------------------
# Closed-form, per keyword, then budget pacing. Match type trades volume
# against intent; broad match dilutes relevance unless negative keywords
# prune the waste. RSA quality and landing-page quality move CTR, CPC
# (quality-score-like effect) and conversion rate. Bidding strategy and
# objective shift volume/CPC/conversion rate in the directions a student
# should expect.

_MATCH_VOLUME = {'exact': 0.50, 'phrase': 0.85, 'broad': 1.70}
_MATCH_CPC = {'exact': 1.08, 'phrase': 1.00, 'broad': 0.88}
_BASE_CTR = {'transactional': 0.060, 'commercial': 0.045,
             'informational': 0.022}
_BASE_CVR = {'transactional': 0.062, 'commercial': 0.042,
             'informational': 0.012}

# strategy -> (impression share, cpc, conversion rate) multipliers.
# Conversion-based strategies degrade sharply without tracking: they are
# bidding blind. Tracking itself does not change real purchases, only
# measurement and automated bidding quality.
_BIDDING_EFFECTS = {
    'maximize_conversions': (1.00, 1.10, 1.12),
    'target_cpa': (0.85, 1.05, 1.06),
    'maximize_conversion_value': (0.95, 1.08, 1.00),
    'maximize_clicks': (1.10, 0.90, 0.85),
    'manual_cpc': (0.90, 1.00, 0.98),
    'target_impression_share': (1.30, 1.15, 0.70),
}
_BIDDING_NEEDS_TRACKING = {'maximize_conversions', 'target_cpa',
                           'maximize_conversion_value'}

# objective -> (impression share, ctr, conversion rate) multipliers
_OBJECTIVE_EFFECTS = {
    'sales': (1.00, 1.00, 1.00),
    'leads': (0.95, 0.98, 0.80),
    'traffic': (1.15, 1.15, 0.55),
    'awareness': (1.35, 0.80, 0.35),
}

# Deterministic day-of-week pattern, day 1 = Monday. Weekend shopping
# peaks for clothing.
_DOW_WEIGHTS = [0.92, 0.94, 0.97, 1.00, 1.08, 1.24, 1.14]


def _effective_relevance(keyword, match_type, neg_coverage):
    rel = keyword['relevance']
    if match_type == 'exact':
        return min(1.0, rel * 1.02)
    if match_type == 'phrase':
        return rel * (0.95 + 0.05 * neg_coverage)
    return rel * (0.70 + 0.25 * neg_coverage)  # broad: waste, pruned
                                                # by negative keywords


def _simulate_normalised(cfg):
    """Return (metrics, daily, explanations, warnings, diagnostics)."""
    entries = [(kid, mt) for g in cfg['groups'] for kid, mt in g['entries']]
    keywords = [_KEYWORDS[kid] for kid, _ in entries]
    themes_present = {k['adGroup'] for k in keywords} & _THEMES
    neg_coverage = _negative_coverage(cfg['negativeKeywords'])
    rsa_q, misleading_count, _ = _rsa_quality(cfg, themes_present)
    page = _LANDING_BY_ID[cfg['landingPageId']]
    landing_factor, landing_score = _landing_factor(page)

    share_b, cpc_b, cvr_b = _BIDDING_EFFECTS[cfg['biddingStrategy']]
    if (cfg['biddingStrategy'] in _BIDDING_NEEDS_TRACKING
            and not cfg['conversionTracking']):
        cvr_b *= 0.72       # automated bidding with no conversion data
        share_b *= 0.95
    share_o, ctr_o, cvr_o = _OBJECTIVE_EFFECTS[cfg['objective']]

    asset_ctr = 1.0
    if len(cfg['sitelinks']) >= 2:
        asset_ctr += 0.04
    if len(cfg['callouts']) >= 2:
        asset_ctr += 0.04
    rsa_ctr = 0.78 + 0.40 * rsa_q
    rsa_cvr = 0.88 + 0.24 * rsa_q - min(0.10 * misleading_count, 0.20)
    # Quality-score-like CPC effect: relevant ads + landing page are
    # cheaper per click; poor quality pays a premium.
    quality01 = 0.5 * rsa_q + 0.5 * landing_score
    quality_cpc = 1.06 - 0.16 * quality01

    base_share = min(0.95, 0.62 * share_b * share_o)

    imp_pot = clicks_pot = cost_pot = conv_pot = 0.0
    blocked_relevant = []
    for keyword, (_, match_type) in zip(keywords, entries):
        rel_eff = _effective_relevance(keyword, match_type, neg_coverage)
        impressions = (keyword['monthlySearches']
                       * _MATCH_VOLUME[match_type] * base_share)
        # A negative keyword contained in the keyword text blocks most
        # of that keyword's traffic - helpful for junk terms, harmful
        # when it blocks a relevant keyword the student is paying for.
        blockers = [n for n in cfg['negativeKeywords']
                    if n and n in keyword['text']]
        if blockers:
            impressions *= 0.15
            if keyword['relevance'] >= 0.6:
                blocked_relevant.append(keyword['text'])
        ctr = (_BASE_CTR[keyword['intent']]
               * (0.40 + 0.75 * rel_eff)
               * rsa_ctr * asset_ctr * ctr_o)
        ctr = min(ctr, 0.18)
        clicks = impressions * ctr
        cpc = (keyword['estimatedCpc'] * _MATCH_CPC[match_type]
               * cpc_b * quality_cpc)
        cvr = (_BASE_CVR[keyword['intent']]
               * (rel_eff ** 0.8)
               * landing_factor * rsa_cvr * cvr_b * cvr_o)
        imp_pot += impressions
        clicks_pot += clicks
        cost_pot += clicks * cpc
        conv_pot += clicks * cvr

    budget = cfg['monthlyBudget']
    if cost_pot > 0 and budget < cost_pot:
        scale = budget / cost_pot        # budget-limited: lost IS
    elif cost_pot == 0:
        scale = 0.0
    else:
        scale = 1.0                      # demand-limited: unspent budget

    impressions = int(round(imp_pot * scale))
    clicks = int(round(clicks_pot * scale))
    cost = round(min(cost_pot * scale, budget), 2)
    conversions = int(round(conv_pot * scale))
    if clicks == 0:
        conversions = 0
    revenue = round(float(conversions * AOV), 2)
    metrics = {
        'impressions': impressions,
        'clicks': clicks,
        'ctr': round(clicks / impressions, 4) if impressions else 0.0,
        'avgCpc': round(cost / clicks, 2) if clicks else 0.0,
        'cost': cost,
        'conversions': conversions,
        'conversionRate': (round(conversions / clicks, 4)
                           if clicks else 0.0),
        'cpa': round(cost / conversions, 2) if conversions else None,
        'revenue': revenue,
        'roas': round(revenue / cost, 3) if cost else 0.0,
        'grossProfit': round(revenue * GROSS_MARGIN_PCT / 100 - cost, 2),
    }

    daily = _daily_breakdown(metrics)
    warnings, explanations = _narrate(
        cfg, metrics, entries, keywords, neg_coverage, misleading_count,
        page, cost_pot, scale, blocked_relevant)
    diagnostics = {
        'demandCost': cost_pot,
        'scale': scale,
        'negCoverage': neg_coverage,
        'rsaQuality': rsa_q,
        'misleadingCount': misleading_count,
        'landingScore': landing_score,
    }
    return metrics, daily, explanations, warnings, diagnostics


def _allocate(total_units, weights):
    """Split an integer total across weights (largest remainder)."""
    weight_sum = sum(weights)
    raw = [total_units * w / weight_sum for w in weights]
    units = [int(r) for r in raw]
    remainder = total_units - sum(units)
    order = sorted(range(len(weights)),
                   key=lambda i: (-(raw[i] - units[i]), i))
    for i in order[:remainder]:
        units[i] += 1
    return units


def _daily_breakdown(metrics):
    weights = [_DOW_WEIGHTS[d % 7] for d in range(DAYS)]
    impressions = _allocate(metrics['impressions'], weights)
    clicks = _allocate(metrics['clicks'], weights)
    conversions = _allocate(metrics['conversions'], weights)
    cost_paise = _allocate(int(round(metrics['cost'] * 100)), weights)
    revenue_paise = _allocate(int(round(metrics['revenue'] * 100)),
                               weights)
    return [
        {
            'day': d + 1,
            'impressions': impressions[d],
            'clicks': clicks[d],
            'cost': cost_paise[d] / 100,
            'conversions': conversions[d],
            'revenue': revenue_paise[d] / 100,
        }
        for d in range(DAYS)
    ]


def _inr(amount):
    return f'₹{amount:,.0f}'


def _narrate(cfg, metrics, entries, keywords, neg_coverage,
             misleading_count, page, demand_cost, scale,
             blocked_relevant):
    warnings, explanations = [], []
    budget = cfg['monthlyBudget']
    broad_share = (sum(1 for _, mt in entries if mt == 'broad')
                   / len(entries))
    irrelevant_share = (sum(1 for k in keywords if k['relevance'] < 0.3)
                        / len(keywords))

    if budget > MONTHLY_BUDGET * OVERSPEND_CRITICAL_MULTIPLIER:
        warnings.append(
            f'Monthly budget {_inr(budget)} is far above the assigned '
            f'{_inr(MONTHLY_BUDGET)} budget for this exercise.')
    elif budget > MONTHLY_BUDGET:
        warnings.append(
            f'Monthly budget {_inr(budget)} exceeds the assigned '
            f'{_inr(MONTHLY_BUDGET)} budget.')
    if budget == 0:
        warnings.append('Monthly budget is ₹0, so the campaign cannot '
                        'show ads at all.')
    if scale < 1.0 and demand_cost > budget * 3 and budget > 0:
        warnings.append(
            'Limited by budget: demand is far above the budget, so the '
            'daily budget is exhausted early each day and many searches '
            'never see the ad (lost impression share).')
    elif scale < 1.0 and budget > 0:
        warnings.append(
            'Limited by budget: the campaign could spend more if the '
            'budget allowed (lost impression share).')
    if scale >= 1.0 and budget > 0 and metrics['cost'] < budget * 0.6:
        warnings.append(
            f"Budget unspent: only {_inr(metrics['cost'])} of "
            f"{_inr(budget)} was spent because keyword volume/bids are "
            'too narrow to use the budget. Add relevant keywords or '
            'broaden match types carefully.')
    if not cfg['conversionTracking']:
        warnings.append(
            'Conversion tracking is off: purchases cannot be measured, '
            'so results cannot be judged or optimised reliably.')
        if cfg['biddingStrategy'] in _BIDDING_NEEDS_TRACKING:
            warnings.append(
                'The chosen bidding strategy needs conversion data, but '
                'tracking is off, so automated bidding is effectively '
                'bidding blind.')
    if broad_share >= 0.5 and neg_coverage < 0.35:
        warnings.append(
            'Most keywords use broad match with few negative keywords: '
            'ads show for loosely related searches and waste budget.')
    if irrelevant_share >= 0.3:
        warnings.append(
            'Many selected keywords are unrelated to what the business '
            'sells; those clicks rarely become purchases.')
    if misleading_count:
        warnings.append(
            'A selected headline makes a claim the business cannot '
            'prove. Misleading claims break trust, can get ads '
            'disapproved, and are a critical failure in this exercise.')
    if page['severe']:
        warnings.append(
            'Severe landing-page mismatch: the landing page has almost '
            'nothing to do with the ad, so visitors leave without '
            'buying.')
    elif page['relevance'] < 60:
        warnings.append(
            'The landing page only loosely matches the ad; a dedicated '
            'collection page usually converts far better.')
    if cfg['objective'] != 'sales':
        warnings.append(
            'The campaign objective does not match the business goal of '
            'purchases, so optimisation favours the wrong outcome.')
    if blocked_relevant:
        warnings.append(
            'A negative keyword is blocking relevant traffic for: '
            + ', '.join(sorted(set(blocked_relevant))[:3]) + '.')
    if cfg['duplicateKeywords']:
        warnings.append(
            f"{cfg['duplicateKeywords']} duplicate keyword(s) were "
            'ignored; each keyword should appear once.')
    if len(cfg['headlines']) < 3:
        warnings.append(
            'Responsive search ads need at least 3 headlines; more '
            'varied headlines give Google better combinations to test.')
    if metrics['conversions'] == 0 and metrics['cost'] > 0:
        warnings.append(
            'No conversions were simulated: the spend produced clicks '
            'but no purchases, so CPA cannot be calculated.')

    explanations.append(
        f"Simulated 30 days: {metrics['impressions']:,} impressions, "
        f"{metrics['clicks']:,} clicks at an average CPC of "
        f"{_inr(metrics['avgCpc'])}, costing {_inr(metrics['cost'])} "
        f"of the {_inr(budget)} budget.")
    if metrics['conversions']:
        explanations.append(
            f"{metrics['conversions']} purchases at an average order "
            f"value of {_inr(AOV)} produced {_inr(metrics['revenue'])} "
            f"revenue (ROAS {metrics['roas']:.2f}). CPA was "
            f"{_inr(metrics['cpa'])} against a break-even CPA of about "
            f"{_inr(BREAK_EVEN_CPA)} and a healthy CPA of "
            f"{_inr(HEALTHY_CPA)} or less.")
        if metrics['cpa'] <= HEALTHY_CPA:
            explanations.append(
                'CPA is in the healthy range: each order leaves gross '
                'profit after ad spend.')
        elif metrics['cpa'] <= BREAK_EVEN_CPA:
            explanations.append(
                'CPA is below break-even but above the healthy range: '
                'the campaign makes a small contribution per order and '
                'needs optimisation.')
        else:
            explanations.append(
                'CPA is above break-even: ad spend per order exceeds '
                'the gross profit per order, so the campaign loses '
                'money on each sale.')
    else:
        explanations.append(
            'No purchases were simulated, so there is no revenue and '
            'CPA is undefined. Check keyword intent, ad-to-landing-page '
            'match and budget before anything else.')
    explanations.append(
        'Daily results follow a day-of-week pattern (weekend shopping '
        'peaks) and always sum to the 30-day totals.')
    return warnings, explanations


def simulate_campaign(config):
    """Simulate 30 days for a campaign config. Deterministic.

    Returns {simulated, engineVersion, metrics, daily, explanations,
    warnings}. Raises ValueError on an invalid config.
    """
    cfg = _normalise_config(config)
    metrics, daily, explanations, warnings, _ = _simulate_normalised(cfg)
    return {
        'simulated': True,
        'engineVersion': ENGINE_VERSION,
        'metrics': metrics,
        'daily': daily,
        'explanations': explanations,
        'warnings': warnings,
    }


# --- Scoring ------------------------------------------------------------------

def _score_structure(cfg, feedback):
    groups = [g for g in cfg['groups'] if g['entries']]
    count = len(groups)
    if cfg['flat']:
        count_score = 1.0
        feedback.append(
            'Structure: keywords were submitted as one flat list. '
            'Organise them into 3 themed ad groups so ads can match '
            'each theme.')
    elif count == 3:
        count_score = 5.0
    elif count == 2:
        count_score = 3.0
    elif count == 4:
        count_score = 3.5
    elif count == 1:
        count_score = 1.0
    else:
        count_score = 2.0
    if not cfg['flat'] and count != 3:
        feedback.append(
            f'Structure: {count} ad group(s) found; the brief asks for '
            '3 themed ad groups (t-shirts, kurtis, jeans).')

    def size_score(n):
        if 8 <= n <= 10:
            return 1.0
        if 5 <= n <= 7 or 11 <= n <= 12:
            return 0.6
        if 3 <= n <= 4:
            return 0.35
        if n > 12:
            return 0.4
        if n >= 1:
            return 0.2
        return 0.0

    sizes = [len(g['entries']) for g in groups]
    size_total = 5.0 * (sum(size_score(n) for n in sizes) / len(sizes)
                        if sizes else 0.0)
    if any(not (8 <= n <= 10) for n in sizes):
        feedback.append(
            'Structure: aim for 8-10 closely related keywords per ad '
            f'group (found sizes: {sizes}).')

    purity_total = 0.0
    for group in groups:
        themes = [_KEYWORDS[kid]['adGroup'] for kid, _ in group['entries']]
        themed = [t for t in themes if t in _THEMES]
        if not themed:
            continue
        majority = max(themed.count(t) for t in set(themed))
        purity_total += majority / len(themes)
    purity = 4.0 * (purity_total / len(groups) if groups else 0.0)
    if purity < 3.2:
        feedback.append(
            'Structure: ad groups mix unrelated themes. Each ad group '
            'should contain one product theme so the ad can speak '
            'directly to that search.')

    duplicate_score = max(0.0, 1.0 - 0.25 * cfg['duplicateKeywords'])
    return round(min(RUBRIC['structure'],
                     count_score + size_total + purity
                     + duplicate_score), 2)


def _score_keywords(cfg, entries, keywords, neg_coverage, feedback):
    avg_rel = sum(k['relevance'] for k in keywords) / len(keywords)
    relevant_share = (sum(1 for k in keywords if k['relevance'] >= 0.6)
                      / len(keywords))
    score = 7.0 * avg_rel + 4.0 * relevant_share
    if avg_rel < 0.6:
        feedback.append(
            'Keywords: many selected keywords do not match what the '
            'business sells. Favour transactional searches for '
            't-shirts, kurtis and jeans.')

    broad_share = (sum(1 for _, mt in entries if mt == 'broad')
                   / len(entries))
    match_score = 4.0 * (1.0 - broad_share) \
        + 2.0 * broad_share * neg_coverage
    score += min(4.0, match_score)
    if broad_share > 0.5:
        feedback.append(
            'Match types: broad match dominates. Exact and phrase '
            'match keep spend on high-intent searches; use broad only '
            'with strong negative keywords.')

    score += 4.0 * min(neg_coverage / 0.66, 1.0)
    if neg_coverage < 0.35:
        feedback.append(
            'Negative keywords: too few. Add negatives such as free, '
            'jobs, wholesale and how-to terms so budget is not wasted '
            'on searches that will never buy.')

    total = len(keywords)
    if 24 <= total <= 30:
        score += 1.0
    elif 15 <= total <= 36:
        score += 0.6
    elif total >= 8:
        score += 0.3
    return round(min(RUBRIC['keywords'], score), 2)


def _score_rsa(cfg, themes_present, misleading_count, feedback):
    headlines = [_HEADLINES[h] for h in cfg['headlines']]
    descriptions = [_DESCRIPTIONS[d] for d in cfg['descriptions']]
    hq = (sum(h['quality'] for h in headlines) / len(headlines)
          if headlines else 0.0)
    dq = (sum(d['quality'] for d in descriptions) / len(descriptions)
          if descriptions else 0.0)
    score = 6.0 * (0.6 * hq + 0.4 * min(len(headlines) / 10, 1.0))
    score += 3.0 * (0.6 * dq + 0.4 * min(len(descriptions) / 4, 1.0))

    headline_themes = {h['theme'] for h in headlines}
    theme_cov = (len(themes_present & headline_themes)
                 / len(themes_present) if themes_present else 0.0)
    score += 3.0 * theme_cov
    if theme_cov < 1.0 and themes_present:
        feedback.append(
            'RSA/message match: headlines do not cover every ad-group '
            'theme. Each theme needs headlines that name the product '
            'the searcher asked for.')
    if len(headlines) < 8:
        feedback.append(
            'RSA: add more varied headlines (aim for 8-15) so Google '
            'can test combinations.')
    if hq and hq < 0.6:
        feedback.append(
            'RSA: several headlines are vague. Specific headlines with '
            'products, prices, delivery and returns work better.')

    assets = 0.0
    if len(cfg['sitelinks']) >= 2:
        assets += 1.0
    elif cfg['sitelinks']:
        assets += 0.5
    if len(cfg['callouts']) >= 2:
        assets += 1.0
    elif cfg['callouts']:
        assets += 0.5
    score += assets
    if assets < 2.0:
        feedback.append(
            'Assets: add at least 2 sitelinks and 2 callouts to make '
            'the ad bigger and more useful.')

    if misleading_count == 0:
        score += 1.0
    else:
        feedback.append(
            'RSA: a headline makes an unprovable claim. Never promise '
            'free products or guaranteed lowest prices.')
    return round(min(RUBRIC['rsa'], score), 2)


def _score_budget_bidding(cfg, feedback):
    budget = cfg['monthlyBudget']
    if budget == MONTHLY_BUDGET:
        score = 5.0
    elif MONTHLY_BUDGET * 0.9 <= budget < MONTHLY_BUDGET:
        score = 4.0
    elif MONTHLY_BUDGET < budget <= MONTHLY_BUDGET * 1.1:
        score = 3.0
    elif budget < MONTHLY_BUDGET * 0.9:
        score = 5.0 * max(budget, 0) / MONTHLY_BUDGET * 0.8
        feedback.append(
            'Budget: well below the assigned ₹20,000, so the campaign '
            'cannot gather enough data or sales.')
    else:
        score = max(0.0, 3.0 - (budget / MONTHLY_BUDGET - 1.1) * 3.0)
        feedback.append(
            'Budget: above the assigned ₹20,000. In a real account '
            'overspending a client budget is a serious error.')

    objective_score = {'sales': 4.0, 'leads': 2.0, 'traffic': 1.0,
                       'awareness': 0.5}[cfg['objective']]
    score += objective_score
    if cfg['objective'] != 'sales':
        feedback.append(
            'Objective: the business goal is purchases, so the '
            'campaign objective should be Sales.')

    tracking = cfg['conversionTracking']
    strategy_score = {
        'maximize_conversions': 6.0 if tracking else 2.0,
        'target_cpa': 5.5 if tracking else 1.5,
        'maximize_conversion_value': 5.0 if tracking else 1.5,
        'manual_cpc': 3.5,
        'maximize_clicks': 2.0,
        'target_impression_share': 1.0,
    }[cfg['biddingStrategy']]
    score += strategy_score
    if cfg['biddingStrategy'] == 'maximize_clicks':
        feedback.append(
            'Bidding: Maximise clicks buys traffic, not purchases. '
            'With conversion tracking on, Maximise conversions (later '
            'Target CPA) fits a sales goal better.')
    elif cfg['biddingStrategy'] in _BIDDING_NEEDS_TRACKING \
            and not tracking:
        feedback.append(
            'Bidding: conversion-based bidding cannot work while '
            'conversion tracking is off.')
    return round(min(RUBRIC['budgetBidding'], score), 2)


def _score_performance(metrics, feedback):
    score = 0.0
    cpa = metrics['cpa']
    if cpa is None:
        feedback.append(
            'Performance: no conversions, so there is no CPA or ROAS '
            'to judge. Fix intent, landing page and tracking first.')
    elif cpa <= HEALTHY_CPA:
        score += 5.0
    elif cpa <= BREAK_EVEN_CPA:
        # Linear between healthy (5) and break-even (3).
        score += 5.0 - 2.0 * (cpa - HEALTHY_CPA) \
            / (BREAK_EVEN_CPA - HEALTHY_CPA)
        feedback.append(
            f'Performance: CPA {_inr(cpa)} is profitable but above '
            'the healthy ₹500. Tighten match types and negatives to '
            'improve it.')
    elif cpa <= 1000:
        score += 3.0 - 1.5 * (cpa - BREAK_EVEN_CPA) / 250
        feedback.append(
            f'Performance: CPA {_inr(cpa)} is above break-even '
            '(about ₹750), so each order loses money.')
    elif cpa <= 1500:
        score += 0.5
        feedback.append(
            f'Performance: CPA {_inr(cpa)} is far above break-even '
            '(about ₹750).')
    else:
        feedback.append(
            f'Performance: CPA {_inr(cpa)} is far above break-even '
            '(about ₹750).')

    roas = metrics['roas']
    if roas >= HEALTHY_ROAS:
        score += 2.0
    elif roas >= BREAK_EVEN_ROAS:
        score += 1.2 + 0.8 * (roas - BREAK_EVEN_ROAS)
    elif roas > 0:
        score += 0.6 * roas / BREAK_EVEN_ROAS

    conversions = metrics['conversions']
    if conversions >= 30:
        score += 2.0
    elif conversions >= 15:
        score += 1.2
    elif conversions >= 5:
        score += 0.6
    elif conversions >= 1:
        score += 0.3

    utilisation = min(metrics['cost'], MONTHLY_BUDGET) / MONTHLY_BUDGET
    if utilisation >= 0.75:
        score += 1.0
    elif utilisation >= 0.4:
        score += 0.5
    elif utilisation > 0:
        score += 0.2
    return round(min(RUBRIC['performance'], score), 2)


def score_campaign(config, result=None, passing_score=PASSING_SCORE):
    """Score a campaign config against the 100-point rubric.

    ``result`` may be omitted (the campaign is simulated), a full
    ``simulate_campaign`` result, or a bare metrics dict. Mastery needs
    ``total >= passing_score`` AND no critical failures. Raises
    ValueError on an invalid config or passing score.
    """
    if isinstance(passing_score, bool) \
            or not isinstance(passing_score, (int, float)) \
            or not 0 <= passing_score <= 100:
        raise ValueError('passing_score must be a number between 0 '
                         'and 100')
    cfg = _normalise_config(config)
    metrics, _, _, _, diag = _simulate_normalised(cfg)
    if result is not None:
        if isinstance(result, dict) and isinstance(
                result.get('metrics'), dict):
            metrics = result['metrics']
        elif isinstance(result, dict) and 'cost' in result:
            metrics = result
        else:
            raise ValueError('result must be a simulate_campaign result '
                             'or a metrics dict')

    entries = [(kid, mt) for g in cfg['groups'] for kid, mt in g['entries']]
    keywords = [_KEYWORDS[kid] for kid, _ in entries]
    themes_present = {k['adGroup'] for k in keywords} & _THEMES
    page = _LANDING_BY_ID[cfg['landingPageId']]
    feedback = []

    breakdown = {
        'structure': _score_structure(cfg, feedback),
        'keywords': _score_keywords(cfg, entries, keywords,
                                    diag['negCoverage'], feedback),
        'rsa': _score_rsa(cfg, themes_present, diag['misleadingCount'],
                          feedback),
        'budgetBidding': _score_budget_bidding(cfg, feedback),
        'conversionTracking': (float(RUBRIC['conversionTracking'])
                               if cfg['conversionTracking'] else 0.0),
        'performance': _score_performance(metrics, feedback),
        'explanation': 0.0,
    }
    per_question = RUBRIC['explanation'] / len(_QUESTIONS)
    for question in _QUESTIONS:
        answer = cfg['explanation'].get(question['id'])
        if answer == question['correct']:
            breakdown['explanation'] += per_question
        elif answer is None:
            feedback.append(
                'Explanation: a question was left unanswered.')
        else:
            feedback.append(
                'Explanation: revisit the optimisation question - '
                'think about intent, match types, negatives and '
                'landing-page match before budget changes.')
    breakdown['explanation'] = round(breakdown['explanation'], 2)

    critical = []
    if not cfg['conversionTracking']:
        critical.append({
            'code': 'no_conversion_tracking',
            'message': 'Conversion tracking is off, so purchases '
                       'cannot be measured or optimised.',
        })
        feedback.append(
            'Conversion tracking: turn it on and verify a test '
            'purchase before spending.')
    irrelevant_share = (sum(1 for k in keywords if k['relevance'] < 0.3)
                        / len(keywords))
    if irrelevant_share > 0.5:
        critical.append({
            'code': 'unrelated_keywords_majority',
            'message': 'Most selected keywords are unrelated to what '
                       'the business sells.',
        })
    if diag['misleadingCount']:
        critical.append({
            'code': 'misleading_headline',
            'message': 'A selected headline makes a misleading claim '
                       'the business cannot prove.',
        })
    if page['severe']:
        critical.append({
            'code': 'severe_landing_mismatch',
            'message': 'The landing page is severely mismatched with '
                       'the ad and keywords.',
        })
    if cfg['monthlyBudget'] > MONTHLY_BUDGET \
            * OVERSPEND_CRITICAL_MULTIPLIER:
        critical.append({
            'code': 'gross_overspend',
            'message': f"Monthly budget {_inr(cfg['monthlyBudget'])} "
                       f"far exceeds the assigned "
                       f"{_inr(MONTHLY_BUDGET)} budget.",
        })

    total = round(sum(breakdown.values()), 2)
    total = max(0.0, min(100.0, total))
    mastery = total >= passing_score and not critical
    if mastery:
        feedback.append(
            f'Mastery achieved: {total:g}/100 with no critical '
            'failures.')
    elif critical:
        feedback.append(
            'Not yet mastery: critical failure(s) must be fixed even '
            'if the numeric score is high.')
    else:
        feedback.append(
            f'Not yet mastery: {total:g}/100 is below the '
            f'{passing_score:g} passing score.')

    return {
        'total': total,
        'breakdown': breakdown,
        'criticalFailures': critical,
        'mastery': mastery,
        'passingScore': passing_score,
        'feedback': feedback,
        'result': metrics,
    }


# --- Golden fixtures ------------------------------------------------------------
# Used by tests and smoke checks. 'strong' should reach mastery with a
# healthy CPA, 'average' should sit around break-even, and 'weak' should
# fail badly (very high CPA and/or critical failures).

def _group(name, keyword_ids, match_types=None):
    return {'name': name, 'keywordIds': list(keyword_ids),
            'matchTypes': dict(match_types or {})}


def fixture_config(name):
    """Return a fresh config dict for 'strong', 'average' or 'weak'."""
    if name == 'strong':
        tshirts = ['kw-buy-cotton-tshirts', 'kw-mens-cotton-tshirts',
                   'kw-plain-tshirts-men', 'kw-printed-tshirts',
                   'kw-tshirts-under-499',
                   'kw-oversized-tshirts-women', 'kw-graphic-tees',
                   'kw-best-tshirt-brands']
        kurtis = ['kw-buy-kurtis', 'kw-cotton-kurtis',
                  'kw-ethnic-wear-women', 'kw-festive-kurtis',
                  'kw-anarkali-kurtis', 'kw-kurtis-under-999',
                  'kw-office-kurtis', 'kw-designer-kurtis']
        jeans = ['kw-buy-jeans-men', 'kw-womens-jeans',
                 'kw-slim-fit-jeans', 'kw-stretchable-jeans',
                 'kw-jeans-under-999', 'kw-straight-fit-jeans',
                 'kw-black-jeans', 'kw-best-jeans-brands']
        return {
            'objective': 'sales',
            'monthlyBudget': MONTHLY_BUDGET,
            'biddingStrategy': 'maximize_conversions',
            'adGroups': [
                _group('T-Shirts', tshirts,
                       {tshirts[0]: 'exact', tshirts[1]: 'exact'}),
                _group('Kurtis & Ethnic Wear', kurtis,
                       {kurtis[0]: 'exact', kurtis[1]: 'exact'}),
                _group('Jeans & Denim', jeans,
                       {jeans[0]: 'exact', jeans[1]: 'exact'}),
            ],
            'headlines': ['hl-cotton-tshirts-499', 'hl-shop-kurtis',
                          'hl-slim-fit-jeans', 'hl-free-shipping',
                          'hl-easy-returns', 'hl-cod',
                          'hl-ethnic-collection', 'hl-kurtis-under-999',
                          'hl-jeans-899', 'hl-printed-tees'],
            'descriptions': ['ds-cotton-range', 'ds-returns-cod',
                             'ds-honest-prices', 'ds-sizes'],
            'negativeKeywords': ['free', 'jobs', 'wholesale', 'how to',
                                 'diy', 'course', 'download', 'repair',
                                 'stitching', 'near me'],
            'sitelinks': ['sl-new-arrivals', 'sl-sale', 'sl-size-guide',
                          'sl-easy-returns'],
            'callouts': ['co-free-shipping', 'co-cod', 'co-returns',
                         'co-secure-payments'],
            'landingPageId': 'lp-collection',
            'conversionTracking': True,
            'explanation': {
                'q-cpa-above-breakeven': 'opt-pause-broad-add-negatives',
                'q-high-ctr-low-conversions': 'opt-landing-mismatch',
            },
        }
    if name == 'average':
        tshirts = ['kw-buy-cotton-tshirts', 'kw-mens-cotton-tshirts',
                   'kw-plain-tshirts-men', 'kw-printed-tshirts',
                   'kw-best-tshirt-brands', 'kw-tshirt-size-chart']
        kurtis = ['kw-buy-kurtis', 'kw-cotton-kurtis',
                  'kw-ethnic-wear-women', 'kw-kurtis-under-999',
                  'kw-kurti-neck-designs']
        jeans = ['kw-buy-jeans-men', 'kw-womens-jeans',
                 'kw-slim-fit-jeans', 'kw-jeans-size-guide']
        broad = {kid: 'broad' for kid in
                 tshirts[2:] + kurtis[2:] + jeans[1:]}
        return {
            'objective': 'sales',
            'monthlyBudget': MONTHLY_BUDGET,
            'biddingStrategy': 'maximize_clicks',
            'adGroups': [
                _group('T-Shirts', tshirts,
                       {k: v for k, v in broad.items() if k in tshirts}),
                _group('Kurtis', kurtis,
                       {k: v for k, v in broad.items() if k in kurtis}),
                _group('Jeans', jeans,
                       {k: v for k, v in broad.items() if k in jeans}),
            ],
            'headlines': ['hl-cotton-tshirts-499', 'hl-shop-kurtis',
                          'hl-free-shipping', 'hl-festive-sale',
                          'hl-welcome', 'hl-best-quality'],
            'descriptions': ['ds-cotton-range', 'ds-many-products'],
            'negativeKeywords': ['free', 'jobs', 'wholesale'],
            'sitelinks': ['sl-new-arrivals', 'sl-sale'],
            'callouts': [],
            'landingPageId': 'lp-homepage',
            'conversionTracking': True,
            'explanation': {
                'q-cpa-above-breakeven': 'opt-pause-broad-add-negatives',
                'q-high-ctr-low-conversions': 'opt-budget-too-low',
            },
        }
    if name == 'weak':
        keywords = ['kw-free-clothes', 'kw-smartphones', 'kw-watches',
                    'kw-running-shoes', 'kw-fashion-course',
                    'kw-clothing-jobs', 'kw-sewing-machine',
                    'kw-catalogue-pdf', 'kw-start-clothing-business',
                    'kw-buy-cotton-tshirts', 'kw-buy-kurtis', 'kw-sarees']
        return {
            'objective': 'traffic',
            'monthlyBudget': MONTHLY_BUDGET,
            'biddingStrategy': 'maximize_clicks',
            'adGroups': [
                _group('Campaign 1', keywords,
                       {kid: 'broad' for kid in keywords}),
            ],
            'headlines': ['hl-free-clothes', 'hl-welcome',
                          'hl-best-quality'],
            'descriptions': ['ds-many-products'],
            'negativeKeywords': [],
            'sitelinks': [],
            'callouts': [],
            'landingPageId': 'lp-mobile-accessories',
            'conversionTracking': False,
            'explanation': {
                'q-cpa-above-breakeven': 'opt-increase-budget',
                'q-high-ctr-low-conversions': 'opt-budget-too-low',
            },
        }
    raise ValueError(
        f"unknown fixture: {name!r} (expected 'strong', 'average' "
        "or 'weak')")


__all__ = [
    'ENGINE_VERSION',
    'get_scenario',
    'simulate_campaign',
    'score_campaign',
    'fixture_config',
]
