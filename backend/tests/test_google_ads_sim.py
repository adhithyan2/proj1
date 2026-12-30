"""LASAK Increment 3 tests: deterministic Google Ads simulation engine.

Pure-Python engine (no Flask/DB): scenario contract, golden fixtures,
edge cases, critical failures, rubric arithmetic and determinism.
"""
import copy
import json

import pytest

import google_ads_sim as sim


# --- Scenario contract -------------------------------------------------------

def test_scenario_shape_and_defaults():
    scenario = sim.get_scenario()
    json.dumps(scenario)  # must be JSON-serialisable
    assert scenario['simulated'] is True
    assert scenario['engineVersion'] == sim.ENGINE_VERSION == \
        'google-ads-sim-v1'
    assert scenario['label']
    business = scenario['business']
    for key in ('name', 'description', 'products', 'targetAudience',
                'location'):
        assert business[key]
    assert scenario['budget'] == {'monthlyBudget': 20000, 'days': 30,
                                  'dailyBudget': pytest.approx(666.67)}
    econ = scenario['economics']
    assert econ['aov'] == 1499
    assert econ['grossMarginPct'] == 50
    assert econ['grossProfitPerOrder'] == pytest.approx(749.5)
    assert econ['breakEvenCpa'] == pytest.approx(749.5)
    assert econ['breakEvenRoas'] == 2.0
    assert econ['healthyCpa'] == 500
    assert {o['id'] for o in scenario['objectives']} == {
        'sales', 'leads', 'traffic', 'awareness'}
    assert scenario['biddingStrategies']
    for strategy in scenario['biddingStrategies']:
        assert set(strategy) == {'id', 'label', 'description'}
    assert scenario['rubric'] == {
        'structure': 15, 'keywords': 20, 'rsa': 15, 'budgetBidding': 15,
        'conversionTracking': 10, 'performance': 10, 'explanation': 15,
        'total': 100, 'passingScore': 70}
    assert scenario['guidedHints']


def test_scenario_keyword_bank_and_assets():
    scenario = sim.get_scenario()
    bank = scenario['keywordBank']
    assert len(bank) >= 36
    assert len({k['adGroup'] for k in bank}) >= 3
    for keyword in bank:
        assert set(keyword) == {'id', 'text', 'adGroup',
                                'monthlySearches', 'competition',
                                'estimatedCpc', 'intent'}
    assert len({k['id'] for k in bank}) == len(bank)
    assert len(scenario['negativeSuggestions']) >= 10
    assert len(scenario['rsaHeadlines']) >= 14
    assert len(scenario['rsaDescriptions']) >= 6
    assert scenario['sitelinks'] and scenario['callouts']
    assert len(scenario['landingPages']) >= 4
    for page in scenario['landingPages']:
        assert set(page) == {'id', 'name', 'description', 'quality',
                             'relevance', 'speed', 'trust'}
    questions = scenario['explanationQuestions']
    assert len(questions) == 2
    for question in questions:
        assert set(question) == {'id', 'prompt', 'options'}
        assert len(question['options']) >= 3


def test_scenario_leaks_no_internal_answers():
    scenario = sim.get_scenario()
    for keyword in scenario['keywordBank']:
        assert 'relevance' not in keyword
    for headline in scenario['rsaHeadlines']:
        assert set(headline) == {'id', 'text'}
    dumped = json.dumps(scenario)
    assert 'correct' not in dumped
    assert 'misleading' not in dumped
    assert 'severe' not in dumped


def test_scenario_is_fresh_copy():
    scenario = sim.get_scenario()
    scenario['keywordBank'].clear()
    scenario['rubric']['structure'] = 999
    assert sim.get_scenario()['keywordBank']
    assert sim.get_scenario()['rubric']['structure'] == 15


# --- Golden fixtures -----------------------------------------------------------

def test_strong_fixture_targets():
    config = sim.fixture_config('strong')
    result = sim.simulate_campaign(config)
    metrics = result['metrics']
    assert result['simulated'] is True
    assert result['engineVersion'] == sim.ENGINE_VERSION
    assert 400 <= metrics['cpa'] <= 550
    assert 2.7 <= metrics['roas'] <= 3.7
    assert metrics['conversions'] >= 30
    assert 15000 <= metrics['cost'] <= 20000
    score = sim.score_campaign(config)
    assert score['criticalFailures'] == []
    assert score['mastery'] is True
    assert score['total'] >= 85


def test_average_fixture_targets():
    config = sim.fixture_config('average')
    metrics = sim.simulate_campaign(config)['metrics']
    assert 650 <= metrics['cpa'] <= 850
    score = sim.score_campaign(config)
    assert score['mastery'] is False
    assert score['total'] < sim.score_campaign(
        sim.fixture_config('strong'))['total']


def test_weak_fixture_targets():
    config = sim.fixture_config('weak')
    metrics = sim.simulate_campaign(config)['metrics']
    score = sim.score_campaign(config)
    assert metrics['cpa'] is None or metrics['cpa'] > 1200 \
        or score['criticalFailures']
    assert score['criticalFailures']
    assert score['mastery'] is False
    assert score['total'] < sim.score_campaign(
        sim.fixture_config('average'))['total']


def test_fixture_config_unknown_name_and_freshness():
    with pytest.raises(ValueError):
        sim.fixture_config('perfect')
    config = sim.fixture_config('strong')
    config['headlines'].clear()
    assert sim.fixture_config('strong')['headlines']


# --- Determinism, daily breakdown, budget pacing -------------------------------

def test_determinism():
    config = sim.fixture_config('average')
    assert sim.simulate_campaign(config) == sim.simulate_campaign(
        copy.deepcopy(config))
    assert sim.score_campaign(config) == sim.score_campaign(
        copy.deepcopy(config))


@pytest.mark.parametrize('name', ['strong', 'average', 'weak'])
def test_daily_breakdown_sums_to_totals(name):
    result = sim.simulate_campaign(sim.fixture_config(name))
    daily, metrics = result['daily'], result['metrics']
    assert len(daily) == 30
    assert [d['day'] for d in daily] == list(range(1, 31))
    assert sum(d['impressions'] for d in daily) == metrics['impressions']
    assert sum(d['clicks'] for d in daily) == metrics['clicks']
    assert sum(d['conversions'] for d in daily) == metrics['conversions']
    assert sum(d['cost'] for d in daily) == pytest.approx(
        metrics['cost'], abs=0.01)
    assert sum(d['revenue'] for d in daily) == pytest.approx(
        metrics['revenue'], abs=0.01)
    assert metrics['cost'] <= 20000


def test_budget_never_exceeded_and_pacing_warning():
    config = sim.fixture_config('strong')
    config['monthlyBudget'] = 5000
    result = sim.simulate_campaign(config)
    assert result['metrics']['cost'] <= 5000
    assert any('budget' in w.lower() for w in result['warnings'])
    # Daily spend is paced, not dumped on day 1.
    assert max(d['cost'] for d in result['daily']) < 5000 * 0.2


def test_metrics_internal_consistency():
    metrics = sim.simulate_campaign(sim.fixture_config('strong'))['metrics']
    assert metrics['ctr'] == pytest.approx(
        metrics['clicks'] / metrics['impressions'], abs=0.001)
    assert metrics['avgCpc'] == pytest.approx(
        metrics['cost'] / metrics['clicks'], abs=0.01)
    assert metrics['cpa'] == pytest.approx(
        metrics['cost'] / metrics['conversions'], abs=0.01)
    assert metrics['revenue'] == metrics['conversions'] * 1499
    assert metrics['roas'] == pytest.approx(
        metrics['revenue'] / metrics['cost'], abs=0.001)
    assert metrics['grossProfit'] == pytest.approx(
        metrics['revenue'] * 0.5 - metrics['cost'], abs=0.01)
    assert 0 <= metrics['ctr'] <= 1
    assert 0 <= metrics['conversionRate'] <= 1


# --- Edge cases ------------------------------------------------------------------

def test_zero_conversions_cpa_is_none():
    config = sim.fixture_config('strong')
    config['monthlyBudget'] = 100  # tiny budget: clicks, no purchases
    metrics = sim.simulate_campaign(config)['metrics']
    assert metrics['conversions'] == 0
    assert metrics['cpa'] is None
    assert metrics['revenue'] == 0
    assert metrics['roas'] == 0.0
    assert metrics['cost'] <= 100


def test_zero_budget():
    config = sim.fixture_config('strong')
    config['monthlyBudget'] = 0
    result = sim.simulate_campaign(config)
    assert result['metrics']['cost'] == 0
    assert result['metrics']['impressions'] == 0
    assert result['metrics']['cpa'] is None
    assert len(result['daily']) == 30


def test_unspendable_budget_warns():
    config = sim.fixture_config('strong')
    ids = ['kw-office-kurtis', 'kw-straight-fit-jeans',
           'kw-graphic-tees']
    config['adGroups'] = [{'name': 'Narrow', 'keywordIds': ids,
                           'matchTypes': {k: 'exact' for k in ids}}]
    result = sim.simulate_campaign(config)
    assert result['metrics']['cost'] < 20000 * 0.6
    assert any('unspent' in w.lower() for w in result['warnings'])


def test_low_volume_exact_match():
    impressions = {}
    for match_type in ('exact', 'phrase', 'broad'):
        config = sim.fixture_config('strong')
        config['adGroups'] = [{
            'name': 'One', 'keywordIds': ['kw-office-kurtis'],
            'matchTypes': {'kw-office-kurtis': match_type}}]
        impressions[match_type] = sim.simulate_campaign(
            config)['metrics']['impressions']
    assert impressions['exact'] < impressions['phrase'] \
        < impressions['broad']


def test_broad_match_worse_cpa_than_exact_without_negatives():
    cpas = {}
    for match_type in ('exact', 'broad'):
        config = sim.fixture_config('strong')
        for group in config['adGroups']:
            group['matchTypes'] = {k: match_type
                                   for k in group['keywordIds']}
        if match_type == 'broad':
            config['negativeKeywords'] = []
        cpas[match_type] = sim.simulate_campaign(config)['metrics']['cpa']
    assert cpas['broad'] > cpas['exact']


def test_negatives_improve_broad_match():
    cpas = {}
    for label, negatives in (('without', []),
                             ('with', None)):  # None = fixture negatives
        config = sim.fixture_config('strong')
        for group in config['adGroups']:
            group['matchTypes'] = {k: 'broad'
                                   for k in group['keywordIds']}
        if negatives is not None:
            config['negativeKeywords'] = negatives
        cpas[label] = sim.simulate_campaign(config)['metrics']['cpa']
    assert cpas['with'] < cpas['without']


def test_flat_keywords_fallback():
    config = sim.fixture_config('strong')
    keyword_ids = [k for g in config.pop('adGroups')
                   for k in g['keywordIds']]
    config['keywords'] = [{'id': k, 'matchType': 'phrase'}
                          for k in keyword_ids]
    metrics = sim.simulate_campaign(config)['metrics']
    assert metrics['conversions'] >= 30
    # Flat list simulates fine but scores poorly on structure.
    breakdown = sim.score_campaign(config)['breakdown']
    assert breakdown['structure'] < 15


def test_landing_page_and_tracking_effects():
    strong = sim.fixture_config('strong')
    good = sim.simulate_campaign(strong)['metrics']
    bad_landing = copy.deepcopy(strong)
    bad_landing['landingPageId'] = 'lp-blog'
    assert sim.simulate_campaign(bad_landing)['metrics']['cpa'] \
        > good['cpa']
    no_tracking = copy.deepcopy(strong)
    no_tracking['conversionTracking'] = False
    # Conversion-based bidding degrades without tracking data.
    assert sim.simulate_campaign(no_tracking)['metrics']['cpa'] \
        > good['cpa']


# --- Critical failures and rubric ------------------------------------------------

def _codes(score):
    return {c['code'] for c in score['criticalFailures']}


def test_critical_no_conversion_tracking():
    config = sim.fixture_config('strong')
    config['conversionTracking'] = False
    score = sim.score_campaign(config)
    assert 'no_conversion_tracking' in _codes(score)
    assert score['breakdown']['conversionTracking'] == 0
    assert score['mastery'] is False


def test_critical_unrelated_keywords_majority():
    config = sim.fixture_config('strong')
    ids = ['kw-free-clothes', 'kw-smartphones', 'kw-watches',
           'kw-clothing-jobs', 'kw-buy-kurtis']
    config['adGroups'] = [{'name': 'Mixed', 'keywordIds': ids,
                           'matchTypes': {}}]
    score = sim.score_campaign(config)
    assert 'unrelated_keywords_majority' in _codes(score)
    assert score['mastery'] is False


def test_critical_misleading_headline():
    config = sim.fixture_config('strong')
    config['headlines'] = config['headlines'] + ['hl-90-off']
    score = sim.score_campaign(config)
    assert 'misleading_headline' in _codes(score)
    assert score['mastery'] is False


def test_critical_severe_landing_mismatch():
    config = sim.fixture_config('strong')
    config['landingPageId'] = 'lp-mobile-accessories'
    score = sim.score_campaign(config)
    assert 'severe_landing_mismatch' in _codes(score)
    assert score['mastery'] is False


def test_critical_gross_overspend():
    config = sim.fixture_config('strong')
    config['monthlyBudget'] = 100000
    score = sim.score_campaign(config)
    assert 'gross_overspend' in _codes(score)
    assert score['mastery'] is False
    # A modest overspend loses marks but is not critical.
    config['monthlyBudget'] = 21000
    assert 'gross_overspend' not in _codes(sim.score_campaign(config))


@pytest.mark.parametrize('name', ['strong', 'average', 'weak'])
def test_rubric_breakdown_sums_to_total(name):
    score = sim.score_campaign(sim.fixture_config(name))
    maxima = {'structure': 15, 'keywords': 20, 'rsa': 15,
              'budgetBidding': 15, 'conversionTracking': 10,
              'performance': 10, 'explanation': 15}
    assert set(score['breakdown']) == set(maxima)
    for key, maximum in maxima.items():
        assert 0 <= score['breakdown'][key] <= maximum
    assert sum(score['breakdown'].values()) == pytest.approx(
        score['total'], abs=0.01)
    assert 0 <= score['total'] <= 100
    assert score['passingScore'] == 70
    assert score['feedback']
    assert score['result']['cost'] <= 20000


def test_explanation_scoring_correct_beats_wrong():
    correct = sim.score_campaign(sim.fixture_config('strong'))
    config = sim.fixture_config('strong')
    config['explanation'] = {
        'q-cpa-above-breakeven': 'opt-increase-budget',
        'q-high-ctr-low-conversions': 'opt-cpc-too-low'}
    wrong = sim.score_campaign(config)
    assert correct['breakdown']['explanation'] == 15
    assert wrong['breakdown']['explanation'] == 0
    assert correct['total'] > wrong['total']
    config['explanation'] = {}
    assert sim.score_campaign(config)['breakdown']['explanation'] == 0


def test_score_accepts_precomputed_result():
    config = sim.fixture_config('strong')
    result = sim.simulate_campaign(config)
    assert sim.score_campaign(config, result)['total'] == \
        sim.score_campaign(config)['total']
    assert sim.score_campaign(config, result['metrics'])['result'] == \
        result['metrics']
    with pytest.raises(ValueError):
        sim.score_campaign(config, {'nonsense': True})


def test_custom_passing_score():
    config = sim.fixture_config('average')
    total = sim.score_campaign(config)['total']
    assert sim.score_campaign(
        config, passing_score=total - 1)['mastery'] is True
    assert sim.score_campaign(
        config, passing_score=total + 1)['mastery'] is False
    with pytest.raises(ValueError):
        sim.score_campaign(config, passing_score=101)


# --- Invalid configs ---------------------------------------------------------------

@pytest.mark.parametrize('mutate', [
    lambda c: c.update(monthlyBudget=-1),
    lambda c: c.update(monthlyBudget='lots'),
    lambda c: c.update(objective='world-domination'),
    lambda c: c.update(biddingStrategy='yolo'),
    lambda c: c.update(landingPageId='lp-nowhere'),
    lambda c: c.pop('landingPageId'),
    lambda c: c.update(headlines=['hl-nope']),
    lambda c: c.update(descriptions=['ds-nope']),
    lambda c: c.update(sitelinks=['sl-nope']),
    lambda c: c.update(callouts=['co-nope']),
    lambda c: c.update(adGroups=[{'name': 'X',
                                  'keywordIds': ['kw-nope'],
                                  'matchTypes': {}}]),
    lambda c: c['adGroups'][0].update(
        matchTypes={'kw-buy-cotton-tshirts': 'fuzzy'}),
    lambda c: c.update(adGroups=[], keywords=[]),
    lambda c: c.update(explanation={'q-nope': 'opt-x'}),
    lambda c: c.update(explanation={
        'q-cpa-above-breakeven': 'opt-nope'}),
    lambda c: c.update(negativeKeywords=[42]),
])
def test_invalid_config_raises_value_error(mutate):
    config = sim.fixture_config('strong')
    mutate(config)
    with pytest.raises(ValueError):
        sim.simulate_campaign(config)
    with pytest.raises(ValueError):
        sim.score_campaign(config)


def test_non_dict_config_raises():
    with pytest.raises(ValueError):
        sim.simulate_campaign('strong please')
    with pytest.raises(ValueError):
        sim.simulate_campaign(None)
