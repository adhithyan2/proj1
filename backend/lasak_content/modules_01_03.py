"""Modules 01-03 original draft content.

Draft status: needs trainer verification before publication.
All businesses, people and numbers are fictional / simulated examples.
"""
from .helpers import matching, mcq, ordering, scenario

TOPICS = {
    # ------------------------------------------------------------------
    # Module 1: Digital Marketing Fundamentals
    # ------------------------------------------------------------------
    (1, 'What Digital Marketing Is'): {
        'objectives': [
            'Define digital marketing in plain language and name its main jobs',
            'Tell apart owned, earned and paid media with examples',
            'Explain why a measurable next step matters more than attention alone',
            'Calculate click-through rate, conversion rate, CPC and CPA from raw numbers',
        ],
        'concept': (
            'Digital marketing is the work of helping the right people discover an offer, '
            'understand why it fits them, and take a clear next step through online channels '
            'such as search, social media, email, websites and messaging. It is not simply '
            'posting content or running ads. A useful campaign connects an audience, a message, '
            'a channel and a destination page to one measurable action, such as an enquiry, '
            'a booking, a purchase or a download.\n\n'
            'Unlike a printed poster, most digital activity leaves data: how many people saw '
            'a message, clicked it, visited a page and converted. That data lets a marketer '
            'compare cost with result and improve weak steps instead of guessing. Attention '
            'without action can still build memory, but a business usually needs to know '
            'which activity produced leads or sales, at what cost, and whether those '
            'customers were a good fit.'
        ),
        'definitions': [
            ('Impression', 'One time an ad or post is shown on a screen; the same person can create several impressions.'),
            ('Click-through rate (CTR)', 'Clicks divided by impressions, shown as a percentage.'),
            ('Conversion', 'The desired action a visitor completes, such as submitting a lead form or paying.'),
            ('Cost per click (CPC)', 'Total ad spend divided by the number of clicks received.'),
            ('Cost per acquisition (CPA)', 'Total spend divided by the number of conversions gained.'),
        ],
        'key_points': [
            'Start from the business action you want, then choose channels and messages that can plausibly produce it.',
            'Owned media is what you control, such as your website and email list; paid media is bought reach; earned media is coverage or sharing you did not buy.',
            'CTR shows whether a message earns clicks; conversion rate shows whether the destination turns visits into action.',
            'A cheap click is not automatically good value: judge it by conversion rate and CPA, not CPC alone.',
            'Label simulated or example numbers clearly and never present them as live performance.',
        ],
        'example': (
            'Simulated example: a fictional Kochi tuition centre spends ₹6,000 on search ads. '
            'The ads get 20,000 impressions and 400 clicks, so CTR is 400 / 20,000 = 2%. '
            'CPC is ₹6,000 / 400 = ₹15. Of the 400 visitors, 20 submit an enquiry form, so '
            'the conversion rate is 20 / 400 = 5% and CPA is ₹6,000 / 20 = ₹300 per enquiry. '
            'If 4 of those 20 enquiries enrol, the enrolment rate from enquiry is 20%, and '
            'the cost per enrolment is ₹6,000 / 4 = ₹1,500.'
        ),
        'mistakes': [
            'Reporting likes and reach as success when the goal was enquiries or sales.',
            'Choosing a channel because it is fashionable rather than because the audience uses it to decide.',
            'Sending ad clicks to a homepage with no clear next step, then blaming the ad for poor results.',
            'Comparing CPC across campaigns without checking conversion rate and lead quality.',
        ],
        'takeaways': [
            'Digital marketing links audience, message, channel, destination and measurable action.',
            'CTR, conversion rate, CPC and CPA each diagnose a different step; use them together.',
            'Owned, earned and paid media play different roles and are strongest in combination.',
        ],
        'case_study': (
            'Fictional case: Malabar Spice Box, an invented online spice shop in Kozhikode, '
            'posted daily reels and celebrated growing views, yet orders stayed flat. The owner '
            'checked the path and found viewers had no link to a specific product and no reason '
            'to act that day. She changed each post to feature one bundle, added a clear shop '
            'link and a first-order code, and tracked clicks to orders. In the simulated month '
            'that followed, views barely changed but orders from social rose from 18 to 41, '
            'showing that a clear next step mattered more than more attention.'
        ),
        'practice': [
            mcq('Which description best captures digital marketing?',
                ['Connecting an audience, message and channel to a measurable next step online',
                 'Buying the cheapest clicks available',
                 'Having a website and waiting for visitors',
                 'Posting on social media every day'],
                0,
                'Digital marketing joins audience, message, channel and destination to an action you can measure. Posting daily or buying cheap clicks may be tactics, but neither guarantees a result; a passive website alone does no active reaching or persuading.',
                'content', 'easy'),
            mcq('An ad gets 10,000 impressions and 250 clicks. What is its CTR?',
                ['0.25%', '2.5%', '25%', '40%'], 1,
                'CTR is clicks divided by impressions: 250 / 10,000 = 0.025, which is 2.5%. The tempting 25% comes from misplacing the decimal point.',
                'analytics', 'easy'),
            matching('Match each media type to its example.',
                [('Owned media', 'Your own website and email list'),
                 ('Paid media', 'A search ad you pay for per click'),
                 ('Earned media', 'A local newspaper writing about your shop unprompted'),
                 ('Shared media', 'Customers reposting your reel to their followers')],
                'Owned is what you control, paid is bought placement, earned is unpaid coverage, and shared is audience redistribution. An ad you pay for is never earned media, even if it performs well.',
                'content', 'easy'),
            mcq('A campaign spends ₹4,000, gets 200 clicks and 10 enquiries. What is the CPA?',
                ['₹400', '₹4,000', '₹20', '₹200'], 0,
                'CPA is spend divided by conversions: ₹4,000 / 10 = ₹400 per enquiry. ₹20 is the CPC (₹4,000 / 200 clicks), which is the tempting wrong answer because it prices traffic, not results.',
                'analytics', 'medium'),
        ],
        'challenge': [
            scenario('A fictional bakery gets 50,000 reel views but only 12 orders. What is the most useful first check?',
                ['Buy followers so the account looks bigger',
                 'Change the logo colours',
                 'Post twice as often to double the views',
                 'Check whether viewers see a clear product link and reason to order now'],
                3,
                'Views show attention, not a path to purchase. Checking the link, offer and next step diagnoses the gap between watching and ordering. More views of a broken path, or bought followers, would inflate vanity numbers without fixing conversion.',
                'content', 'medium'),
            mcq('Campaign A: CPC ₹10, conversion rate 1%. Campaign B: CPC ₹25, conversion rate 5%. Which has the lower CPA?',
                ['They are equal',
                 'It cannot be estimated from CPC and conversion rate',
                 'Campaign A, because its clicks are cheaper',
                 'Campaign B, at about ₹500 per conversion versus about ₹1,000 for A'],
                3,
                'CPA is roughly CPC divided by conversion rate. A: ₹10 / 0.01 = ₹1,000. B: ₹25 / 0.05 = ₹500. Cheaper clicks lose when far fewer of them convert, which is why CPC alone misleads.',
                'analytics', 'hard'),
            mcq('Which metric best shows whether a landing page turns visits into enquiries?',
                ['Reach', 'Impressions', 'Conversion rate', 'Follower count'], 2,
                'Conversion rate is conversions divided by visits, so it isolates page performance. Impressions, reach and followers describe exposure, not whether visitors acted.',
                'analytics', 'easy'),
            scenario('A fictional clinic reports: spend ₹9,000, 300 clicks, 15 bookings. The owner asks if ads are working. What is the soundest reply?',
                ['Yes, because spend was fully used',
                 'Yes, because 300 clicks is a large number',
                 'CPC is ₹30 and CPA is ₹600 per booking; judge that against booking value and show-up rate before deciding',
                 'No, because CPC should always be under ₹10'],
                2,
                'The numbers give CPC ₹30 and CPA ₹600, but worth depends on what a booking earns and how many patients attend. Click volume or spending the budget says nothing about value, and there is no universal CPC ceiling.',
                'analytics', 'hard'),
            mcq('Why is an email list usually classed as owned media?',
                ['Because email is free to send',
                 'Because you control the list and can contact subscribers without renting reach each time',
                 'Because subscribers cannot unsubscribe',
                 'Because email always converts better than ads'],
                1,
                'Owned means control: you hold the list and decide when to send. Email is not free once tools and time count, subscribers can and must be able to opt out, and performance varies by offer and audience.',
                'content', 'medium'),
        ],
    },
    (1, 'Channels and Funnels'): {
        'objectives': [
            'Describe awareness, consideration and conversion stages and match channels to each',
            'Explain how a funnel narrows and where drop-off is measured',
            'Calculate stage-to-stage and overall funnel conversion rates',
            'Choose a channel mix based on intent, cost and audience behaviour',
        ],
        'concept': (
            'A marketing funnel is a simple model of how strangers become customers. At the '
            'top, many people become aware of a problem or a brand. Fewer move into '
            'consideration, comparing options and reading reviews. Fewer still convert by '
            'enquiring or buying, and good businesses then work on retention and referrals. '
            'The funnel narrows at every step, so small percentage improvements early or late '
            'can change final results a lot.\n\n'
            'Channels suit different stages. Short video and display ads can create awareness '
            'cheaply but rarely close a sale alone. Search ads and reviews catch people with '
            'active intent. Email, messaging and retargeting help undecided people return. '
            'A sound plan rarely relies on one channel: it maps each channel to a stage, '
            'gives it a job and a metric, and checks where people drop off instead of '
            'pouring more traffic into a leaky step.'
        ),
        'definitions': [
            ('Funnel stage', 'A step in the journey from first awareness to purchase and beyond.'),
            ('Drop-off', 'The share of people who leave between one stage and the next.'),
            ('Retargeting', 'Showing follow-up ads to people who already visited or engaged.'),
            ('Intent', 'How ready a person is to act; a search for prices signals higher intent than casual scrolling.'),
            ('Attribution', 'The rule used to credit a conversion to channels that influenced it.'),
        ],
        'key_points': [
            'Awareness channels create demand; intent channels capture demand that already exists. Most plans need both.',
            'Measure conversion between stages, not only total sales, so you can find the leakiest step.',
            'Overall funnel rate is the product of stage rates, so one weak stage caps everything after it.',
            'Last-click attribution over-credits the final channel and under-values earlier awareness work.',
            'Retention and referral sit after purchase and often cost less than finding new customers.',
        ],
        'example': (
            'Simulated example: a fictional online spoken-English course runs a video ad seen '
            'by 40,000 people. Of those, 2,000 visit the course page (5% of viewers), 200 '
            'start a free trial form (10% of visitors) and 50 pay (25% of trial starters). '
            'Overall, 50 / 40,000 = 0.125% of viewers become paying students. If the page '
            'improves so 15% of visitors start a trial instead of 10%, trials rise to 300 '
            'and, at the same 25% close rate, paying students rise to 75 without extra ad spend.'
        ),
        'mistakes': [
            'Expecting an awareness reel to produce immediate sales and cancelling it for failing at the wrong job.',
            'Adding more top-of-funnel traffic while the landing page converts poorly.',
            'Crediting only the last click, then cutting the channels that created the demand.',
            'Treating the funnel as a straight line when real buyers loop back to compare and ask friends.',
        ],
        'takeaways': [
            'Give every channel a funnel stage, a job and a metric.',
            'Find the biggest drop-off before buying more traffic.',
            'Stage rates multiply, so fixing one weak stage lifts the whole funnel.',
        ],
        'case_study': (
            'Fictional case: Kaveri Solar, an invented rooftop-solar installer in Mysuru, spent '
            'its whole budget on search ads and complained leads were expensive. Reviewing the '
            'funnel showed few local homeowners searched for solar at all, so demand had to be '
            'created first. The team added short explainer videos and a savings calculator, '
            'then retargeted calculator users with a free site-survey offer. In simulated '
            'results, monthly enquiries rose from 22 to 47 while search spend stayed flat, '
            'because awareness and retargeting fed the intent channel instead of competing with it.'
        ),
        'practice': [
            mcq('Which channel is usually best at capturing existing high intent?',
                ['Search ads for a specific service plus city', 'A brand-awareness reel',
                 'A podcast sponsorship', 'A billboard on a highway'], 0,
                'Someone searching for a named service in their city is actively looking to buy, so search captures intent. Billboards, reels and sponsorships mainly build awareness among people who may not be ready yet.',
                'content', 'easy'),
            ordering('Put the funnel stages in their usual order.',
                ['Awareness', 'Consideration', 'Conversion', 'Retention and referral'],
                'People first notice a brand, then compare options, then act, and only afterwards can be retained or refer others. Retention before conversion is impossible because there is no customer yet.',
                'content', 'easy'),
            mcq('1,000 people visit a page and 80 enquire. What is the visit-to-enquiry conversion rate?',
                ['12.5%', '0.8%', '8%', '80%'], 2,
                '80 / 1,000 = 0.08, which is 8%. The 12.5% option inverts the division (1,000 / 80), a common slip.',
                'analytics', 'easy'),
            mcq('What does retargeting do?',
                ['Shows ads only to people who have never heard of you',
                 'Shows follow-up ads to people who visited or engaged earlier',
                 'Sends email to purchased lists',
                 'Removes ads from people who converted'], 1,
                'Retargeting follows up with warm audiences who already showed interest. It is the opposite of cold prospecting, and it should normally exclude people who already converted rather than define itself by that step.',
                'content', 'medium'),
        ],
        'challenge': [
            scenario('Simulated funnel: 20,000 ad viewers, 2,000 page visits, 50 enquiries, 10 sales. Which stage leaks most in percentage terms?',
                ['Viewer to visit, at 10% conversion',
                 'Visit to enquiry, at 2.5% conversion',
                 'Enquiry to sale, at 20% conversion',
                 'All stages leak equally'], 1,
                'Viewer-to-visit converts 10% and enquiry-to-sale 20%, but visit-to-enquiry converts only 50 / 2,000 = 2.5%, so the page step leaks most. Judging by raw counts alone would hide how weak that stage is.',
                'analytics', 'hard'),
            mcq('A funnel converts 10% then 20% then 50% across three stages. What is the overall conversion rate?',
                ['1%', '10%', '80%', '26.7%'], 0,
                'Stage rates multiply: 0.10 x 0.20 x 0.50 = 0.01, which is 1%. Adding the percentages (80%) is the tempting error; each stage only acts on the survivors of the previous one.',
                'analytics', 'hard'),
            scenario('A fictional jeweller cuts Instagram ads because analytics credits almost all sales to Google search. Sales then fall. What likely happened?',
                ['Search ads stopped working technically',
                 'Instagram was creating demand that search later captured, and last-click attribution hid its role',
                 'Customers dislike jewellery on Instagram',
                 'The website domain expired'], 1,
                'Awareness channels often assist sales that intent channels close. Last-click reports credit search alone, so cutting the demand-creating channel shrinks the pool of people who later search.',
                'analytics', 'medium'),
            mcq('Which metric best fits an awareness-stage video campaign?',
                ['Repeat purchase rate', 'Cost per sale',
                 'Reach and completed views among the target audience', 'Form completion rate'], 2,
                'Awareness work is judged on qualified reach and attention. Cost per sale and form completion belong to conversion stages; repeat purchase measures retention. Judging awareness by sales alone repeats the wrong-job mistake.',
                'content', 'medium'),
            mcq('Why can improving a late funnel stage beat buying more traffic?',
                ['Traffic is always free later',
                 'Late stages have no drop-off',
                 'Ads stop working after awareness',
                 'Late-stage visitors are already interested, so a higher close rate multiplies existing demand without new media cost'], 3,
                'People near conversion have intent, so lifting their conversion rate turns the same traffic into more sales. Traffic is not free at any stage, and late stages still leak, which is exactly why improving them pays.',
                'analytics', 'medium'),
        ],
    },
    (1, 'Audiences and Personas'): {
        'objectives': [
            'Distinguish a target audience from a buyer persona',
            'List the fields a useful persona contains and the evidence behind each',
            'Segment an audience by need, behaviour and value rather than demographics alone',
            'Spot and avoid persona stereotypes that waste budget',
        ],
        'concept': (
            'A target audience is the group a business aims to reach, described by shared '
            'traits such as location, age band, occupation or interest. A persona goes '
            'further: it is a research-based sketch of a typical buyer, including their '
            'goal, the problem that triggers a search, objections, budget, where they get '
            'information and what proof convinces them. Personas make messaging concrete: '
            'you write to one recognisable person instead of to everyone in general.\n\n'
            'Good personas come from evidence such as customer interviews, sales calls, '
            'reviews, support questions and analytics, not from imagination alone. '
            'Demographics describe who someone is, but needs and behaviour predict buying '
            'better: two 35-year-old parents in Bengaluru may differ completely if one wants '
            'the cheapest option fast and the other wants premium quality with support. '
            'Segment by job-to-be-done and readiness, then tailor message, offer and channel.'
        ),
        'definitions': [
            ('Target audience', 'The broad group a campaign aims to reach, defined by shared characteristics.'),
            ('Persona', 'A research-based profile of a typical buyer, including goals, triggers, objections and habits.'),
            ('Segment', 'A subgroup of an audience grouped by a shared need, behaviour or value.'),
            ('Pain point', 'A specific frustration or problem the buyer wants solved.'),
            ('Objection', 'A reason a buyer hesitates, such as price, trust, timing or effort.'),
        ],
        'key_points': [
            'Useful persona fields: goal, trigger, pain points, objections, budget, decision role, trusted sources, preferred channels.',
            'Behaviour and intent usually predict purchase better than age and gender alone.',
            'One business may need two or three personas; more than that usually means segments are too thin to serve.',
            'Every persona claim should trace to evidence: interviews, reviews, sales notes or data.',
            'Write copy that answers the persona top objection before asking for the sale.',
        ],
        'example': (
            'Simulated example: a fictional Pune physiotherapy clinic defines two personas. '
            'Persona A, a 42-year-old desk worker with recurring back pain, wants evening '
            'slots near office and proof of qualifications; she searches on Google and reads '
            'reviews. Persona B, a 28-year-old marathon trainee, wants sports-injury expertise '
            'and weekend assessment; he follows running creators on Instagram. The clinic runs '
            'search ads with evening-slot messaging for A and short injury-prevention reels '
            'for B, instead of one generic ad. In simulated results, enquiry rate rises from '
            '3% to 5% because each message matches a specific trigger.'
        ),
        'mistakes': [
            'Inventing a persona from stereotypes, such as assuming all young buyers want the cheapest option.',
            'Listing demographics only, with no goal, trigger, objection or channel habit.',
            'Creating ten personas and then writing one generic message that fits none of them.',
            'Treating the buyer and the user as the same person when a parent pays and a child studies.',
        ],
        'takeaways': [
            'Audience is the group; persona is the recognisable buyer inside it.',
            'Evidence beats imagination: interview, read reviews, check data.',
            'Segment by need and readiness, then match message and channel to each segment.',
        ],
        'case_study': (
            'Fictional case: NorthStar Tutorials, an invented coaching centre in Indore, aimed '
            'all ads at students, but enrolments stayed low. Interviews revealed parents chose '
            'and paid, caring about board results, batch size and teacher experience, while '
            'students cared about peer group and class timing. The centre split messaging: '
            'parent-focused search ads and a results page, plus student-focused short videos '
            'about classroom life. In simulated results, parent enquiries doubled and cost per '
            'enquiry fell 30%, because the buyer and the user finally each got a message '
            'written for them.'
        ),
        'practice': [
            mcq('How does a persona differ from a target audience?',
                ['A persona is always fictional and useless',
                 'A persona is a research-based sketch of a typical buyer with goals, triggers and objections; an audience is the broader group',
                 'A persona only lists age and city',
                 'They are identical terms'], 1,
                'The audience is the broad group; the persona adds motivation, triggers and objections for a typical buyer so messaging can be specific. A persona built only on age and city is just demographics, not a persona.',
                'content', 'easy'),
            matching('Match each persona field to the question it answers.',
                [('Trigger', 'What event made them start looking now?'),
                 ('Objection', 'What might stop them from buying?'),
                 ('Trusted sources', 'Whose advice or reviews do they believe?'),
                 ('Budget', 'What can they realistically spend?')],
                'Trigger explains timing, objection explains hesitation, trusted sources explain where proof must appear, and budget sets the realistic offer range. Confusing trigger with objection leads to copy that answers the wrong question.',
                'content', 'easy'),
            mcq('Which evidence source is strongest for building a persona?',
                ['Interviews with recent customers plus review and sales-call notes',
                 'A competitor logo',
                 'The most popular meme this week',
                 'A guess based on the owner taste'], 0,
                'Real customer words reveal goals, triggers and objections. Guesses and trends describe the marketer, not the buyer, and a competitor logo carries no buyer evidence.',
                'content', 'easy'),
            scenario('A fictional baby-products shop finds mothers and grandparents both buy, for different reasons. What should it do?',
                ['Write one message for everyone',
                 'Create two personas and tailor message and channel to each buyer role',
                 'Stop selling to grandparents',
                 'Only advertise on one channel'], 1,
                'Different buyers have different triggers and objections, so separate personas let each message fit. One generic message fits neither, and excluding a buying group wastes revenue.',
                'content', 'medium'),
        ],
        'challenge': [
            mcq('Two segments share age, city and income, but one buys on price and the other on service quality. What does this show?',
                ['Both segments need identical copy',
                 'Demographics fully predict buying',
                 'Needs and behaviour can segment better than demographics alone',
                 'Segmentation is pointless'], 2,
                'Identical demographics with different buying motives prove demographics are not enough. Segmenting by need lets one message lead with price and the other with service proof.',
                'analytics', 'medium'),
            scenario('A fictional course sells to working professionals. Analytics shows most enrolments come from people who watched a free webinar first. How should the persona change?',
                ['Add webinar attendance as a key behaviour and design nurture content around it',
                 'Assume webinars cause all sales for every business',
                 'Target only people who never attend webinars',
                 'Remove channel habits from the persona'], 0,
                'Observed behaviour belongs in the persona: webinar attendance signals readiness and suggests nurture content. It does not prove webinars work everywhere, and ignoring the strongest signal would waste it.',
                'analytics', 'hard'),
            mcq('Which persona statement is a stereotype risk rather than evidence?',
                ['Interviews show buyers ask about EMI options before enrolling',
                 'Young people only care about discounts, so never mention quality',
                 'Reviews repeatedly praise fast delivery',
                 'Sales calls show timing is the top objection'], 1,
                'The discount claim assumes a whole age group behaves one way with no evidence. The other statements cite interviews, reviews or sales calls, which can be checked.',
                'content', 'medium'),
            mcq('A persona says budget ₹2,000-₹3,000 but the product costs ₹12,000. What is the likely problem?',
                ['The ads need brighter colours',
                 'The persona needs a stock photo',
                 'The persona or the offer is mismatched; either target a different segment or redesign the offer',
                 'Nothing; budget never matters'], 2,
                'A fourfold budget gap means the wrong segment is targeted or the offer needs restructuring, such as instalments or a smaller tier. Cosmetic changes cannot fix an affordability mismatch.',
                'content', 'hard'),
            scenario('Parents pay for a fictional coding course; children attend. Which messaging split is soundest?',
                ['Show parents outcomes, safety and teacher quality; show children fun projects and peer community',
                 'Send identical ads to both',
                 'Advertise only to children because they use phones more',
                 'Show children salary statistics and parents cartoon mascots'], 0,
                'The buyer (parent) needs trust and outcomes; the user (child) needs enjoyment and belonging. Swapping those messages, or sending one message to both, ignores who decides and who experiences.',
                'content', 'medium'),
        ],
    },
    (1, 'Setting Marketing Goals and KPIs'): {
        'objectives': [
            'Write a SMART marketing goal tied to a business outcome',
            'Choose KPIs that match each funnel stage and avoid vanity metrics',
            'Work backwards from a revenue or lead target to traffic and budget needs',
            'Set review cadence and decision rules before a campaign starts',
        ],
        'concept': (
            'A marketing goal states the business result wanted, for whom, by when. The SMART '
            'check keeps it honest: specific, measurable, achievable, relevant and '
            'time-bound. Get 120 qualified enquiries from Bengaluru homeowners in the next '
            '60 days at or below ₹450 per enquiry is a goal; get more leads soon is a wish. '
            'Key performance indicators, or KPIs, are the few numbers watched to judge '
            'progress, chosen per funnel stage so a problem can be located quickly.\n\n'
            'Good planning works backwards. If a business needs 30 sales, closes 25% of '
            'enquiries and converts 5% of page visits to enquiries, it needs 120 enquiries '
            'and 2,400 visits. At a ₹20 CPC that implies roughly ₹48,000 of click budget '
            'before other costs. Vanity metrics such as raw followers may feel good but do '
            'not pay salaries; every KPI should connect to a decision someone will make '
            'when it moves.'
        ),
        'definitions': [
            ('SMART goal', 'A goal that is specific, measurable, achievable, relevant and time-bound.'),
            ('KPI', 'A key performance indicator: a chosen number that shows progress toward a goal.'),
            ('Vanity metric', 'A number that looks impressive but does not guide decisions or predict revenue.'),
            ('Qualified lead', 'An enquiry that meets agreed fit criteria, such as location, need and budget.'),
            ('Baseline', 'The current measured level of a metric before changes, used for fair comparison.'),
        ],
        'key_points': [
            'Tie every goal to revenue, qualified leads, bookings or another business outcome, with a date and a cost ceiling.',
            'Pick few KPIs per stage: reach and CTR for awareness, conversion rate for pages, CPA and close rate for sales.',
            'Work backwards from the sales target through close rate and conversion rate to required traffic and budget.',
            'Record a baseline first; without it, improvement claims are unverifiable.',
            'Decide in advance what result triggers scaling, fixing or stopping a campaign.',
        ],
        'example': (
            'Simulated example: a fictional Jaipur interior-design studio wants 12 signed '
            'projects in a quarter. It closes 20% of qualified enquiries, so it needs '
            '12 / 0.20 = 60 qualified enquiries. Its landing page converts 4% of visits, so '
            'it needs 60 / 0.04 = 1,500 visits. At an expected ₹60 CPC, click budget is '
            'about ₹90,000, giving a target CPA of ₹90,000 / 60 = ₹1,500 per qualified '
            'enquiry. Weekly KPIs: visits, conversion rate, qualified enquiries, CPA and '
            'close rate, reviewed every Monday against these targets.'
        ),
        'mistakes': [
            'Setting a goal with no number, date or owner, then arguing later about whether it was met.',
            'Watching follower count while enquiry quality and CPA go unmeasured.',
            'Demanding sales targets that the funnel maths shows need far more traffic than the budget buys.',
            'Changing goals mid-campaign to match whatever result happened.',
        ],
        'takeaways': [
            'SMART goals name the result, audience, number, cost ceiling and deadline.',
            'KPIs should locate problems by stage and trigger decisions.',
            'Backwards funnel maths turns a sales target into traffic and budget requirements.',
        ],
        'case_study': (
            'Fictional case: GreenKart Organics, an invented grocery subscription in Chennai, '
            'set a goal to grow followers and hit it, while subscriptions barely moved. The '
            'team replaced the goal with 300 new paid subscriptions in 90 days at under ₹350 '
            'acquisition cost each, and tracked trial starts, trial-to-paid rate and CPA '
            'weekly. Backwards maths showed they needed about 1,000 trials, so budget shifted '
            'from broad reach posts to trial offers and reminder messages. In simulated '
            'results they reached 318 subscriptions at ₹322 each, because the KPI finally '
            'matched the business outcome.'
        ),
        'practice': [
            mcq('Which is the best SMART goal?',
                ['Post better content',
                 'Get more leads soon',
                 'Get 120 qualified enquiries from Bengaluru homeowners in 60 days at or below ₹450 per enquiry',
                 'Become famous on Instagram'], 2,
                'It names the result, audience, number, deadline and cost ceiling, so success is checkable. The others lack numbers or dates, or name fame rather than a business outcome.',
                'analytics', 'easy'),
            matching('Match each KPI to the stage it best diagnoses.',
                [('Reach among target audience', 'Awareness'),
                 ('Landing page conversion rate', 'Consideration to enquiry'),
                 ('Cost per qualified enquiry', 'Acquisition efficiency'),
                 ('Repeat purchase rate', 'Retention')],
                'Each KPI belongs to a stage: reach for awareness, page conversion for the enquiry step, CPA for acquisition efficiency and repeat rate for retention. Watching retention numbers to fix an awareness problem misdirects effort.',
                'analytics', 'easy'),
            mcq('A business needs 40 sales and closes 25% of enquiries. How many enquiries are needed?',
                ['65', '160', '1,000', '10'], 1,
                'Enquiries needed = 40 / 0.25 = 160. The tempting 10 multiplies 40 by 25% instead of dividing, which answers a different question.',
                'analytics', 'medium'),
            mcq('Which is most likely a vanity metric for a lead-generation campaign?',
                ['Cost per qualified enquiry', 'Total follower count',
                 'Enquiry-to-sale close rate', 'Landing page conversion rate'], 1,
                'Follower count can rise while enquiries and revenue stay flat, and it triggers no clear decision. CPA, close rate and page conversion each connect directly to cost or revenue.',
                'content', 'easy'),
        ],
        'challenge': [
            scenario('Simulated plan: target 25 sales, close rate 20%, page conversion 5%, CPC ₹30. What click budget does the maths imply?',
                ['₹75,000', '₹1,50,000', '₹7,500', '₹37,500'], 0,
                'Enquiries needed: 25 / 0.20 = 125. Visits needed: 125 / 0.05 = 2,500. Budget: 2,500 x ₹30 = ₹75,000. Skipping a funnel step produces the smaller tempting figures.',
                'analytics', 'hard'),
            mcq('Why record a baseline before launching changes?',
                ['Baselines increase conversion automatically',
                 'Only large companies need baselines',
                 'To make reports longer',
                 'So improvement can be measured against the previous level rather than claimed without evidence'], 3,
                'Without a starting level, a result cannot be judged as better or worse. Baselines do not change performance themselves; they make honest comparison possible at any business size.',
                'analytics', 'medium'),
            scenario('A fictional clinic hits its enquiry target but most enquiries are from outside its service city. What should change?',
                ['Lower the goal so it is easier',
                 'Celebrate and scale spend',
                 'Redefine the KPI as qualified enquiries within the service area and tighten targeting',
                 'Stop measuring enquiries'], 2,
                'Raw enquiry count hid a quality problem. Qualifying by location and need makes the KPI match revenue potential; scaling spend on unqualified leads would waste more money faster.',
                'analytics', 'medium'),
            mcq('A campaign CPA is ₹800 against a ₹500 ceiling, but close rate doubled. What is the soundest next step?',
                ['Double the budget at once',
                 'Stop immediately because CPA missed the ceiling',
                 'Compare cost per sale before and after; if it improved, revise the ceiling with evidence',
                 'Ignore all numbers'], 2,
                'CPA alone is incomplete: if twice as many enquiries close, cost per sale may have fallen despite higher CPA. Decide on the full funnel, then update targets transparently rather than moving goalposts silently.',
                'analytics', 'hard'),
            ordering('Put the goal-setting steps in a sensible order.',
                ['Define the business outcome and deadline',
                 'Record current baselines',
                 'Work backwards to traffic and budget needs',
                 'Choose KPIs and review dates'],
                'Outcome first, then baseline, then backwards maths to check feasibility, then KPIs and review rhythm. Choosing KPIs before the outcome produces metrics with nothing to judge.',
                'analytics', 'medium'),
        ],
    },
    # ------------------------------------------------------------------
    # Module 2: Website & Landing Page Marketing
    # ------------------------------------------------------------------
    (2, 'Landing Page Anatomy'): {
        'objectives': [
            'Name the core sections of a landing page and the job of each',
            'Explain above the fold and why message match matters',
            'Judge whether a headline, proof and offer work together',
            'Audit a page against a simple anatomy checklist',
        ],
        'concept': (
            'A landing page is a focused page built for one audience and one action, unlike '
            'a homepage that serves many visitors at once. Its anatomy usually runs: a '
            'headline that states the outcome, a sub-headline that clarifies who it is for, '
            'a visual that shows the offer, proof such as reviews or results, benefits, '
            'details of what is included, answers to objections, and a clear call to action '
            'with a form or button. Each section answers a question in the visitor mind in '
            'the order they ask it.\n\n'
            'The part visible without scrolling is called above the fold, borrowed from '
            'newspapers. On a phone that space is small, so the headline, key proof and '
            'action must appear early and load fast. Message match means the page repeats '
            'the promise that earned the click: if an ad says free demo class for Class 10 '
            'maths, the page headline should say the same, not a generic welcome. Mismatch '
            'makes visitors feel misled and leave within seconds.'
        ),
        'definitions': [
            ('Landing page', 'A focused page designed for one audience and one conversion action.'),
            ('Above the fold', 'The part of a page visible before scrolling, especially small on phones.'),
            ('Message match', 'Consistency between the ad or link promise and the landing page headline and offer.'),
            ('Social proof', 'Evidence that others trust or benefited, such as reviews, ratings and testimonials.'),
            ('Bounce', 'A visit that leaves without meaningful interaction, often signalling mismatch or slow load.'),
        ],
        'key_points': [
            'One page, one audience, one primary action: competing actions dilute conversion.',
            'Headline states the outcome; sub-headline names the audience and key detail.',
            'Proof should be specific and near the claim it supports, not buried at the bottom.',
            'Remove navigation and distractions that invite visitors to wander away from the action.',
            'Message match between ad and page protects trust and conversion rate.',
        ],
        'example': (
            'Simulated example: a fictional Hyderabad coding bootcamp sends ad clicks to its '
            'homepage and converts 1.5% of 2,000 visits into demo bookings, giving 30 '
            'bookings. It then builds a landing page matching the ad headline, with graduate '
            'proof above the fold and one booking form. In the simulated test, conversion '
            'rises to 4%, giving 80 bookings from the same 2,000 visits. At a ₹40 CPC the '
            'spend is ₹80,000 either way, so cost per booking falls from about ₹2,667 to '
            '₹1,000 purely from page focus.'
        ),
        'mistakes': [
            'Sending every campaign to the homepage instead of a page matched to the ad promise.',
            'A clever headline that never says what is offered or for whom.',
            'Hiding price, proof and the form below long walls of text.',
            'Adding five competing buttons so visitors choose none of them.',
        ],
        'takeaways': [
            'Anatomy is a sequence of answered questions ending in one action.',
            'Above the fold must carry headline, proof and action, especially on mobile.',
            'Message match turns a click into trust instead of a bounce.',
        ],
        'case_study': (
            'Fictional case: Aaranya Interiors, an invented studio in Surat, ran ads promising '
            'a free 30-minute design consultation but sent clicks to a gallery homepage. '
            'Visitors admired photos and left. The studio built a landing page with the same '
            'consultation headline, two client reviews, what the call covers, and a short '
            'booking form, removing the main menu. In simulated results, conversion rose '
            'from 1.2% to 3.8% and consultation bookings tripled on the same budget, because '
            'the page finally matched the promise that earned the click.'
        ),
        'practice': [
            mcq('What makes a landing page different from a homepage?',
                ['It never contains a form',
                 'It is only used for print ads',
                 'It has more menu items',
                 'It is built for one audience and one primary action'], 3,
                'Focus is the point: one audience, one action. Homepages serve many intents with full navigation, which is exactly the distraction a landing page removes.',
                'content', 'easy'),
            ordering('Put these landing page sections in a sensible top-to-bottom order.',
                ['Headline stating the outcome',
                 'Proof such as reviews or results',
                 'Benefits and what is included',
                 'Call to action with form'],
                'Visitors first need the promise, then proof it is real, then details, then the action. Asking for the form before the promise and proof asks for trust that has not been earned.',
                'content', 'easy'),
            mcq('An ad says Free Class 10 maths demo and the page headline says Welcome to our institute. What is broken?',
                ['The domain name', 'The colour scheme', 'Nothing', 'Message match'], 3,
                'The page does not repeat the promise that earned the click, so visitors doubt they are in the right place. That mismatch, not cosmetics, drives early exits.',
                'content', 'easy'),
            mcq('Why keep proof near the claim it supports?',
                ['Search engines require it',
                 'It makes the page longer',
                 'Proof only works at the page footer',
                 'Visitors decide quickly; nearby specific proof answers doubt at the moment it arises'], 3,
                'Doubt appears when a claim is read, so proof beside the claim works hardest. Footer-only proof is seen by few visitors and length alone adds no trust.',
                'content', 'medium'),
        ],
        'challenge': [
            scenario('A fictional clinic page converts 2% of 3,000 visits. A redesign lifts conversion to 3.5%. How many extra enquiries per 3,000 visits?',
                ['150', '15', '45', '105'], 2,
                'Before: 3,000 x 2% = 60. After: 3,000 x 3.5% = 105. Extra enquiries = 45. The tempting 105 is the new total, not the increase.',
                'analytics', 'medium'),
            mcq('Which headline is strongest for a landing page selling spoken-English classes to job seekers?',
                ['Speak confidently in job interviews in 8 weeks, live online batches',
                 'We are the best institute since 2010',
                 'English is a global language',
                 'Welcome to BrightPath'], 0,
                'It states outcome, audience context and timeframe in one line. The others are generic, self-praising without proof, or true but irrelevant to the visitor decision.',
                'content', 'medium'),
            scenario('Mobile visitors bounce at twice the desktop rate. The headline and form sit below a large banner image on phones. What is the first fix?',
                ['Add more banner images',
                 'Move headline, proof and action into the first mobile screen and shrink the banner',
                 'Remove the form on mobile',
                 'Ask visitors to use a laptop'], 1,
                'On phones above the fold is tiny, so a banner pushing the promise and action down causes bounces. Removing the form or blaming the device abandons most traffic instead of fixing layout order.',
                'content', 'hard'),
            mcq('Why do landing pages often remove the main navigation menu?',
                ['Menus are illegal on landing pages',
                 'Fewer exits keep attention on the single action the page exists for',
                 'Menus slow every page to a halt',
                 'Visitors dislike menus everywhere'], 1,
                'Each menu link is an exit from the conversion path. Removing it focuses attention; menus remain useful on homepages where visitors have varied goals.',
                'content', 'medium'),
            mcq('A page gets strong clicks from ads but 90% leave in under five seconds. Which diagnosis fits best?',
                ['Visitors need more pop-ups',
                 'The form has too few fields',
                 'The offer is too good',
                 'Message mismatch, slow load or a headline that fails to confirm the ad promise'], 3,
                'Instant exits point to first-screen problems: mismatch, slowness or an unclear headline. Pop-ups worsen the experience, and form length cannot matter to people who never reach it.',
                'analytics', 'hard'),
        ],
    },
    (2, 'Calls to Action'): {
        'objectives': [
            'Write action-led CTA copy that states what happens next',
            'Place and repeat CTAs without overwhelming the visitor',
            'Match CTA commitment level to visitor readiness',
            'Test CTA wording and design with fair comparisons',
        ],
        'concept': (
            'A call to action, or CTA, is the button or link that invites the next step. '
            'Strong CTA copy uses a verb and names the outcome: Book my free demo, Get the '
            'fee structure, Start the 7-day trial. Weak copy such as Submit or Click here '
            'tells the visitor nothing about what they gain or what happens after tapping. '
            'A short reassurance line under the button, such as No spam, reply within one '
            'working day, can lower the fear that stops clicks.\n\n'
            'Placement and commitment matter as much as wording. The primary CTA should be '
            'visible above the fold and repeated after proof and details, always for the '
            'same action. Commitment should match readiness: a cold visitor may accept a '
            'free checklist but not a sales call, while a pricing-page visitor is ready to '
            'buy. Offering a low-commitment secondary option, such as WhatsApp us a '
            'question, can rescue visitors who are interested but not ready for the main step.'
        ),
        'definitions': [
            ('Call to action (CTA)', 'A button or link prompting the visitor to take the next step.'),
            ('Primary CTA', 'The main action a page is designed to produce.'),
            ('Microcopy', 'Small supporting text near a button or form that reduces doubt or friction.'),
            ('Commitment level', 'How much time, money or personal data an action asks from the visitor.'),
            ('Click-through rate on CTA', 'CTA clicks divided by page visits, showing how well the invitation works.'),
        ],
        'key_points': [
            'Verb plus outcome beats Submit: say what the visitor gets and what happens next.',
            'One primary CTA, repeated at natural decision points, beats several competing actions.',
            'Match commitment to readiness: free resource for cold visitors, booking or buying for warm ones.',
            'Reassurance microcopy answers the top fear, such as spam, cost or obligation.',
            'Make the button visually distinct and large enough to tap comfortably on a phone.',
        ],
        'example': (
            'Simulated example: a fictional Nagpur driving school page uses a Submit button '
            'and gets CTA clicks from 2% of 5,000 visits, or 100 clicks. It changes the copy '
            'to Book my free trial lesson with microcopy No payment needed, we call to '
            'confirm a time, and repeats the button after the reviews section. In the '
            'simulated test, CTA click rate rises to 3.4%, or 170 clicks, and completed '
            'bookings rise from 60 to 102. Same traffic, more bookings, because the '
            'invitation finally described the reward and removed the payment fear.'
        ),
        'mistakes': [
            'Using Submit, Click here or Learn more for every button regardless of outcome.',
            'Hiding the only CTA at the very bottom of a long page.',
            'Asking cold visitors for a high-commitment sales call with no gentler option.',
            'Making the button blend into the page colours so visitors must hunt for it.',
        ],
        'takeaways': [
            'CTA copy should promise the outcome, not name the mechanics.',
            'Repeat one primary action; add a low-commitment secondary path for the not-yet-ready.',
            'Microcopy that answers fear is part of the CTA, not decoration.',
        ],
        'case_study': (
            'Fictional case: Thalaiva Fitness, an invented gym in Madurai, used Join now '
            'buttons that led straight to a payment page, and few cold visitors clicked. The '
            'owner changed the primary CTA to Claim a free trial workout, added microcopy '
            'No card required, and placed a secondary WhatsApp question button for hesitant '
            'visitors. In simulated results, trial bookings rose from 38 to 91 in a month, '
            'and 22% of trial visitors later bought memberships. Lowering the first '
            'commitment filled the funnel that the payment-first button had kept empty.'
        ),
        'practice': [
            mcq('Which CTA copy is strongest for a free demo class page?',
                ['Submit', 'Click here', 'Book my free demo class', 'More'], 2,
                'It uses a verb, names the outcome and repeats the free offer. Submit and Click here describe mechanics, and More says nothing at all.',
                'content', 'easy'),
            matching('Match each CTA to its commitment level.',
                [('Download a free checklist', 'Low: email only, instant value'),
                 ('Book a free consultation call', 'Medium: time and phone number'),
                 ('Pay for the full course now', 'High: money committed'),
                 ('Watch a 2-minute intro video', 'Very low: attention only')],
                'Commitment rises with what is asked: attention, then contact details, then time, then money. Asking for payment from a cold visitor skips the trust-building steps.',
                'content', 'easy'),
            mcq('What is the job of microcopy under a CTA button?',
                ['To repeat the headline in smaller text',
                 'To hide terms from visitors',
                 'To fill empty space',
                 'To answer the top fear, such as spam, cost or obligation, at the decision moment'], 3,
                'Reassurance at the click moment removes the hesitation that kills conversions. Hiding terms destroys trust and can breach advertising rules.',
                'content', 'easy'),
            mcq('Where should the primary CTA appear on a long landing page?',
                ['On a different page',
                 'Only in the footer',
                 'Above the fold and repeated after proof and details, always for the same action',
                 'Inside a pop-up only'], 2,
                'Visitors decide at different depths, so repeating the same action catches each decision point. Footer-only or pop-up-only placement misses most of them.',
                'content', 'medium'),
        ],
        'challenge': [
            scenario('A fictional page gets 4,000 visits and 160 CTA clicks, of which 80 complete the form. What are CTA click rate and click-to-completion rate?',
                ['4% and 2%', '4% and 50%', '2% and 4%', '40% and 5%'], 1,
                'CTA click rate is 160 / 4,000 = 4%. Completion among clickers is 80 / 160 = 50%. Mixing denominators produces the tempting wrong pairs; each rate needs its own base.',
                'analytics', 'medium'),
            mcq('Cold social traffic rarely clicks Buy now on a ₹15,000 course page. What is the soundest change?',
                ['Raise the price to look premium',
                 'Make Buy now bigger and redder only',
                 'Offer a lower-commitment first step such as a free masterclass, keeping Buy now for warm visitors',
                 'Remove all buttons'], 2,
                'The problem is commitment mismatch, not button size. A free masterclass matches cold readiness and creates warm leads; removing buttons or raising price solves nothing.',
                'content', 'medium'),
            scenario('Two CTA versions are tested: A gets 30 clicks from 500 visits, B gets 38 from 500. A colleague declares B the winner. What is the caution?',
                ['B is definitely better forever',
                 'The gap is small and may be chance; gather more data before deciding',
                 'Clicks never matter',
                 'Always pick the first version'], 1,
                'With 500 visits each, a difference of 8 clicks can easily be random variation. Declaring a winner early is the classic small-sample trap; more data or a bigger gap is needed.',
                'analytics', 'hard'),
            mcq('Why can a secondary WhatsApp button increase total leads?',
                ['WhatsApp clicks are counted as sales',
                 'It makes the page load faster',
                 'It replaces the need for a form for everyone',
                 'It rescues interested but hesitant visitors who will ask a question before committing to a form'], 3,
                'A gentler path captures people the primary CTA would lose. It complements rather than replaces the form, and a chat click is a lead signal, not a sale.',
                'content', 'medium'),
            mcq('Which button design choice most helps mobile conversion?',
                ['Tiny text link in grey',
                 'A large, high-contrast, thumb-friendly button with clear label',
                 'A button that moves when tapped',
                 'Five equal buttons in a row'], 1,
                'Mobile visitors tap with thumbs on small screens, so size, contrast and a clear label decide whether the CTA is usable. Tiny or moving targets and competing buttons create errors and hesitation.',
                'content', 'easy'),
        ],
    },
    (2, 'Lead Forms and CRO Basics'): {
        'objectives': [
            'Balance form length against lead quality for a given offer',
            'Reduce form friction with labels, defaults and error handling',
            'Explain conversion rate optimisation and the test-measure-learn loop',
            'Judge when a test result is trustworthy and when sample size is too small',
        ],
        'concept': (
            'Every form field costs conversions. People weigh the value of the offer against '
            'the effort and privacy risk of answering, so each extra question loses some '
            'visitors. The skill is balance: a free checklist may need only name and email, '
            'while a high-value consultation can justify phone, city and budget because '
            'sales time is expensive and unqualified leads waste it. Ask only what will be '
            'used, explain why sensitive fields are needed, and never ask for data the '
            'business will not act on.\n\n'
            'Conversion rate optimisation, or CRO, is the disciplined loop of measuring a '
            'baseline, forming a hypothesis about one change, testing it fairly, and keeping '
            'what works. An A/B test splits visitors between two versions and compares '
            'conversion rates. The trap is small samples: with a few hundred visits, a '
            'seemingly large percentage gap can be pure chance. CRO rewards patience, one '
            'clear change at a time, and decisions based on enough data.'
        ),
        'definitions': [
            ('Lead form', 'A form that collects contact details in exchange for an offer or enquiry.'),
            ('Form friction', 'Effort, confusion or privacy concern that makes visitors abandon a form.'),
            ('CRO', 'Conversion rate optimisation: systematically testing changes to raise conversion rate.'),
            ('A/B test', 'Splitting visitors between two versions to compare performance fairly.'),
            ('Hypothesis', 'A testable prediction, such as shortening the form will raise completions because effort falls.'),
        ],
        'key_points': [
            'Each field must earn its place: if nobody uses the answer, remove the question.',
            'Label fields clearly, show errors inline, and keep typed data when an error occurs.',
            'Multi-step forms can feel easier by starting with easy questions and asking contact details last.',
            'State what happens after submitting and how contact details will be used.',
            'Small test samples mislead: a big percentage gap on tiny numbers may be chance.',
        ],
        'example': (
            'Simulated example: a fictional Lucknow real-estate page asks 9 fields and '
            'converts 2% of 3,000 visits into 60 leads, of which 30 are qualified. It cuts '
            'to 4 fields (name, phone, city, budget range) and conversion rises to 3.6%, '
            'giving 108 leads, of which 54 are qualified. Qualified leads rise 80% even '
            'though lead quality rate stays at 50%. The lesson: judge a form change by '
            'qualified leads and cost per qualified lead, not raw form fills alone.'
        ),
        'mistakes': [
            'Asking for date of birth, full address and income to download a free checklist.',
            'Clearing the whole form when one field has an error.',
            'Declaring an A/B test winner after 40 visits because one version is ahead.',
            'Changing headline, form and price at once, then not knowing what caused the result.',
        ],
        'takeaways': [
            'Form length trades quantity against quality; measure qualified leads.',
            'Friction hides in labels, errors and unexplained sensitive questions.',
            'CRO is hypothesis, fair test, enough data, then decide.',
        ],
        'case_study': (
            'Fictional case: ShikshaBridge, an invented study-abroad consultancy in Kochi, '
            'used a 12-field enquiry form and received 25 leads a month. Advisors admitted '
            'half the fields were never read. The team cut the form to 5 fields, added '
            'inline error messages and a note promising a reply within one working day, then '
            'tested the change over four weeks. In simulated results, leads rose to 61 a '
            'month and qualified leads rose from 14 to 33, because effort fell while the '
            'questions that mattered for counselling stayed.'
        ),
        'practice': [
            mcq('What usually happens when unnecessary fields are added to a form?',
                ['More visitors abandon, so completions fall',
                 'Lead quality always improves',
                 'Nothing changes',
                 'Conversion rate rises'], 0,
                'Each field adds effort and privacy cost, so some visitors leave. Quality can rise if fields qualify leads, but useless fields only add friction with no benefit.',
                'content', 'easy'),
            ordering('Put the CRO loop steps in order.',
                ['Measure the baseline conversion rate',
                 'Write a hypothesis for one change',
                 'Run a fair A/B test',
                 'Keep the winner and plan the next test'],
                'Baseline first, then a hypothesis, then a fair test, then a decision. Testing without a baseline or hypothesis produces numbers nobody can interpret.',
                'analytics', 'easy'),
            mcq('A free checklist form asks for income and full home address. What is wrong?',
                ['Income fields load slowly',
                 'Nothing; more data is always better',
                 'The data asked far exceeds the value offered, creating friction and distrust',
                 'Checklists should never use forms'], 2,
                'Visitors weigh effort and privacy against value. Sensitive questions for a small freebie break that balance and signal data misuse.',
                'content', 'easy'),
            mcq('Which form error handling is best?',
                ['Submit anyway without telling the user',
                 'Hide the form permanently',
                 'Clear all fields and show a generic error at the top',
                 'Highlight the specific field, explain the fix, and keep other answers intact'], 3,
                'Specific inline errors with preserved data let visitors fix one problem quickly. Clearing everything punishes the visitor and causes abandonment.',
                'content', 'medium'),
        ],
        'challenge': [
            scenario('Simulated A/B test: version A converts 6 of 200 visits (3%), version B converts 10 of 200 (5%). What is the soundest conclusion?',
                ['Percentages cannot be compared',
                 'B is proven better; roll it out everywhere today',
                 'B leads, but with only 200 visits each the gap could be chance; collect more data',
                 'A is better because it was first'], 2,
                'A 4-conversion gap on 200 visits is well within random variation. Small samples are the classic CRO trap; the test needs more traffic or a longer run before a confident decision.',
                'analytics', 'hard'),
            mcq('Shortening a form doubles raw leads but qualified leads stay flat and sales time is wasted. What is the verdict?',
                ['Sales should work harder silently',
                 'Clear success because leads doubled',
                 'No real gain: judge by qualified leads and cost per qualified lead, not raw fills',
                 'Forms should always be one field'], 2,
                'Raw lead count is a vanity measure here. If qualified leads and revenue do not move while handling cost rises, the change failed its business test.',
                'analytics', 'medium'),
            scenario('A fictional page changes headline, form length and price together; conversion rises. What can the team conclude?',
                ['Price never matters',
                 'Testing is useless',
                 'The headline caused the rise',
                 'Something in the bundle helped, but which element is unknown; future tests should isolate changes'], 3,
                'Bundled changes confound cause and effect. The bundle can be kept, but learning requires isolating one change at a time in later tests.',
                'analytics', 'medium'),
            mcq('Why might a multi-step form outperform one long form?',
                ['It works without a submit button',
                 'It hides the total effort and starts with easy questions, building commitment before contact details',
                 'It collects no data',
                 'Visitors cannot abandon multi-step forms'], 1,
                'Starting easy creates momentum and asking contact details last feels fairer. Visitors can still abandon, so progress indicators and honest expectations still matter.',
                'content', 'medium'),
            mcq('A form converts 45 leads from 1,500 visits. What is its conversion rate?',
                ['30%', '33%', '0.3%', '3%'], 3,
                '45 / 1,500 = 0.03, which is 3%. The 30% option misplaces the decimal; always check whether the answer is plausible against the raw counts.',
                'analytics', 'easy'),
        ],
    },
    (2, 'Trust, Mobile and Page Performance'): {
        'objectives': [
            'List trust signals that reduce visitor hesitation',
            'Explain Core Web Vitals in plain language',
            'Prioritise mobile fixes that protect conversion',
            'Connect page speed and stability to revenue outcomes',
        ],
        'concept': (
            'Visitors decide in seconds whether a page feels safe. Trust signals include '
            'real reviews with names and places, clear pricing or price ranges, a physical '
            'address and working contact options, guarantees or refund terms, secure '
            'payment badges where relevant, and honest claims without exaggerated promises. '
            'Stock-photo smiles and vague claims such as number one in India without proof '
            'do the opposite: experienced visitors read them as decoration hiding weak '
            'evidence.\n\n'
            'Most Indian web traffic arrives on phones, often on uneven networks, so mobile '
            'performance is conversion performance. Core Web Vitals are Google measures of '
            'real user experience in plain terms: how fast the main content appears, how '
            'quickly the page responds when tapped, and how much the layout jumps around '
            'while loading. A page that loads slowly, ignores taps or shifts the button '
            'just as a thumb lands loses enquiries no headline can recover.'
        ),
        'definitions': [
            ('Trust signal', 'Visible evidence that a business is real and reliable, such as reviews, address or guarantees.'),
            ('Largest Contentful Paint', 'How long the main visible content takes to appear; faster feels more responsive.'),
            ('Interaction to Next Paint', 'How quickly the page visibly responds after a tap or click.'),
            ('Cumulative Layout Shift', 'How much page elements jump around during loading, causing mis-taps.'),
            ('Mobile-first', 'Designing for the small phone screen first, then expanding to desktop.'),
        ],
        'key_points': [
            'Specific proof beats slogans: named reviews, numbers with context, clear terms.',
            'Show contact options and location; anonymity reads as risk.',
            'Compress images and limit heavy scripts so main content appears fast on mobile data.',
            'Reserve space for images and banners so buttons do not jump under the thumb.',
            'Test on a mid-range Android phone on mobile data, not only on office Wi-Fi and a laptop.',
        ],
        'example': (
            'Simulated example: a fictional Indore dental clinic page takes 6 seconds to '
            'show its booking button on mobile data and converts 1.8% of 2,500 visits into '
            '45 bookings. After compressing images, removing an auto-playing video and '
            'fixing layout shift, main content appears in 2.2 seconds and conversion rises '
            'to 3%, giving 75 bookings from the same traffic. The 30 extra bookings cost no '
            'extra ad spend; speed and stability recovered demand the clinic had already paid for.'
        ),
        'mistakes': [
            'Fake-looking reviews with no names, dates or specifics.',
            'Testing only on a fast laptop and office Wi-Fi while customers use mid-range phones.',
            'Auto-playing heavy video above the fold that delays the headline and button.',
            'Pop-ups that cover the form on mobile and are hard to close.',
        ],
        'takeaways': [
            'Trust is specific evidence placed where doubt arises.',
            'Core Web Vitals measure loading, responsiveness and visual stability in user terms.',
            'Mobile speed work is often the cheapest conversion improvement available.',
        ],
        'case_study': (
            'Fictional case: CityCare Diagnostics, an invented lab chain in Patna, saw strong '
            'ad clicks but few test bookings from phones. Checks showed the booking button '
            'jumped as banner images loaded, causing mis-taps, and the page took over five '
            'seconds on mobile data. The team compressed images, reserved banner space, '
            'added named patient reviews and a clear home-collection price. In simulated '
            'results, mobile booking conversion rose from 1.6% to 2.9% within a month, '
            'because the page finally felt fast, stable and believable.'
        ),
        'practice': [
            mcq('Which is the strongest trust signal?',
                ['A claim of being number one with no evidence',
                 'Named reviews with place and service details, plus clear pricing',
                 'Stock photos of smiling strangers',
                 'A countdown timer that resets daily'], 1,
                'Specific, checkable proof builds trust. Unsupported superlatives, stock imagery and fake urgency signal manipulation and erode confidence.',
                'content', 'easy'),
            matching('Match each Core Web Vital to its plain-language meaning.',
                [('Largest Contentful Paint', 'How fast the main content appears'),
                 ('Interaction to Next Paint', 'How quickly the page responds to a tap'),
                 ('Cumulative Layout Shift', 'How much the layout jumps while loading')],
                'Loading speed, tap responsiveness and visual stability are the three user experiences measured. Confusing shift with speed leads to fixing the wrong problem.',
                'analytics', 'easy'),
            mcq('Why test pages on a mid-range phone with mobile data?',
                ['Phones always show higher conversion',
                 'It is the cheapest device available',
                 'It matches how most customers actually experience the page',
                 'Desktop testing is forbidden'], 2,
                'Real conditions reveal slow loads and layout problems that office Wi-Fi hides. Designing for the actual audience device protects conversion where it happens.',
                'analytics', 'easy'),
            mcq('What does layout shift cause for visitors?',
                ['Larger text',
                 'Faster loading',
                 'Buttons move as the page loads, causing mis-taps and frustration',
                 'Better rankings automatically'], 2,
                'When elements jump, thumbs land on the wrong target. Reserving space for images and banners prevents the shift.',
                'content', 'medium'),
        ],
        'challenge': [
            scenario('A fictional page converts 2% of 5,000 mobile visits. Speed fixes lift conversion to 2.8%. How many extra conversions, and what did traffic cost change?',
                ['40 extra; traffic cost unchanged because the same visits convert better',
                 '140 extra; traffic cost doubled',
                 '4 extra; cost halved',
                 'No change possible from speed'], 0,
                'Before: 100 conversions. After: 140. The gain is 40 from the same 5,000 visits, so media cost is unchanged. The tempting 140 is the new total, not the increase.',
                'analytics', 'medium'),
            mcq('A page shows a fake discount timer that resets for every visitor. What is the main risk?',
                ['Timers slow the page by exactly half',
                 'Search engines ban timers',
                 'It always increases sales safely',
                 'Visitors who notice lose trust, and deceptive urgency can breach advertising standards'], 3,
                'Manufactured urgency is a dark pattern: it may lift clicks briefly but damages trust and can violate consumer and advertising rules. Honest deadlines are different.',
                'content', 'medium'),
            scenario('Desktop conversion is 5%, mobile is 1.5%, and 80% of traffic is mobile. Where is the biggest opportunity?',
                ['Fix mobile speed, layout and tap targets, since most traffic converts worst there',
                 'Block mobile visitors',
                 'Buy more desktop ads only',
                 'Redesign the desktop page'], 0,
                'Overall results are dominated by mobile volume, so closing the mobile gap moves the total most. Blocking or ignoring the majority of traffic shrinks the business.',
                'analytics', 'hard'),
            mcq('Which change most directly reduces layout shift?',
                ['Reserving fixed space for images and banners before they load',
                 'Using brighter button colours',
                 'Writing a longer headline',
                 'Adding more pop-ups'], 0,
                'Reserved space means content does not jump when media arrives. Colours and headline length do not affect stability, and pop-ups usually worsen it.',
                'content', 'medium'),
            mcq('Why do clear prices or price ranges build trust?',
                ['Prices are legally identical everywhere',
                 'Visitors never compare prices',
                 'They guarantee the cheapest offer',
                 'They remove the fear of a surprise bill and let visitors self-qualify'], 3,
                'Price transparency answers a top objection early and filters out mismatched budgets before sales time is spent. It does not claim to be cheapest; it claims to be honest.',
                'content', 'easy'),
        ],
    },
    # ------------------------------------------------------------------
    # Module 3: Search Engine Optimization (SEO)
    # ------------------------------------------------------------------
    (3, 'How Search Engines Work'): {
        'objectives': [
            'Explain crawling, indexing and ranking in plain language',
            'Distinguish organic results from paid ads on a results page',
            'Describe what search engines reward: relevance, quality and usability',
            'Diagnose why a page might not appear in search at all',
        ],
        'concept': (
            'Search engines work in three broad steps. First, crawlers, which are automated '
            'programs, follow links and sitemaps to discover pages. Second, discovered '
            'pages are analysed and stored in a huge index, rather like a library catalogue '
            'that records what each page is about. Third, when someone searches, the engine '
            'ranks indexed pages for that query using signals such as relevance to the '
            'words and intent, content quality, links from other sites, freshness where it '
            'matters, and page experience on mobile.\n\n'
            'A page that is not crawled or not indexed cannot rank, however good it is. '
            'Common blockers include a robots instruction telling crawlers to stay away, a '
            'noindex tag, password protection, or simply no links pointing to the page. '
            'Organic results are earned through relevance and quality; paid ads are bought '
            'and labelled as sponsored. SEO is the practice of making pages discoverable, '
            'understandable and genuinely useful so they earn organic visibility over time.'
        ),
        'definitions': [
            ('Crawling', 'Automated discovery of pages by following links and sitemaps.'),
            ('Indexing', 'Analysing and storing a page in the search engine catalogue so it can be retrieved.'),
            ('Ranking', 'Ordering indexed pages for a query by predicted relevance and quality.'),
            ('Organic result', 'An unpaid search listing earned through relevance and quality.'),
            ('SERP', 'Search engine results page: the page of ads, results and features shown for a query.'),
        ],
        'key_points': [
            'Crawl, then index, then rank: a failure at an early step blocks everything after it.',
            'Internal links help crawlers discover pages and show which pages matter most.',
            'Ranking weighs relevance to intent, content quality, authority signals and mobile usability.',
            'Paid ads are labelled sponsored; organic visibility is earned and cannot be bought directly.',
            'SEO compounds slowly; it is not a switch that produces traffic overnight.',
        ],
        'example': (
            'Simulated example: a fictional Varanasi saree shop publishes 40 product pages '
            'but only 12 appear in search. Checking reveals the new pages have no internal '
            'links from category pages and are missing from the sitemap, so crawlers rarely '
            'find them. After adding category links and updating the sitemap, indexed pages '
            'rise to 37 within a few weeks in the simulation, and organic visits grow from '
            '300 to 720 a month. The content did not change; discoverability did.'
        ),
        'mistakes': [
            'Publishing pages with no internal links and expecting search engines to find them.',
            'Blocking crawlers in robots settings during development and forgetting to remove the block at launch.',
            'Expecting page-one rankings within days for competitive searches.',
            'Confusing paid ad position with organic ranking when reporting SEO progress.',
        ],
        'takeaways': [
            'No crawl or no index means no ranking, regardless of content quality.',
            'Links and sitemaps are the roads crawlers travel.',
            'Organic and paid listings are different systems with different rules.',
        ],
        'case_study': (
            'Fictional case: Himalaya Treks, an invented adventure company in Dehradun, '
            'rebuilt its website and watched organic enquiries collapse. Investigation showed '
            'the staging robots block had been copied to the live site, telling crawlers to '
            'stay away from every page. The team removed the block, submitted an updated '
            'sitemap and linked key trek pages from the homepage. In simulated results, '
            'indexed pages recovered from 9 to 64 over six weeks and enquiries returned to '
            'previous levels, a reminder that technical basics gate all content effort.'
        ),
        'practice': [
            mcq('What is the correct order of search engine steps?',
                ['Crawl, index, rank', 'Index, rank, crawl',
                 'Rank, index, crawl', 'Rank, crawl, index'], 0,
                'Pages must be discovered by crawling, stored through indexing, and only then ranked for queries. Ranking a page that was never indexed is impossible.',
                'seo', 'easy'),
            ordering('Put the journey of a new page in order.',
                ['Crawler discovers the page via a link or sitemap',
                 'Page is analysed and added to the index',
                 'Page is ranked against other pages for a query',
                 'Searcher clicks the organic result'],
                'Discovery precedes indexing, indexing precedes ranking, and clicks follow ranking. Expecting clicks before indexing skips the steps that make visibility possible.',
                'seo', 'easy'),
            mcq('How can you tell a paid result on a search results page?',
                ['It carries a sponsored or ad label',
                 'It has no description',
                 'It only appears on mobile',
                 'It is always first and unlabelled'], 0,
                'Paid listings are labelled as sponsored or ads. Position alone proves nothing, since organic results can also appear near the top.',
                'seo', 'easy'),
            mcq('A great page never appears in search. What should be checked first?',
                ['Whether it has enough pop-ups',
                 'Its font size',
                 'Whether it is crawlable and indexed, with no robots block or noindex tag',
                 'The owner horoscope'], 2,
                'Indexing gates ranking, so blockers are the first check. Cosmetic details cannot matter for a page the engine has not stored.',
                'seo', 'medium'),
        ],
        'challenge': [
            scenario('After a site launch, indexed pages fall from 200 to 15 and organic traffic collapses. What is the most likely cause?',
                ['Visitors lost interest overnight',
                 'A robots block or noindex setting from staging was copied to the live site',
                 'The logo is too large',
                 'Search engines dislike new websites'], 1,
                'A sudden index collapse after launch points to a technical block, classically a staging robots rule shipped live. Audience interest does not delete pages from the index.',
                'seo', 'medium'),
            mcq('Why do internal links matter for SEO?',
                ['They help crawlers discover pages and signal which pages are important',
                 'They replace the need for content',
                 'They guarantee first position',
                 'They are only for decoration'], 0,
                'Crawlers follow links, so internal linking controls discovery and importance signals. Links support good content; they neither replace it nor guarantee rankings.',
                'seo', 'medium'),
            mcq('Which statement about organic ranking is true?',
                ['It can be bought directly from the search engine',
                 'It is earned through relevance, quality and authority signals over time',
                 'It updates only once a year',
                 'It depends only on keyword repetition'], 1,
                'Organic visibility is earned, not sold; ads are the paid product. Keyword stuffing harms rather than helps, and rankings shift continuously as pages and signals change.',
                'seo', 'easy'),
            scenario('A fictional blog post ranks well for two years, then slowly slides as competitors publish fresher, deeper guides. What is the soundest response?',
                ['Add the keyword 200 times',
                 'Buy ads and call it SEO',
                 'Delete the post',
                 'Update and expand the post to serve current intent better, then monitor'], 3,
                'Ranking is competitive and intent evolves, so refreshing content to be genuinely more useful is the durable response. Keyword stuffing and relabelling ads as SEO fix nothing.',
                'seo', 'hard'),
            mcq('What does a sitemap do?',
                ['Lists important URLs to help crawlers discover them',
                 'Blocks unwanted visitors',
                 'Replaces internal links entirely',
                 'Designs the homepage layout'], 0,
                'A sitemap is a discovery aid listing URLs worth crawling. It complements internal links rather than replacing them, and it does not control access.',
                'seo', 'easy'),
        ],
    },
    (3, 'Keywords and Search Intent'): {
        'objectives': [
            'Classify searches by intent: informational, navigational, commercial and transactional',
            'Use keyword research to find demand, difficulty and wording customers use',
            'Match page type and content to the intent behind a keyword',
            'Avoid targeting keywords with traffic but no business value',
        ],
        'concept': (
            'A keyword is the wording people type into search, and search intent is the job '
            'they want done. Intent is commonly grouped as informational (how to reduce '
            'electricity bill), navigational (a brand or site name), commercial '
            'investigation (best inverter for home, reviews, comparison) and transactional '
            '(buy inverter online, price, near me). The same product can appear in all '
            'four, but each intent needs a different page: a guide, a homepage, a '
            'comparison, or a product page with price and buy options.\n\n'
            'Keyword research balances three things: demand (how many search), difficulty '
            '(how strong competing pages are) and value (whether searchers become '
            'customers). Long-tail phrases such as 2BHK interior design cost in Pune have '
            'lower volume but clearer intent and weaker competition than a broad term like '
            'interior design. Smart SEO targets the phrases real buyers use at each funnel '
            'stage, then checks the current results page to see what format search engines '
            'already reward for that intent.'
        ),
        'definitions': [
            ('Search intent', 'The underlying goal behind a query: to learn, find a site, compare or buy.'),
            ('Long-tail keyword', 'A longer, specific phrase with lower volume but clearer intent.'),
            ('Search volume', 'Estimated number of searches for a phrase in a period; an estimate, not a promise.'),
            ('Keyword difficulty', 'An estimate of how hard it is to rank, based on competing pages strength.'),
            ('Transactional query', 'A search showing readiness to buy or book, often including price, buy or near me.'),
        ],
        'key_points': [
            'Intent decides page type: guide for informational, comparison for commercial, product or service page for transactional.',
            'Check the live results page for a keyword; it reveals the format and depth search engines reward.',
            'Long-tail phrases convert better and are easier to win than broad head terms.',
            'Volume without buyer value is vanity traffic; a small phrase that brings customers wins.',
            'Use customer wording from calls and reviews, not internal jargon.',
        ],
        'example': (
            'Simulated example: a fictional Pune interior studio targets interior design, '
            'with high volume but national competitors, and ranks nowhere. Research shows '
            '2BHK interior design cost in Pune gets about 880 searches a month with local '
            'competitors and clear buying intent. The studio publishes a cost guide with '
            'ranges, photos and a consultation CTA. In the simulation it reaches the top '
            'five within three months, brings 420 visits a month and 17 consultation '
            'enquiries, while the broad term still brings none. Specific intent beat raw volume.'
        ),
        'mistakes': [
            'Targeting the highest-volume keyword regardless of intent or competition.',
            'Writing a sales page for an informational query, or a blog post for a buy-now query.',
            'Using company jargon customers never type into search.',
            'Chasing traffic keywords that attract students and job seekers instead of buyers.',
        ],
        'takeaways': [
            'Classify intent before choosing keywords or page formats.',
            'Long-tail local phrases often deliver customers sooner than head terms.',
            'The results page itself is research: match what already satisfies searchers.',
        ],
        'case_study': (
            'Fictional case: Shree Ganesh Sweets, an invented shop in Nashik, blogged about '
            'the history of mithai and got traffic from students, but no orders. Keyword '
            'review showed buyers searched order sweets online Nashik and best kaju katli '
            'near me, both transactional. The shop built a local ordering page with prices, '
            'delivery areas and reviews, keeping the blog for awareness. In simulated '
            'results, online orders rose from 40 to 130 a month, because pages finally '
            'matched the intent of people ready to buy.'
        ),
        'practice': [
            mcq('A search for how to clean a water purifier at home shows which intent?',
                ['Informational', 'Navigational', 'Commercial investigation', 'Transactional'], 0,
                'The searcher wants to learn how to do something, which is informational intent and suits a guide. There is no buying or brand-finding signal in the wording.',
                'seo', 'easy'),
            matching('Match each query to its intent.',
                [('Best laptop under ₹60,000 reviews', 'Commercial investigation'),
                 ('Buy running shoes online size 9', 'Transactional'),
                 ('What is compound interest', 'Informational'),
                 ('IRCTC train booking login', 'Navigational')],
                'Reviews and best signal comparison, buy signals transaction, what-is signals learning, and a named service login signals navigation. Page format should follow these intents.',
                'seo', 'easy'),
            mcq('Why are long-tail keywords attractive for a small business?',
                ['Search engines rank them automatically',
                 'They have the highest volume',
                 'Clearer intent and weaker competition make them winnable and more likely to convert',
                 'They need no content'], 2,
                'Specific phrases reveal exactly what the searcher wants and face fewer strong competitors. They still need genuinely useful pages; nothing ranks automatically.',
                'seo', 'medium'),
            mcq('Before writing for a keyword, why inspect the current results page?',
                ['To see what page type, depth and format already satisfies that intent',
                 'To count the ads only',
                 'It is never useful',
                 'To copy competitor text'], 0,
                'The results page shows what search engines judge as satisfying: guides, comparisons, videos or product pages. Matching that format is research; copying text is plagiarism and adds no value.',
                'seo', 'medium'),
        ],
        'challenge': [
            scenario('A fictional course page targets best digital marketing course and gets traffic but few enrolments; visitors read comparisons and leave. What is the likely issue?',
                ['The page needs more pop-ups',
                 'Best keywords never convert',
                 'The keyword intent is commercial investigation, so the page needs comparison proof, outcomes and pricing clarity, not only a sales pitch',
                 'Traffic is always bad'], 2,
                'Best signals comparison shopping: visitors want evidence against alternatives. A page that ignores comparison questions loses them, while proof, outcomes and transparent pricing serve the intent.',
                'seo', 'hard'),
            mcq('Keyword A: 50,000 searches, national giants ranking, vague intent. Keyword B: 600 searches, local intent, weak pages. For a new local business, which first?',
                ['Neither; keywords do not matter',
                 'A, and copy the top page',
                 'A, because volume is everything',
                 'B, because it is winnable and its searchers are likely buyers'], 3,
                'Expected value favours the winnable, high-intent phrase. Ranking nowhere for a huge term yields zero traffic, and copying competitors adds nothing.',
                'seo', 'medium'),
            mcq('Which query is most transactional?',
                ['What is meditation', 'Famous yoga teachers',
                 'History of yoga', 'Yoga classes near me fees and timings'], 3,
                'Near me plus fees and timings signals someone ready to join locally. The others are learning or browsing intent with no buying signal.',
                'seo', 'easy'),
            scenario('Analytics shows a blog post brings 5,000 visits a month but zero enquiries, mostly students copying notes. What is the soundest move?',
                ['Celebrate traffic and stop',
                 'Keep the post for awareness but add buyer-intent pages and a relevant next step, judging success by enquiries',
                 'Delete the post immediately',
                 'Stuff it with buy keywords'], 1,
                'Traffic without buyer intent is vanity for revenue goals. The fix is intent-matched pages and a sensible next step, not deleting useful content or stuffing keywords.',
                'seo', 'hard'),
            mcq('Where is the best source of customer keyword wording?',
                ['Competitor legal pages',
                 'Internal product codes',
                 'Sales calls, reviews, support questions and search suggestions',
                 'A dictionary'], 2,
                'Customers reveal their own vocabulary when they call, review and search. Internal jargon and codes are words buyers never type.',
                'seo', 'medium'),
        ],
    },
    (3, 'On-Page SEO Basics'): {
        'objectives': [
            'Write title tags and meta descriptions that earn clicks honestly',
            'Use headings, URLs and internal links to structure a page for readers and crawlers',
            'Place keywords naturally and avoid stuffing',
            'Add image alt text and descriptive anchor text correctly',
        ],
        'concept': (
            'On-page SEO is everything on the page itself that helps search engines '
            'understand it and searchers choose it. The title tag is the clickable headline '
            'in results and a strong relevance signal, so it should name the topic, include '
            'the main keyword naturally and stay readable. The meta description is the '
            'short summary under the title; it does not directly rank the page, but a clear '
            'benefit-led description earns more clicks from the same ranking. One clear H1 '
            'heading states the page topic, with H2 subheadings organising sections.\n\n'
            'Readable URLs, descriptive internal link anchor text and image alt text all '
            'help understanding and accessibility. Keywords belong where they read '
            'naturally: title, H1, opening lines, some subheadings and body. Repeating a '
            'phrase unnaturally, called keyword stuffing, reads badly and can be penalised. '
            'The durable rule is to write for the searcher first, structure clearly, and '
            'let relevance signals follow from genuinely covering the topic well.'
        ),
        'definitions': [
            ('Title tag', 'The page title shown as the clickable headline in search results.'),
            ('Meta description', 'A short summary shown under the title in results; it influences clicks more than ranking.'),
            ('H1 heading', 'The main on-page heading stating the topic; normally one per page.'),
            ('Anchor text', 'The clickable words of a link, which should describe the destination.'),
            ('Alt text', 'A text description of an image for accessibility and image understanding.'),
        ],
        'key_points': [
            'Title tag: main keyword near the start, clear benefit, readable length, unique per page.',
            'Meta description sells the click with a specific benefit and detail; avoid clickbait the page cannot honour.',
            'One H1, logical H2 sections, short readable URL with the topic words.',
            'Internal links with descriptive anchor text guide readers and crawlers to related pages.',
            'Write naturally: stuffing keywords harms readability and trust.',
        ],
        'example': (
            'Simulated example: a fictional Ahmedabad CA firm page titled Services ranks '
            'ninth for GST registration in Ahmedabad and gets a 1% click rate from 4,000 '
            'impressions, or 40 visits. It retitles the page GST Registration in Ahmedabad: '
            'Fees, Documents and Timeline, writes a meta description naming the fee range '
            'and 3-day process, and adds H2 sections for documents and steps. In the '
            'simulation, ranking improves to fifth and click rate rises to 3.5%, giving '
            'about 140 visits from the same impressions. Clearer relevance earned both rank and clicks.'
        ),
        'mistakes': [
            'Duplicate title tags such as Home or Services across many pages.',
            'Keyword stuffing that makes sentences unreadable.',
            'Anchor text like click here that describes nothing.',
            'Images with no alt text, or alt text stuffed with keywords instead of describing the image.',
        ],
        'takeaways': [
            'Title and meta description are your search-result advertisement: relevant and honest.',
            'Headings, URLs and internal links structure meaning for people and crawlers.',
            'Natural, thorough coverage beats repetition every time.',
        ],
        'case_study': (
            'Fictional case: Rosewood Furniture, an invented maker in Jodhpur, had product '
            'pages all titled Furniture with thin descriptions copied from a catalogue. '
            'Searchers could not tell pages apart and clicks were rare. The team wrote '
            'unique titles naming material and use, added dimensions, care details and '
            'delivery information, used descriptive alt text and linked related pieces. In '
            'simulated results, organic product visits rose 65% in a quarter and enquiry '
            'rate improved, because each page finally described one product clearly enough '
            'to be found and chosen.'
        ),
        'practice': [
            mcq('What is the main job of a meta description?',
                ['It directly guarantees ranking',
                 'It summarises the page benefit to earn clicks from search results',
                 'It replaces the page content',
                 'It hides keywords from visitors'], 1,
                'Meta descriptions influence whether searchers click, which matters at any ranking. They do not guarantee position and never substitute for real content.',
                'seo', 'easy'),
            matching('Match each element to its role.',
                [('Title tag', 'Clickable headline in search results'),
                 ('H1 heading', 'Main on-page topic heading'),
                 ('Alt text', 'Describes an image for accessibility'),
                 ('Anchor text', 'Clickable words describing a link destination')],
                'Each element has a distinct job for searchers, readers or assistive technology. Swapping their roles, such as stuffing alt text with keywords, breaks the purpose.',
                'seo', 'easy'),
            mcq('Which title tag is strongest for a page about home loan eligibility?',
                ['Welcome to our website', 'Home',
                 'Home Loan Eligibility: Income, Age and Documents Needed',
                 'Loans loans loans best loans cheap loans'], 2,
                'It names the topic and the specifics searchers want, in readable form. Generic titles say nothing and stuffed titles repel both readers and search engines.',
                'seo', 'easy'),
            mcq('Which anchor text is best for linking to a pricing page?',
                ['Link', 'Click here',
                 'See course fees and payment options', 'Here'], 2,
                'Descriptive anchor text tells readers and crawlers what the destination contains. Click here and similar phrases carry no meaning out of context.',
                'seo', 'medium'),
        ],
        'challenge': [
            scenario('A page ranks fourth with 10,000 impressions but only 150 clicks (1.5% CTR), while similar results earn about 5%. What should be tested first?',
                ['Add 500 keywords to the footer',
                 'Change the domain',
                 'Delete the page',
                 'Rewrite the title tag and meta description to match intent and state a clearer benefit'], 3,
                'Ranking is decent but the result is not being chosen, which points to title and description appeal. Stuffing or deleting destroys the ranking asset instead of improving its presentation.',
                'seo', 'medium'),
            mcq('Why is keyword stuffing harmful?',
                ['Search engines require exact repetition counts',
                 'It improves accessibility',
                 'It makes pages load faster',
                 'It reads unnaturally, erodes trust and can trigger spam penalties'], 3,
                'Stuffing sacrifices readability for a signal search engines no longer reward and may penalise. Natural coverage of the topic, including related terms, is the durable approach.',
                'seo', 'medium'),
            mcq('Two pages target the same keyword with near-identical content and both rank poorly. What is happening and what helps?',
                ['Too much traffic',
                 'The sitemap is too long',
                 'Nothing can be done',
                 'Cannibalisation: pages compete with each other; merge or differentiate them by intent'], 3,
                'When two pages chase one intent, signals split and neither ranks well. Merging into one strong page or separating intents concentrates relevance.',
                'seo', 'hard'),
            scenario('A fictional hotel page H1 says Welcome, title says Hotel, and the URL is /page?id=482. What is the priority fix?',
                ['Give the page a descriptive title, H1 and readable URL naming the hotel, city and key benefit',
                 'Remove all images',
                 'Translate the page into five languages at once',
                 'Add background music'], 0,
                'Search engines and guests cannot tell what the page offers from generic labels. Descriptive title, heading and URL fix relevance at the source.',
                'seo', 'medium'),
            mcq('Good alt text for a photo of a plumber fixing a kitchen tap is:',
                ['plumber plumber best plumber cheap plumber',
                 'Plumber repairing a leaking kitchen tap',
                 'image123.jpg',
                 'Click here'], 1,
                'Alt text describes the image for people who cannot see it. Keyword lists and file names fail accessibility and add no understanding.',
                'seo', 'easy'),
        ],
    },
    (3, 'Technical SEO and Site Audits'): {
        'objectives': [
            'Explain canonical tags, robots.txt, sitemaps and redirects in plain language',
            'Run a basic site audit checklist and prioritise fixes by impact',
            'Recognise duplicate content, broken links and redirect chains',
            'Protect SEO during a website migration or redesign',
        ],
        'concept': (
            'Technical SEO keeps the site machinery healthy so good content can be crawled, '
            'indexed and ranked. Four tools recur. A canonical tag tells search engines '
            'which version of similar pages is the main one to index. Robots.txt guides '
            'crawlers away from areas that should not be crawled, such as admin or search '
            'result pages, but it does not reliably remove pages from the index. An XML '
            'sitemap lists important URLs for discovery. Redirects send visitors and '
            'ranking signals from an old URL to a new one; a permanent 301 redirect is '
            'used when a page has moved for good.\n\n'
            'A site audit checks these systems plus broken links, duplicate titles, slow '
            'mobile pages, missing HTTPS and orphan pages with no internal links, then '
            'prioritises by impact: indexation blockers first, then major usability and '
            'duplication issues, then minor polish. Migrations are the danger moment: '
            'changing URLs without a redirect map can erase years of organic visibility '
            'overnight, so every important old URL needs a planned destination.'
        ),
        'definitions': [
            ('Canonical tag', 'A signal naming the preferred version among duplicate or similar pages.'),
            ('Robots.txt', 'A file guiding crawlers on which areas not to crawl; not a reliable de-indexing tool.'),
            ('301 redirect', 'A permanent redirect from an old URL to a new one, passing most ranking signals.'),
            ('Redirect chain', 'Multiple redirects in sequence, which slow loading and dilute signals.'),
            ('Orphan page', 'A page with no internal links pointing to it, hard for crawlers and visitors to find.'),
        ],
        'key_points': [
            'Audit order: indexation blockers, then duplication and broken links, then speed and polish.',
            'Use canonical tags for duplicate variants such as filter or print versions of a page.',
            'Robots.txt controls crawling, not indexing; use noindex to keep a page out of results.',
            'Every changed URL in a migration needs a 301 redirect to the closest matching new page.',
            'Fix redirect chains by pointing old URLs directly at the final destination.',
        ],
        'example': (
            'Simulated example: a fictional Surat textile exporter audits its 300-page site '
            'and finds 45 duplicate product pages from filter URLs, 28 broken internal '
            'links, and 12 redirect chains from two past redesigns. It adds canonical tags '
            'to filter variants, repairs or redirects broken links, and shortens chains to '
            'single 301s. In the simulation, indexed quality pages rise from 210 to 268, '
            'crawl waste falls, and organic enquiries grow 22% over a quarter. No new '
            'content was written; existing value stopped leaking.'
        ),
        'mistakes': [
            'Using robots.txt to try to remove a page from search results.',
            'Launching a redesigned site with new URLs and no redirect map.',
            'Canonical tags pointing every page to the homepage.',
            'Auditing only the homepage while product and blog templates carry the real faults.',
        ],
        'takeaways': [
            'Canonical, robots, sitemap and redirects each solve a different technical problem.',
            'Prioritise audit fixes by impact on indexation and revenue pages.',
            'Migrations without redirect maps are the fastest way to lose organic traffic.',
        ],
        'case_study': (
            'Fictional case: Vaigai Hospitals, an invented clinic group in Madurai, migrated '
            'to a new website and lost 60% of organic appointment bookings in a month. The '
            'audit found old doctor profile URLs returning errors with no redirects, so '
            'their rankings and inbound links pointed at dead pages. The team mapped every '
            'old URL to its new equivalent with 301 redirects and resubmitted the sitemap. '
            'In simulated results, bookings recovered to 90% of previous levels within two '
            'months, showing that redirect planning is patient-acquisition planning.'
        ),
        'practice': [
            mcq('What does a canonical tag do?',
                ['Names the preferred version among duplicate or similar pages',
                 'Speeds up images',
                 'Writes the meta description',
                 'Blocks all crawlers'], 0,
                'Canonicals consolidate duplicate variants so search engines index the main version. Blocking crawlers is the robots job, and canonicals do not affect media speed.',
                'seo', 'easy'),
            matching('Match each technical tool to its job.',
                [('Robots.txt', 'Guides crawlers away from areas not to crawl'),
                 ('XML sitemap', 'Lists important URLs for discovery'),
                 ('301 redirect', 'Permanently moves an old URL to a new one'),
                 ('Noindex tag', 'Keeps a page out of search results')],
                'Each tool has one primary job. The classic confusion is robots.txt versus noindex: one controls crawling, the other controls indexing.',
                'seo', 'easy'),
            mcq('A page moved permanently to a new URL. What should be set up?',
                ['A 301 redirect from the old URL to the new one',
                 'A robots block on the new page',
                 'Nothing; visitors will guess',
                 'A 404 error page'], 0,
                'A 301 sends visitors and ranking signals to the new location. Leaving a 404 wastes inbound links and frustrates anyone with the old address.',
                'seo', 'easy'),
            mcq('What is an orphan page?',
                ['A page with no images',
                 'A page with no internal links pointing to it',
                 'A page in another language',
                 'A deleted page'], 1,
                'Without internal links, crawlers and visitors struggle to find the page. Adding relevant links from related pages is the standard fix.',
                'seo', 'medium'),
        ],
        'challenge': [
            scenario('A team blocks a sensitive PDF in robots.txt, yet it still appears in search results. Why?',
                ['Search engines ignore all rules',
                 'PDFs cannot be removed',
                 'The sitemap is too short',
                 'Robots.txt controls crawling, not indexing; the URL can be indexed from links, so noindex or access control is needed'], 3,
                'Blocking crawling can even prevent the engine seeing a noindex instruction. Keeping something out of results needs noindex on the resource or genuine access restriction.',
                'seo', 'hard'),
            mcq('An audit finds: a robots block on the whole site, three duplicate titles, and one slow blog image. What is fixed first?',
                ['The slow image',
                 'The site-wide robots block, because it prevents crawling and indexing entirely',
                 'The duplicate titles',
                 'All are equal'], 1,
                'Impact ordering puts indexation blockers first: nothing else matters if crawlers cannot enter. Titles and image weight are real but minor by comparison.',
                'seo', 'medium'),
            scenario('Old URL redirects to a second URL, which redirects to a third, which redirects to the live page. What is this and the fix?',
                ['A redirect chain; point the old URL directly to the final page with one 301',
                 'Normal behaviour; leave it',
                 'A sitemap error; remove the sitemap',
                 'A canonical loop; delete the page'], 0,
                'Chains slow loading and dilute signals at each hop. A single direct 301 from the original URL to the final destination is the clean fix.',
                'seo', 'medium'),
            mcq('During a migration, which preparation most protects organic traffic?',
                ['A redirect map from every important old URL to its closest new equivalent',
                 'Deleting old content early',
                 'Changing all URLs for freshness',
                 'A new logo'], 0,
                'Rankings and inbound links attach to URLs, so mapping each old URL to its successor preserves them. Unmapped URL changes are the classic migration disaster.',
                'seo', 'medium'),
            mcq('Filter URLs create 200 near-duplicate category pages. What is the standard handling?',
                ['Delete the category page',
                 'Block the whole site in robots.txt',
                 'Let all 200 compete in search',
                 'Canonicalise filter variants to the main category page and keep the main page indexable'], 3,
                'Canonicals consolidate variants into the main page, preventing duplication from splitting signals. Deleting or blocking the category destroys the asset being protected.',
                'seo', 'hard'),
        ],
    },
}

ASSIGNMENTS = {
    1: {
        'title': 'Build a Funnel and KPI Plan for a Fictional Local Business',
        'instructions': (
            'Choose or invent a fictional local business (for example a tuition centre, '
            'clinic, gym or online shop) and label all numbers as simulated. Deliver a '
            'document or slides containing: (1) a one-paragraph definition of what digital '
            'marketing must achieve for this business; (2) two evidence-based personas with '
            'goal, trigger, objections, budget and preferred channels; (3) a funnel map '
            'matching at least three channels to awareness, consideration and conversion, '
            'with the metric for each stage; (4) one SMART goal with a cost ceiling; and '
            '(5) backwards funnel maths from the sales or lead target to required enquiries, '
            'visits and indicative budget, showing every calculation. State assumptions '
            'explicitly and note one vanity metric you will deliberately not use as a KPI.'
        ),
        'rubric': [
            {'criterion': 'Personas and audience insight', 'points': 25,
             'description': 'Two distinct personas with goal, trigger, objections, budget and channels, grounded in plausible evidence rather than stereotypes.'},
            {'criterion': 'Funnel and channel fit', 'points': 25,
             'description': 'Channels matched to funnel stages with a sensible job and metric per stage; awareness and intent roles distinguished.'},
            {'criterion': 'SMART goal and KPI choice', 'points': 20,
             'description': 'Goal is specific, measurable, achievable, relevant and time-bound with a cost ceiling; KPIs connect to decisions, not vanity.'},
            {'criterion': 'Backwards funnel maths', 'points': 20,
             'description': 'Calculations from target through close rate and conversion rate to visits and budget are correct, shown step by step, with assumptions stated.'},
            {'criterion': 'Clarity and honest labelling', 'points': 10,
             'description': 'Simulated numbers labelled as such, presentation clear enough for a business owner to act on.'},
        ],
    },
    2: {
        'title': 'Landing Page Audit and Redesign Proposal',
        'instructions': (
            'Pick a fictional business and either audit a sample landing page provided by '
            'your trainer or design one on paper or in slides. Deliver: (1) an anatomy '
            'audit covering headline, sub-headline, proof, offer, CTA and form, noting '
            'message match with the ad that sends traffic; (2) rewritten headline, primary '
            'CTA copy and reassurance microcopy, with a low-commitment secondary option; '
            '(3) a lead form specification listing every field and why it earns its place; '
            '(4) a trust, mobile and performance checklist including Core Web Vitals in '
            'plain language; and (5) one A/B test hypothesis with the metric, the minimum '
            'data you would collect before deciding, and how you would judge qualified '
            'leads rather than raw fills. Label any example numbers as simulated.'
        ),
        'rubric': [
            {'criterion': 'Anatomy audit quality', 'points': 25,
             'description': 'Audit identifies real strengths and faults across headline, proof, offer, CTA and form, including message match.'},
            {'criterion': 'CTA and copy rewrite', 'points': 20,
             'description': 'Headline states outcome and audience; CTA uses verb plus outcome with reassurance microcopy and a secondary low-commitment path.'},
            {'criterion': 'Form design and friction', 'points': 20,
             'description': 'Every field justified by use; error handling, privacy explanation and post-submit expectation addressed.'},
            {'criterion': 'Trust, mobile and performance', 'points': 20,
             'description': 'Specific trust signals proposed; mobile layout and Core Web Vitals explained plainly with concrete fixes.'},
            {'criterion': 'CRO test plan', 'points': 15,
             'description': 'Single-change hypothesis, fair test design, sample-size caution and qualified-lead success measure.'},
        ],
    },
    3: {
        'title': 'SEO Starter Plan: Keywords, On-Page Fixes and Technical Audit',
        'instructions': (
            'For a fictional local business with a small website (invent the pages if '
            'needed), deliver an SEO starter plan containing: (1) a keyword table of at '
            'least eight phrases classified by search intent, with the page type each '
            'needs and a note on demand, difficulty and buyer value; (2) on-page rewrites '
            'for two pages: title tag, meta description, H1 and internal link suggestions '
            'with descriptive anchor text; (3) a technical audit checklist covering '
            'crawlability, indexing, canonical tags, robots.txt, sitemap, redirects, '
            'broken links and orphan pages, with findings prioritised by impact; and '
            '(4) a 90-day action order explaining what you would do first and why. '
            'Label all traffic or ranking numbers as simulated examples.'
        ),
        'rubric': [
            {'criterion': 'Keyword and intent analysis', 'points': 30,
             'description': 'At least eight phrases correctly classified by intent, matched to page types, with demand, difficulty and value weighed.'},
            {'criterion': 'On-page optimisation', 'points': 25,
             'description': 'Title tags, meta descriptions, H1s and internal links are relevant, natural and click-worthy without stuffing.'},
            {'criterion': 'Technical audit', 'points': 25,
             'description': 'Canonical, robots, sitemap, redirects, broken links and orphans checked and explained correctly, fixes prioritised by impact.'},
            {'criterion': 'Prioritised 90-day plan', 'points': 10,
             'description': 'Actions sequenced sensibly, indexation and revenue pages first, with reasons given.'},
            {'criterion': 'Clarity and honest labelling', 'points': 10,
             'description': 'Simulated numbers labelled, plan readable by a non-technical business owner.'},
        ],
    },
}
