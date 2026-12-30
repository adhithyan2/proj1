"""LASAK Increment 5 tests: deterministic P1 simulation engines.

Pure-Python engines (no Flask/DB): registry/scenario contracts, no
answer leakage, golden fixture bands, determinism, critical failures
and config validation for ga4, seo, meta_ads, social_content, email.
"""
import copy
import json

import pytest

import p1_sims as sims

SLUGS = ['ga4', 'seo', 'meta_ads', 'social_content', 'email']
EXPECTED = {  # slug -> (module_number, skill_code)
    'ga4': (9, 'analytics'),
    'seo': (3, 'seo'),
    'meta_ads': (7, 'meta_ads'),
    'social_content': (5, 'social'),
    'email': (8, 'content'),
}


# --- Registry and scenario contracts -----------------------------------------

def test_registry_shape():
    assert set(sims.SIMULATIONS) == set(SLUGS)
    for slug, entry in sims.SIMULATIONS.items():
        module_number, skill_code = EXPECTED[slug]
        assert entry['slug'] == slug
        assert entry['module_number'] == module_number
        assert entry['skill_code'] == skill_code
        assert entry['title']
        assert entry['engine_version'] == f'{slug}-sim-v1'
        for key in ('get_scenario', 'simulate', 'fixture_config'):
            assert callable(entry[key])


@pytest.mark.parametrize('slug', SLUGS)
def test_scenario_contract(slug):
    scenario = sims.SIMULATIONS[slug]['get_scenario']()
    json.dumps(scenario)  # JSON-serialisable
    assert scenario['slug'] == slug
    assert scenario['title'] == sims.SIMULATIONS[slug]['title']
    assert scenario['moduleNumber'] == EXPECTED[slug][0]
    assert scenario['simulated'] is True
    assert scenario['label']
    assert scenario['brief'] and scenario['instructions']
    assert scenario['passingScore'] == 70
    assert scenario['engineVersion'] == f'{slug}-sim-v1'
    assert scenario['decisions']
    for decision in scenario['decisions']:
        assert decision['field'] and decision['type']
        assert decision['label'] and decision['required'] is True
        if 'options' in decision:
            assert len(decision['options']) >= 2
            ids = [o['id'] for o in decision['options']]
            assert len(set(ids)) == len(ids)


_BANNED_KEY_PARTS = ('correct', 'relevance', 'weight', 'optimal',
                     'misleading', 'answer', 'marks', 'points')


def _all_keys(node):
    if isinstance(node, dict):
        for key, value in node.items():
            yield str(key)
            yield from _all_keys(value)
    elif isinstance(node, (list, tuple)):
        for item in node:
            yield from _all_keys(item)


@pytest.mark.parametrize('slug', SLUGS)
def test_scenario_leaks_no_answers(slug):
    scenario = sims.SIMULATIONS[slug]['get_scenario']()
    for key in _all_keys(scenario):
        lowered = key.lower()
        for banned in _BANNED_KEY_PARTS:
            assert banned not in lowered, (slug, key)
    dumped = json.dumps(scenario).lower()
    for banned in ('misleading', 'optimal', 'relevance'):
        assert banned not in dumped, (slug, banned)


@pytest.mark.parametrize('slug', SLUGS)
def test_scenario_is_fresh_copy(slug):
    scenario = sims.SIMULATIONS[slug]['get_scenario']()
    scenario['decisions'].clear()
    scenario['brief'] = 'mutated'
    fresh = sims.SIMULATIONS[slug]['get_scenario']()
    assert fresh['decisions'] and fresh['brief'] != 'mutated'


def test_seo_scenario_nested_freshness():
    scenario = sims.SIMULATIONS['seo']['get_scenario']()
    scenario['pages'][0]['title'] = 'mutated'
    scenario['siteFacts']['languages'].append('xx')
    fresh = sims.SIMULATIONS['seo']['get_scenario']()
    assert fresh['pages'][0]['title'] != 'mutated'
    assert fresh['siteFacts']['languages'] == ['en-IN']


# --- Fixture bands, result contract, determinism ------------------------------

@pytest.mark.parametrize('slug', SLUGS)
def test_fixture_bands_and_result_contract(slug):
    entry = sims.SIMULATIONS[slug]
    results = {}
    for name in ('strong', 'average', 'weak'):
        config = sims.fixture_config(slug, name)
        # Registry-bound fixture_config agrees with module-level one.
        assert entry['fixture_config'](name) == config
        result = entry['simulate'](config)
        results[name] = result
        json.dumps(result)
        assert result['simulated'] is True
        assert result['engineVersion'] == entry['engine_version']
        assert 0 <= result['score'] <= 100
        assert result['mastery'] is (
            result['score'] >= 70 and not result['criticalFailures'])
        assert isinstance(result['metrics'], dict) and result['metrics']
        assert result['explanations']
        assert all(isinstance(e, str) for e in result['explanations'])
        assert isinstance(result['weakSkills'], list)
        assert sum(f['max'] for f in result['feedback']) == 100
        assert sum(f['score'] for f in result['feedback']) == \
            pytest.approx(result['score'], abs=0.02)
        for area in result['feedback']:
            assert set(area) == {'area', 'score', 'max', 'comment'}
            assert 0 <= area['score'] <= area['max']
            assert area['comment']
    assert results['strong']['score'] >= 80
    assert results['strong']['mastery'] is True
    assert results['strong']['criticalFailures'] == []
    assert 45 <= results['average']['score'] <= 75
    assert results['weak']['score'] < 45 or \
        results['weak']['criticalFailures']
    assert results['weak']['mastery'] is False
    assert results['strong']['score'] > results['average']['score'] \
        > results['weak']['score']


@pytest.mark.parametrize('slug', SLUGS)
def test_determinism(slug):
    config = sims.fixture_config(slug, 'average')
    simulate = sims.SIMULATIONS[slug]['simulate']
    assert simulate(config) == simulate(copy.deepcopy(config))


def test_fixture_config_unknown_and_freshness():
    with pytest.raises(ValueError):
        sims.fixture_config('nope', 'strong')
    with pytest.raises(ValueError):
        sims.fixture_config('ga4', 'perfect')
    with pytest.raises(ValueError):
        sims.SIMULATIONS['seo']['fixture_config']('perfect')
    config = sims.fixture_config('seo', 'strong')
    config['issueIds'].clear()
    config['keywordPageAssignments'].clear()
    fresh = sims.fixture_config('seo', 'strong')
    assert fresh['issueIds'] and fresh['keywordPageAssignments']


@pytest.mark.parametrize('slug', SLUGS)
@pytest.mark.parametrize('bad', [None, [], 'config', 42])
def test_simulate_rejects_non_dict(slug, bad):
    with pytest.raises(ValueError):
        sims.SIMULATIONS[slug]['simulate'](bad)


# --- GA4 ----------------------------------------------------------------------

def test_ga4_calculated_metrics_from_report():
    result = sims.SIMULATIONS['ga4']['simulate'](
        sims.fixture_config('ga4', 'strong'))
    focus = result['metrics']['focusCampaign']
    assert focus['campaign'] == 'Search - Garam Masala Kits'
    assert focus['ctr'] == pytest.approx(0.065)
    assert focus['cpc'] == pytest.approx(20.0)
    assert focus['cpa'] == pytest.approx(400.0)
    assert focus['roas'] == pytest.approx(2.248, abs=0.001)
    campaigns = {c['id']: c for c in result['metrics']['campaigns']}
    # Zero-cost channel: CPA undefined, not a fake zero.
    assert campaigns['cmp-organic']['cpa'] is None
    assert result['metrics']['totals']['sessions'] == 10610
    assert len(result['metrics']['weeklyTrend']) == 4


def test_ga4_exact_calculation_scores_full_area():
    config = sims.fixture_config('ga4', 'strong')
    config['calculatedMetrics'] = {'ctrPct': 6.5, 'cpc': 20,
                                   'cpa': 400, 'roas': 2.248}
    result = sims.SIMULATIONS['ga4']['simulate'](config)
    area = next(f for f in result['feedback']
                if f['area'] == 'calculatedMetrics')
    assert area['score'] == area['max'] == 40


@pytest.mark.parametrize('mutate', [
    lambda c: c.pop('calculatedMetrics'),
    lambda c: c['calculatedMetrics'].pop('roas'),
    lambda c: c['calculatedMetrics'].update(ctrPct=101),
    lambda c: c['calculatedMetrics'].update(cpc='twenty'),
    lambda c: c['calculatedMetrics'].update(bogus=1),
    lambda c: c.update(trendChoice='trend-bogus'),
    lambda c: c.pop('diagnosisChoice'),
])
def test_ga4_validation(mutate):
    config = sims.fixture_config('ga4', 'strong')
    mutate(config)
    with pytest.raises(ValueError):
        sims.SIMULATIONS['ga4']['simulate'](config)


# --- SEO ----------------------------------------------------------------------

def test_seo_false_positives_hurt_and_grouping_counts():
    simulate = sims.SIMULATIONS['seo']['simulate']
    strong = simulate(sims.fixture_config('seo', 'strong'))
    assert strong['metrics']['falsePositives'] == 0
    assert strong['metrics']['assignmentsMatched'] == 4
    noisy = sims.fixture_config('seo', 'strong')
    noisy['issueIds'] += ['issue-no-https', 'issue-robots-blocked',
                          'issue-missing-sitemap']
    noisy_result = simulate(noisy)
    assert noisy_result['metrics']['falsePositives'] == 3
    assert noisy_result['score'] < strong['score']


@pytest.mark.parametrize('mutate', [
    lambda c: c.update(issueIds=['issue-bogus']),
    lambda c: c.update(keywordIds=[]),
    lambda c: c.update(keywordIds=c['keywordIds'] + ['kw-free-plants']),
    lambda c: c.update(keywordIds=['kw-free-plants'] * 2),
    lambda c: c['keywordPageAssignments'].pop('kw-buy-herb-plants'),
    lambda c: c['keywordPageAssignments'].update(
        {'kw-buy-herb-plants': 'page-bogus'}),
    lambda c: c['keywordPageAssignments'].update(
        {'kw-free-plants': 'page-home'}),
    lambda c: c.update(keywordPageAssignments=[]),
])
def test_seo_validation(mutate):
    config = sims.fixture_config('seo', 'strong')
    mutate(config)
    with pytest.raises(ValueError):
        sims.SIMULATIONS['seo']['simulate'](config)


# --- Meta Ads -----------------------------------------------------------------

def test_meta_budget_cap_and_audience_cap():
    simulate = sims.SIMULATIONS['meta_ads']['simulate']
    config = sims.fixture_config('meta_ads', 'strong')
    result = simulate(config)
    assert result['metrics']['cost'] <= config['monthlyBudget']
    assert result['metrics']['roas'] >= 2.5
    # Tiny retargeting pool cannot absorb a huge budget.
    config.update(audienceId='aud-website-visitors',
                  monthlyBudget=100000)
    capped = simulate(config)
    assert capped['metrics']['cost'] < 100000
    assert capped['metrics']['reach'] <= 85000
    assert any('unspent' in e.lower() for e in capped['explanations'])


@pytest.mark.parametrize('mutate, fragment', [
    (lambda c: c.update(trackingEnabled=False), 'tracking'),
    (lambda c: c.update(audienceId='aud-gaming-men'), 'mismatch'),
    (lambda c: c.update(creativeId='cr-guaranteed-claim'),
     'Misleading creative'),
])
def test_meta_critical_failures_block_mastery(mutate, fragment):
    config = sims.fixture_config('meta_ads', 'strong')
    mutate(config)
    result = sims.SIMULATIONS['meta_ads']['simulate'](config)
    assert any(fragment in failure
               for failure in result['criticalFailures'])
    assert result['mastery'] is False


@pytest.mark.parametrize('mutate', [
    lambda c: c.update(objective='bogus'),
    lambda c: c.update(placementIds=[]),
    lambda c: c.update(placementIds=['pl-bogus']),
    lambda c: c.update(monthlyBudget=100),
    lambda c: c.update(monthlyBudget=200000),
    lambda c: c.update(monthlyBudget='30000'),
    lambda c: c.update(trackingEnabled='yes'),
    lambda c: c.pop('landingPageId'),
])
def test_meta_validation(mutate):
    config = sims.fixture_config('meta_ads', 'strong')
    mutate(config)
    with pytest.raises(ValueError):
        sims.SIMULATIONS['meta_ads']['simulate'](config)


# --- Social content -----------------------------------------------------------

def test_social_misleading_caption_is_critical():
    config = sims.fixture_config('social_content', 'strong')
    config['captionId'] = 'cap-free-forever'
    result = sims.SIMULATIONS['social_content']['simulate'](config)
    assert result['criticalFailures']
    assert result['mastery'] is False


def test_social_all_rest_week_reaches_nobody():
    config = sims.fixture_config('social_content', 'strong')
    config['calendar'] = {day: 'post-rest' for day in config['calendar']}
    result = sims.SIMULATIONS['social_content']['simulate'](config)
    assert result['metrics']['projectedReach4Weeks'] == 0
    assert result['metrics']['postsPerWeek'] == 0


@pytest.mark.parametrize('mutate', [
    lambda c: c['calendar'].pop('sun'),
    lambda c: c['calendar'].update(funday='post-meme'),
    lambda c: c['calendar'].update(mon='post-bogus'),
    lambda c: c.update(calendar=['post-meme'] * 7),
    lambda c: c.update(platformIds=[]),
    lambda c: c.update(pillarIds=['pillar-bogus']),
    lambda c: c.update(hashtagSetId='hash-bogus'),
])
def test_social_validation(mutate):
    config = sims.fixture_config('social_content', 'strong')
    mutate(config)
    with pytest.raises(ValueError):
        sims.SIMULATIONS['social_content']['simulate'](config)


# --- Email --------------------------------------------------------------------

@pytest.mark.parametrize('mutate, fragment', [
    (lambda c: c.update(consentConfirmed=False), 'No consent'),
    (lambda c: c.update(segmentId='seg-scraped-list'), 'No consent'),
    (lambda c: c.update(unsubscribeLinkIncluded=False), 'No opt-out'),
    (lambda c: c.update(subjectLineId='subj-prize-claim'),
     'Misleading subject'),
])
def test_email_critical_failures_block_mastery(mutate, fragment):
    config = sims.fixture_config('email', 'strong')
    mutate(config)
    result = sims.SIMULATIONS['email']['simulate'](config)
    assert any(fragment in failure
               for failure in result['criticalFailures'])
    assert result['mastery'] is False


def test_email_sequence_order_matters():
    simulate = sims.SIMULATIONS['email']['simulate']
    ordered = simulate(sims.fixture_config('email', 'strong'))
    config = sims.fixture_config('email', 'strong')
    config['sequenceStepIds'] = list(
        reversed(config['sequenceStepIds']))
    reversed_result = simulate(config)
    assert reversed_result['score'] < ordered['score']
    assert ordered['metrics']['openRate'] > \
        reversed_result['metrics']['openRate'] or \
        ordered['metrics']['clicks'] > reversed_result['metrics']['clicks']


@pytest.mark.parametrize('mutate', [
    lambda c: c.update(segmentId='seg-bogus'),
    lambda c: c.update(sequenceStepIds=['step-offer']),
    lambda c: c.update(sequenceStepIds=c['sequenceStepIds']
                       + ['step-hard-sell-first',
                          'step-unrelated-promo']),
    lambda c: c.update(emailsPerWeek=0),
    lambda c: c.update(emailsPerWeek=8),
    lambda c: c.update(emailsPerWeek=2.5),
    lambda c: c.update(consentConfirmed=1),
    lambda c: c.pop('ctaId'),
])
def test_email_validation(mutate):
    config = sims.fixture_config('email', 'strong')
    mutate(config)
    with pytest.raises(ValueError):
        sims.SIMULATIONS['email']['simulate'](config)
