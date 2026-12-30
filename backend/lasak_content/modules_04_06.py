"""Modules 04-06 original draft content (trainer verification pending).

All businesses, people and numbers are fictional/simulated and labelled
as such. No copied text.
"""
from lasak_content.helpers import mcq, scenario, matching, ordering

C, S, G = 'content', 'social', 'google_ads'

TOPICS = {
# ================= Module 4: Content Marketing =================
(4, 'Content Strategy'): {
 'objectives': [
  'Explain how a content strategy links audience, business goal and topics',
  'Design a pillar-and-cluster topic structure for a small business',
  'Choose content formats by funnel stage and available resources',
  'Set a measurable goal for a piece of content before writing it'],
 'concept': (
  'A content strategy is a decision system, not a pile of ideas. It starts with one business goal — for example, more enquiries, online orders or course sign-ups — then asks which audience must act, what questions stop them acting, and which topics answer those questions best. Without that chain, a team publishes whatever feels interesting that week and cannot tell whether any of it worked.\n\n'
  'A practical structure is pillar and cluster. A pillar page covers a broad, valuable theme in depth, such as "choosing a water purifier for a Chennai home". Cluster pieces answer narrower questions around it — maintenance costs, RO versus UV, servicing intervals — and each links back to the pillar and to relevant siblings. Search engines and readers both see a coherent subject, not scattered posts.\n\n'
  'Finally, match format to intent and capacity: guides for research, comparisons for evaluation, demonstrations and offers for decision. A strategy a two-person team can sustain beats an ambitious plan abandoned in month two.'),
 'definitions': [
  ('Content strategy', 'A documented plan linking audience, goals, topics, formats, channels and measurement.'),
  ('Pillar page', 'A broad, in-depth page on a core theme that cluster pieces link to.'),
  ('Cluster content', 'Narrower pieces answering specific sub-questions around a pillar.'),
  ('Search intent', 'What the searcher actually wants to do: learn, compare, buy or find a place.')],
 'key_points': [
  'Start from a business goal and work backwards to topics, never the reverse.',
  'One strong pillar with linked clusters usually outperforms many unrelated posts.',
  'Map each topic to a funnel stage: awareness, consideration or decision.',
  'Audit what already exists before creating; update or merge weak duplicates.',
  'Every piece needs an owner, a next step for the reader and a success metric.'],
 'example': (
  'Simulated example: fictional "AquaPure Chennai" sells purifiers at ₹14,999. Instead of 30 random posts, it builds 1 pillar ("Water purifier buying guide") plus 6 cluster articles. In a simulated 90 days the cluster earns 4,800 visits and 96 demo requests — a 2% visit-to-lead rate. If 12 demos become sales, revenue is 12 × ₹14,999 = ₹1,79,988, which can be compared with the writing cost to judge the strategy.'),
 'mistakes': [
  'Publishing topics chosen only by keyword volume, with no link to what the business sells.',
  'Writing five near-identical posts that compete with each other instead of one pillar and distinct clusters.',
  'No internal links, so readers and search engines cannot see how pieces relate.',
  'Measuring only page views when the goal was enquiries or sales.'],
 'takeaways': [
  'Strategy = goal + audience + topics + formats + measurement.',
  'Pillar-and-cluster gives depth without duplication.',
  'Sustainable cadence beats an unsustainable content blitz.'],
 'case_study': (
  'Fictional case study (simulated numbers): "Kaveri Tiffin Co.", an invented Bengaluru meal-subscription service, had 40 blog posts about festivals and recipes but few orders. The team kept 8 posts, merged duplicates, and built one pillar on "healthy office lunch plans" with clusters on pricing, protein content, delivery areas and pausing a subscription. Each cluster linked to the pillar and to a trial-order page. Over a simulated quarter, trial orders from organic search rose from 22 to 61 per month, while publishing fell from eight posts a month to three better ones. The lesson: fewer, connected pieces aimed at buying questions.'),
 'practice': [
  mcq('What should a content strategy start from?',
      ['A list of trending hashtags', 'A business goal and the audience who must act', 'Whatever competitors posted yesterday', 'The longest possible keyword list'],
      1, 'Goals first: topics are chosen because they move a defined audience toward a defined action.', C, 'easy'),
  matching('Match each piece to its role in a pillar-and-cluster structure.',
      [('Pillar page', 'Broad in-depth guide to the core theme'),
       ('Cluster article', 'Narrow answer to one sub-question'),
       ('Internal link', 'Connects cluster, pillar and related pieces'),
       ('Call to action', 'The reader\u2019s next step, such as booking a demo')],
      'The pillar anchors the theme, clusters add depth, links show the relationship, and the call to action converts interest.', C, 'easy'),
  scenario('A fictional salon has 25 posts about celebrity hairstyles but almost no bookings. What is the best first fix?',
      ['Buy followers', 'Post twice as often', 'Add clusters answering price, location and booking questions, linked to a services pillar', 'Delete the website'],
      2, 'The gap is decision-stage content. Booking-intent clusters linked to a services pillar connect attention to revenue.', C, 'medium'),
  mcq('Which metric best judges content whose goal is demo requests?',
      ['Demo requests and their conversion rate', 'Number of words published', 'Social likes alone', 'Total page views'],
      0, 'Measure the action the content was built to produce, not vanity volume.', C, 'medium')],
 'challenge': [
  scenario('Fictional "AquaPure" gets 4,800 simulated visits and 96 demo requests from a cluster. What is the visit-to-lead rate?',
      ['20%', '48%', '0.2%', '2%'], 3,
      '96 ÷ 4,800 = 0.02, i.e. 2%. Always divide conversions by visits, not the reverse.', C, 'medium'),
  ordering('Put building a pillar-and-cluster plan in a sensible order.',
      ['Define the business goal and audience', 'Research questions at each funnel stage',
       'Choose the pillar theme', 'Plan cluster topics and internal links',
       'Publish, measure and update'],
      'Goal and audience constrain topic research; structure comes before publishing; measurement feeds updates.', C, 'medium'),
  mcq('Two existing posts answer almost the same query and both rank poorly. The usual best move is to:',
      ['Add more keywords to both titles', 'Write a third version', 'Merge them into one stronger piece and redirect the weaker URL', 'Hide both from search'],
      2, 'Merging concentrates relevance and links into one page instead of splitting signals across duplicates.', C, 'hard'),
  scenario('A two-person fictional bakery can produce 6 hours of content a week. Which plan is most strategic?',
      ['Daily long videos on five platforms', 'One pillar plus two cluster pieces a month, repurposed to social', 'Copy a large chain’s calendar', 'Publish nothing until a full team is hired'],
      1, 'Strategy must fit capacity. A small, linked, repurposed set is sustainable and measurable.', C, 'medium'),
  mcq('A comparison page "Plan A vs Plan B" mainly serves which funnel stage?',
      ['Post-purchase support only', 'Recruitment', 'Awareness', 'Consideration'],
      3, 'Comparisons help people who already know the category and are evaluating options.', C, 'easy'),
  mcq('Which is the strongest reason to audit content before creating more?',
      ['Existing pieces may need updating, merging or linking rather than replacing', 'Old content always harms rankings', 'New content is never needed', 'Audits are legally required monthly'],
      0, 'An audit often finds quick wins: refresh, merge, interlink or retire, before spending on new pieces.', C, 'hard')],
},

(4, 'Planning a Content Calendar'): {
 'objectives': [
  'Build a realistic monthly content calendar with owners and deadlines',
  'Balance evergreen, seasonal and campaign content across a month',
  'Set a cadence a small team can sustain without quality collapse',
  'Use a simple review loop to improve the next month\u2019s plan'],
 'concept': (
  'A content calendar turns strategy into dated commitments: what will be published, where, by whom, and by when. A useful calendar entry carries more than a title — it records the audience, funnel stage, format, channel, owner, deadline, status and the metric that will judge it. That detail prevents the common failure where three people assume someone else is writing Friday\u2019s post.\n\n'
  'Cadence should follow capacity, not ambition. For many small teams, two quality blog posts a month plus three social posts a week is plenty if each piece is promoted and repurposed. Plan a mix: mostly evergreen material that stays useful, some seasonal pieces prepared four to six weeks ahead, and space for campaign or reactive content.\n\n'
  'Work in batches where possible — research one day, draft the next — and keep a small buffer of finished pieces so illness or a busy sales week does not empty the calendar. Review monthly: keep what earned its goal, fix or drop what did not.'),
 'definitions': [
  ('Content calendar', 'A dated plan of pieces with channel, owner, status and goal for each item.'),
  ('Evergreen content', 'Material that stays useful for a long time, such as a how-to guide.'),
  ('Cadence', 'How often content is published on each channel.'),
  ('Content buffer', 'Finished pieces held in reserve so publishing survives busy weeks.')],
 'key_points': [
  'Every entry needs an owner, deadline, channel, funnel stage and success metric.',
  'Choose cadence from real capacity; consistency beats short bursts.',
  'Aim roughly for a mix of evergreen, seasonal and campaign content.',
  'Prepare seasonal content 4–6 weeks early so it can be found in time.',
  'Batch similar work and keep a buffer of 2–3 finished pieces.'],
 'example': (
  'Simulated example: fictional "SpiceRoute Foods" plans one month as 2 blog posts, 12 social posts, 4 short videos and 1 email. One writer needs about 5 hours per blog post and 45 minutes per social post, so the load is roughly 10 + 9 + 6 + 2 = 27 hours for the month — feasible part-time. After the simulated month, the email drove 38 orders at an average ₹649, i.e. ₹24,662 attributed revenue, so next month\u2019s calendar protects email time first.'),
 'mistakes': [
  'Planning daily long-form content with a team that has a few hours a week.',
  'A calendar of titles only, with no owner, status or goal.',
  'Starting Diwali or exam-season content the week it is needed.',
  'Never reviewing results, so weak formats repeat every month.'],
 'takeaways': [
  'A calendar is a commitment system: owner, date, channel, metric.',
  'Sustainable cadence plus a buffer beats heroic bursts.',
  'Monthly review turns publishing into learning.'],
 'case_study': (
  'Fictional case study (simulated numbers): "Nila Yoga Studio", an invented Kochi studio, posted whenever someone remembered, averaging nine posts one month and none the next. The owner built a simple calendar: two evergreen blog posts monthly, three social posts weekly, one seasonal workshop push per quarter, each with an owner and a booking or enquiry metric. She batched filming on Sunday mornings and kept three posts in reserve. Over a simulated six months, trial-class bookings from content rose from 14 to 31 a month, and no week went empty. The calendar worked because it matched her real hours.'),
 'practice': [
  mcq('Which calendar entry is most complete?',
      ['"Blog post — soon"', '"Guide to monsoon skincare — blog, Priya, draft 5th, publish 12th, goal: 40 guide downloads"', '"Something for Instagram"', '"Content!!!"'],
      1, 'A complete entry names topic, channel, owner, dates and the metric that defines success.', C, 'easy'),
  ordering('Order these calendar-planning steps sensibly.',
      ['Check team capacity and hours', 'Choose cadence per channel',
       'Place evergreen, seasonal and campaign pieces', 'Assign owners and deadlines',
       'Review results and adjust next month'],
      'Capacity constrains cadence; placement and ownership follow; review closes the loop.', C, 'medium'),
  scenario('A fictional shop wants daily videos but has one marketer with 10 hours a week. Best advice?',
      ['Post unedited duplicates daily', 'Promise daily videos anyway', 'Cut to a sustainable cadence, e.g. two videos a week, done well and repurposed', 'Stop all marketing'],
      2, 'An unkeepable cadence collapses quality and consistency; a smaller promise kept weekly wins.', C, 'medium'),
  mcq('When should seasonal content for a festival usually be prepared?',
      ['4–6 weeks ahead', 'After the festival', 'Never; seasonal content does not work', 'The day before'],      0, 'Early preparation leaves time for production, indexing, promotion and stock or booking readiness.', C, 'easy')],
 'challenge': [
  scenario('Simulated: a writer needs 5 hours per blog post and 45 minutes per social post. What is the load for 2 blogs and 12 social posts?',
      ['About 30 hours', 'About 60 hours', 'About 10 hours', 'About 19 hours'], 3,
      '2 × 5 = 10 hours; 12 × 0.75 = 9 hours; total about 19 hours. Costing time prevents over-planning.', C, 'medium'),
  matching('Match each content type to a planning example.',
      [('Evergreen', 'How to choose running shoes for flat feet'),
       ('Seasonal', 'Monsoon home-care checklist, published in May'),
       ('Campaign', 'Launch-week posts for a new course batch'),
       ('Reactive', 'A helpful post responding to a local event')],
      'Evergreen lasts, seasonal is timed ahead, campaign supports a launch, reactive responds quickly.', C, 'easy'),
  mcq('A month\u2019s posts got views but zero enquiries. The best calendar change is to:',
      ['Only post memes', 'Double posting volume', 'Add decision-stage pieces with clear next steps and track enquiries', 'Remove all calls to action'],
      2, 'The mix lacked bottom-of-funnel content; fix the mix and the metric, not just the volume.', C, 'hard'),
  scenario('Fictional team keeps missing deadlines because approvals arrive late. Which calendar fix helps most?',
      ['Plan more pieces', 'Add approval deadlines and a finished-piece buffer', 'Remove owners so anyone can help', 'Publish without review'],
      1, 'Bottlenecks need dated approval steps and reserve content, not more work in the queue.', C, 'medium'),
  mcq('Why batch similar production tasks?',
      ['Platforms require it', 'It removes the need for a calendar', 'It guarantees viral posts', 'It reduces context-switching and makes quality checks easier'],
      3, 'Filming or designing several pieces in one session is faster and more consistent than daily one-offs.', C, 'easy'),
  mcq('A healthy monthly mix for a small business is closest to:',
      ['Mostly evergreen value, some seasonal, some campaign, few pure offers', '100% reactive trends', 'Only content copied from competitors', '100% sales offers'],
      0, 'Value-led evergreen builds trust and search presence; offers work better as a minority of the mix.', C, 'hard')],
},

(4, 'Writing That Converts'): {
 'objectives': [
  'Write headlines and hooks that earn the next line without clickbait',
  'Structure a page so benefits, proof and the next step are unmissable',
  'Use plain language, specificity and social proof ethically',
  'Match the call to action to the reader\u2019s stage of readiness'],
 'concept': (
  'Writing converts when it helps the right reader make a decision. The headline and first lines — the hook — must promise a specific, relevant outcome and then deliver it. "5 ways to cut your salon\u2019s no-shows" works because it names the reader, the problem and the payoff; "You won\u2019t believe this trick" earns a click and loses trust when the page cannot repay it.\n\n'
  'Structure does most of the persuading. Lead with the reader\u2019s problem, show the benefit in concrete terms, support it with proof such as a genuine testimonial, numbers or a demonstration, handle the obvious objection, then give one clear call to action. Features describe the product; benefits describe the reader\u2019s improved situation, so translate: not "500 ml bottle" but "a month of refills in one bottle".\n\n'
  'Plain words, short paragraphs, subheadings and specific numbers respect busy readers, especially on mobile. Match the ask to readiness: a first-time reader may download a guide; a returning comparer may book a demo.'),
 'definitions': [
  ('Hook', 'The opening lines that earn continued attention with a specific, honest promise.'),
  ('Benefit', 'The improvement the reader gets, as opposed to a product feature.'),
  ('Call to action (CTA)', 'The single next step asked of the reader, such as "Book a free demo".'),
  ('Social proof', 'Evidence others trust you: genuine reviews, results, client names with permission.')],
 'key_points': [
  'Headline = specific reader + problem or outcome, honestly delivered.',
  'Translate every feature into a reader benefit.',
  'One page, one primary call to action, repeated after proof sections.',
  'Specific numbers and real proof beat adjectives like "best" and "amazing".',
  'Write for mobile scanning: subheadings, short paragraphs, front-loaded points.'],
 'example': (
  'Simulated example: fictional "FitTrack Studio" rewrote a page from "Welcome to our gym, world-class facilities" to "Lose your first 3 kg in 8 weeks — small-group coaching in Indiranagar, ₹2,999/month, first session free". In a simulated test with 1,000 visits each, trial bookings rose from 18 (1.8%) to 41 (4.1%). The change was not louder claims but specificity: outcome, place, price and a low-risk next step.'),
 'mistakes': [
  'Clickbait headlines the page cannot deliver, destroying trust.',
  'Listing features with no benefit translation.',
  'Five competing calls to action, so readers choose none.',
  'Invented testimonials or results — unethical and, in many places, unlawful.'],
 'takeaways': [
  'Specific, honest hooks earn attention; proof earns action.',
  'Benefits sell, features support.',
  'One clear next step, matched to readiness.'],
 'case_study': (
  'Fictional case study (simulated numbers): "BrightPath Tutorials", an invented Pune coaching centre, had a homepage full of "best faculty, excellent results" and 12 enquiry calls a month from about 900 visits. The rewrite led with "Class 10 maths, batches of 15, weekly parent updates — book a free diagnostic test", added two genuine parent quotes with permission, fees, timings and one repeated call to action. Simulated enquiries rose to 34 a month from similar traffic. Nothing about the teaching changed; the page finally answered the questions parents actually ask before calling.'),
 'practice': [
  mcq('Which headline is strongest for a booking page?',
      ['"You won’t believe this salon secret"', '"Haircut + spa in Koramangala from ₹899 — book in 2 minutes"', '"Best best best salon"', '"Welcome to our website"'],
      1, 'It is specific about offer, place and price, and promises only what the page delivers.', C, 'easy'),
  matching('Match each feature to its reader benefit.',
      [('500 ml refill bottle', 'A month between refills'),
       ('Batches of 15 students', 'More attention per child'),
       ('Same-day delivery in the city', 'Order at lunch, use it tonight'),
       ('Free first session', 'Try before paying anything')],
      'Benefits translate product facts into the reader\u2019s improved situation.', C, 'easy'),
  scenario('A page asks visitors to call, WhatsApp, download, subscribe and visit — all in the hero. What is the fix?',
      ['Make every button red', 'Add a sixth option', 'Choose one primary action for that page and demote the rest', 'Remove the headline'],
      2, 'Competing asks split attention; one primary next step converts better.', C, 'medium'),
  mcq('Which proof is ethical and persuasive?',
      ['A real customer quote used with permission, naming the result', '"Thousands trust us" with no evidence', 'A competitor’s results presented as yours', 'An invented five-star review'],
      0, 'Real, permitted, specific proof builds trust; fabricated proof is deceptive.', C, 'easy')],
 'challenge': [
  scenario('Simulated: 1,000 visits produced 41 trial bookings after a rewrite. The conversion rate is:',
      ['41%', '2.4%', '0.41%', '4.1%'], 3,
      '41 ÷ 1,000 = 4.1%. Conversion rate is actions divided by visits.', C, 'medium'),
  ordering('Order a converting page\u2019s flow.',
      ['Hook naming reader, problem and outcome', 'Benefits in concrete terms',
       'Proof: results, reviews, demonstration', 'Handle the main objection',
       'One clear call to action'],
      'Attention first, then value, evidence and reassurance, ending in a single next step.', C, 'medium'),
  mcq('A first-time blog reader is most likely to accept which call to action?',
      ['"Call during office hours only"', '"Pay ₹49,999 now"', '"Download the free checklist"', '"Sign a 12-month contract"'],
      2, 'Match the ask to readiness: low-commitment value first for new readers.', C, 'medium'),
  scenario('Fictional page claims "India\u2019s No. 1 course" with no source. Best edit?',
      ['Make the claim bigger', 'Replace with a specific, provable claim such as batch size, outcomes data or price', 'Hide it in small print', 'Add more superlatives'],
      1, 'Unprovable superlatives weaken trust and may breach advertising rules; specificity persuades.', C, 'hard'),
  mcq('Why front-load key points in paragraphs?',
      ['It is a legal requirement', 'Long introductions convert better', 'Search engines read only first words', 'Mobile readers scan; the first line decides whether they continue'],
      3, 'Scannable structure respects how people actually read on phones.', C, 'easy'),
  mcq('Objection handling on a pricing page might include:',
      ['Explaining what is included, refund terms and who it is not for', 'Attacking competitors', 'Removing the call to action', 'Hiding the price'],
      0, 'Naming and answering honest objections reduces the risk readers feel before acting.', C, 'hard')],
},

(4, 'Repurposing and Distribution'): {
 'objectives': [
  'Turn one strong piece into several channel-appropriate formats',
  'Build a simple repurposing matrix for a small team',
  'Distribute content through owned, earned and paid channels sensibly',
  'Adapt — not copy-paste — content for each platform\u2019s behaviour'],
 'concept': (
  'Repurposing means extracting more value from work already done. One well-researched guide can become a short video series, a carousel, an email, a checklist download and several social posts. The point is not to paste identical text everywhere; each format must fit how people behave on that channel — a 40-second demonstration for short video, a scannable summary for email, a discussion question for a community.\n\n'
  'A repurposing matrix makes this routine: rows are source pieces, columns are output formats, and cells are ticked as versions are made. It shows at a glance which strong pieces have not yet been reused and stops the team creating from scratch every day.\n\n'
  'Distribution is the other half. Owned channels (website, email list, social profiles) are your base; earned attention (shares, mentions, guest posts) extends reach; paid promotion can amplify a piece that already performs. Publishing without distribution is printing a poster and leaving it in a drawer.'),
 'definitions': [
  ('Repurposing', 'Reworking one piece into other formats for other channels or audiences.'),
  ('Repurposing matrix', 'A grid of source pieces against output formats tracking what has been made.'),
  ('Owned channel', 'A channel you control, such as your website or email list.'),
  ('Earned media', 'Attention others give you: shares, mentions, reviews, guest features.')],
 'key_points': [
  'Start from your strongest pieces; repurposing weak content multiplies weakness.',
  'Adapt hook, length and format per channel — never identical copy-paste.',
  'A matrix prevents both forgotten assets and accidental duplication.',
  'Distribute deliberately: owned first, earned next, paid to amplify winners.',
  'Update and re-share evergreen pieces instead of only chasing new ones.'],
 'example': (
  'Simulated example: fictional "GreenNest Interiors" turned one 1,800-word guide on small-flat storage into 5 short videos, 3 carousels, 1 email and a printable checklist. Production took about 6 extra hours versus roughly 20 hours for separate pieces. In simulated results the checklist earned 212 email sign-ups in a month, and two videos passed 40,000 views, feeding enquiries the original guide alone had not produced.'),
 'mistakes': [
  'Posting the identical caption and image on every platform unchanged.',
  'Repurposing everything, including pieces that never performed.',
  'Publishing and never promoting — no email, no social, no internal links.',
  'Spending on paid promotion before the piece proves it can convert organically.'],
 'takeaways': [
  'One strong piece, many adapted formats.',
  'The matrix makes reuse systematic, not accidental.',
  'Distribution is half the job of content.'],
 'case_study': (
  'Fictional case study (simulated numbers): "Meera\u2019s Bakery", an invented Jaipur home bakery, filmed one detailed video on eggless cake troubleshooting. From it she cut four short clips, wrote a blog post with the full table of fixes, made a carousel of common mistakes and sent the checklist to her email list. Simulated orders mentioning the videos rose from 9 to 27 in the following month, and the blog post began ranking for troubleshooting searches. One afternoon of filming, planned with reuse in mind, outperformed a month of daily improvised posts.'),
 'practice': [
  mcq('Repurposing is best described as:',
      ['Copy-pasting identical posts everywhere', 'Adapting one strong piece into formats fit for other channels', 'Deleting old content', 'Buying the same ad twice'],
      1, 'Adaptation to channel behaviour is what makes reuse work.', C, 'easy'),
  matching('Match each source to a sensible repurposed format.',
      [('Long how-to guide', 'Printable checklist download'),
       ('Customer interview video', 'Short quote clips for social'),
       ('Data report', 'Carousel of the five key charts'),
       ('Webinar recording', 'Edited highlights plus a summary email')],
      'Each output extracts a different, channel-appropriate slice of the source.', C, 'medium'),
  scenario('A fictional coach\u2019s best article gets steady enquiries but was never shared on social or email. First move?',
      ['Only run ads to the homepage', 'Write 10 new articles', 'Repurpose and distribute the proven article across owned channels', 'Delete it and start again'],
      2, 'Proven content deserves distribution before new content is commissioned.', C, 'medium'),
  mcq('Which is an owned channel?',
      ['Your email list', 'A customer’s share', 'A paid ad slot', 'A newspaper mention'],
      0, 'You control the email list; mentions and shares are earned, ads are paid.', C, 'easy')],
 'challenge': [
  ordering('Order a sensible repurposing workflow.',
      ['Pick a proven source piece', 'List its extractable ideas and assets',
       'Adapt each output to its channel', 'Schedule distribution across owned channels',
       'Measure and note winners in the matrix'],
      'Start from strength, extract, adapt, distribute, then learn from results.', C, 'medium'),
  scenario('Simulated: repurposing took 6 hours and earned 212 sign-ups; a new piece takes 20 hours for similar reach. The lesson is:',
      ['Hours do not matter', 'Sign-ups are worthless', 'Never create new content', 'Reuse proven assets to lower cost per result, while still creating pillar pieces'],
      3, 'Repurposing improves efficiency; it complements, not replaces, original pillar work.', C, 'medium'),
  mcq('When is paid promotion of content most justified?',
      ['For every post, always', 'Before anyone has seen it', 'After it converts organically and you want more of the right audience', 'When the landing page is broken'],
      2, 'Paid spend amplifies proven value; it cannot fix a piece that does not convert.', C, 'hard'),
  mcq('A repurposing matrix mainly helps a team to:',
      ['Write faster headlines', 'See which sources and formats are unused or duplicated', 'Avoid all planning', 'Guarantee rankings'],
      1, 'The grid makes reuse visible and systematic across the team.', C, 'easy'),
  scenario('Fictional brand posts the same 300-word caption on a short-video platform and a professional network; both flop. Why?',
      ['Posting twice is penalised everywhere', 'The brand needs a new logo', 'Captions are banned', 'Format and hook were not adapted to how each audience behaves'],
      3, 'Channel fit matters: short video needs a visual hook; professional networks reward discussion.', C, 'medium'),
  mcq('Updating an evergreen guide yearly is valuable because:',
      ['Facts, prices and screenshots stay accurate and the piece keeps earning', 'Old URLs must change', 'Search engines delete old pages', 'Dates fool readers'],
      0, 'Maintenance protects the asset\u2019s usefulness and performance over time.', C, 'hard')],
},
}

TOPICS.update({
# ================= Module 5: Social Media Marketing =================
(5, 'Choosing Platforms'): {
 'objectives': [
  'Match platforms to audience behaviour, not personal preference',
  'Weigh format strengths, effort and business goal per platform',
  'Choose one or two primary platforms a small team can serve well',
  'Judge a platform by enquiries and sales, not follower counts'],
 'concept': (
  'Choosing platforms starts with the audience: where do your buyers already spend attention, and in what mood? A neighbourhood bakery\u2019s customers may discover it through short video and maps; a B2B software firm\u2019s buyers may respond to professional-network posts and search. The same business can need different platforms for discovery, trust-building and customer support.\n\n'
  'Each platform also has a native format and cost. Short video rewards frequent, visual, personality-led content. Image-led feeds suit products people browse. Professional networks suit expertise and hiring. Messaging channels suit repeat orders and service. A platform you cannot feed consistently is a liability: an abandoned profile signals a closed business.\n\n'
  'For most small teams, one primary platform done well plus one supporting channel beats five thin presences. Claim your name everywhere sensible, but invest where audience fit, format fit and measurable results overlap.'),
 'definitions': [
  ('Platform-audience fit', 'How well a platform\u2019s users and behaviour match your buyers.'),
  ('Native format', 'The content style a platform rewards, such as short vertical video.'),
  ('Primary platform', 'The channel receiving most effort because fit and results are strongest.'),
  ('Vanity metric', 'A flattering number, like followers, that may not predict revenue.')],
 'key_points': [
  'Start from where buyers are and what they do there, not what is trendy.',
  'Match format to product: visual, demonstrative, expert or conversational.',
  'One primary plus one support channel suits most small teams.',
  'Claim handles broadly; invest narrowly.',
  'Review quarterly using enquiries and sales per platform.'],
 'example': (
  'Simulated example: fictional "UrbanNest Furniture", a Bengaluru maker of ₹18,999 study desks, tested three platforms for a month with similar effort. Simulated results: short video brought 62 enquiries, an image feed 21, a professional network 3. Cost per enquiry was therefore far lower on video. The team made video primary, kept the image feed as a catalogue, and paused the professional network — a decision based on enquiries, not follower growth.'),
 'mistakes': [
  'Joining every platform and posting thinly on all of them.',
  'Choosing by personal taste instead of buyer behaviour.',
  'Judging success by followers while enquiries stay flat.',
  'Leaving abandoned profiles with old prices and phone numbers.'],
 'takeaways': [
  'Audience fit + format fit + capacity = platform choice.',
  'Narrow and consistent beats broad and abandoned.',
  'Measure enquiries and sales per platform.'],
 'case_study': (
  'Fictional case study (simulated numbers): "LegalEase Docs", an invented service helping small firms with contracts, posted daily on a short-video app because it was popular, earning views but no clients. Interviews showed owners researched such services on a professional network and search. The team shifted effort there: two practical posts weekly, one monthly webinar, and kept video only for repurposed clips. Simulated qualified enquiries rose from 2 to 17 a month within a quarter. The content barely changed; the room it was spoken in finally contained buyers, and enquiry quality was reviewed monthly before adding any new platform.'),
 'practice': [
  mcq('The first question in choosing a platform is:',
      ['Which app is newest?', 'Where do our buyers spend attention, and doing what?', 'Where do competitors have most followers?', 'Which logo looks best?'],
      1, 'Audience behaviour drives fit; novelty and competitor vanity metrics do not.', S, 'easy'),
  matching('Match each business to a likely primary platform type.',
      [('Bakery with visual products', 'Short video and image feed'),
       ('B2B accounting software', 'Professional network and search'),
       ('Repeat-order grocery service', 'Messaging channel plus social support'),
       ('Local repair service', 'Maps/local listings plus short demos')],
      'Format and buying behaviour differ by business; fit follows the customer.', S, 'medium'),
  scenario('A fictional two-person team posts weekly on five platforms, all poorly. Best fix?',
      ['Stop measuring', 'Add a sixth platform', 'Focus on one primary and one support channel, done consistently', 'Post the same thing hourly'],
      2, 'Capacity is a real constraint; depth on fitted platforms beats thin spread.', S, 'medium'),
  mcq('Which metric best justifies keeping a platform?',
      ['Qualified enquiries and sales attributed to it', 'Likes from other marketers', 'Posting streak length', 'Follower count'],
      0, 'Business outcomes, not applause, justify continued effort.', S, 'easy')],
 'challenge': [
  scenario('Simulated: 62 enquiries came from video, 21 from images, 3 from a professional network, for similar effort. The sound conclusion is:',
      ['Followers must be highest on video', 'Enquiries do not matter', 'The professional network needs more effort', 'Make video primary and reallocate effort by enquiry yield'],
      3, 'Equal effort with unequal qualified results argues for reallocating toward yield.', S, 'medium'),
  ordering('Order platform selection sensibly.',
      ['Profile the buyer and their habits', 'Shortlist platforms by audience and format fit',
       'Check team capacity to feed each one', 'Test with consistent content for a set period',
       'Keep, support or pause based on enquiries'],
      'Audience first, then fit, capacity, a fair test, and an evidence-based decision.', S, 'medium'),
  mcq('Why claim your business name on platforms you do not actively use?',
      ['Platforms require it', 'To post spam later', 'To prevent impersonation and keep future options open', 'It boosts rankings automatically'],
      2, 'Claiming handles protects the brand cheaply without committing to full activity.', S, 'easy'),
  scenario('Fictional luxury watch seller gets huge teen viewership but no buyers. The core problem is:',
      ['Video is useless', 'Audience fit: attention from non-buyers does not equal demand', 'The watches are too good', 'Posting time only'],
      1, 'Reach without buyer fit is vanity; targeting and platform choice must change.', S, 'hard'),
  mcq('An abandoned profile with old prices mainly risks:',
      ['Higher rankings', 'Free advertising', 'Nothing', 'Lost trust and wrong enquiries when customers find it'],
      3, 'Stale profiles mislead customers and signal a closed or careless business.', S, 'medium'),
  mcq('A fair platform test requires:',
      ['Consistent, format-appropriate content over a defined period with tracked enquiries', 'Buying followers first', 'Identical copy on every platform', 'One post each'],
      0, 'Only comparable, adapted effort over time yields a trustworthy comparison.', S, 'hard')],
},

(5, 'Content Pillars'): {
 'objectives': [
  'Define three to five content pillars tied to audience needs and offers',
  'Apply a sensible ratio of value, proof, community and promotional posts',
  'Turn each pillar into repeatable post ideas without repeating yourself',
  'Audit a feed against pillars to spot imbalance'],
 'concept': (
  'Content pillars are the three to five recurring themes a brand posts about. They sit between strategy and daily ideas: narrow enough that followers know what to expect, broad enough to generate months of posts. A fitness studio might use training tips, member stories, nutrition basics and studio life; each pillar serves the audience while quietly supporting membership sales.\n\n'
  'Pillars need a ratio. A common starting mix is mostly value and community content, a smaller share of proof such as results and reviews, and a minority of direct promotion — for example, roughly 50% value, 20% community, 20% proof and 10% offers, adjusted by results. Feeds that only sell train followers to ignore them; feeds that never sell waste the trust they build.\n\n'
  'Each pillar should spawn repeatable formats: a weekly myth-versus-fact, a monthly customer story, a regular behind-the-scenes. Formats make planning fast and give followers rituals to return for.'),
 'definitions': [
  ('Content pillar', 'A recurring theme that organises a brand\u2019s social content.'),
  ('Pillar ratio', 'The planned proportion of value, community, proof and promotional posts.'),
  ('Repeatable format', 'A recognisable recurring post type within a pillar.'),
  ('Feed audit', 'Reviewing recent posts against pillars and ratio to find imbalance.')],
 'key_points': [
  'Three to five pillars: memorable, but enough variety.',
  'Each pillar must serve the audience and connect to an offer.',
  'Start near 50% value, 20% community, 20% proof, 10% promotion; then adjust.',
  'Repeatable formats turn pillars into a fast weekly plan.',
  'Audit monthly; drift toward only-selling is the common failure.'],
 'example': (
  'Simulated example: fictional "PawCare Grooming" plans 20 posts a month: 10 value tips, 4 community posts, 4 proof posts (before/after, reviews) and 2 offers. That is 50/20/20/10. In simulated results, saves and shares came mostly from tips, while the 2 offer posts produced 11 bookings at ₹999 — ₹10,989 — because the value posts had built the audience that trusted the offer.'),
 'mistakes': [
  'Ten pillars, so the feed stands for nothing in particular.',
  'Every post a discount offer; followers learn to wait or unfollow.',
  'Pillars about the company\u2019s departments, not audience needs.',
  'No repeatable formats, so planning restarts from zero weekly.'],
 'takeaways': [
  'Pillars make a feed recognisable and plannable.',
  'Value earns attention; proof and offers convert it.',
  'Ratios are starting points — results set the final mix.'],
 'case_study': (
  'Fictional case study (simulated numbers): "CraftKart", an invented online store for art supplies, posted random product photos and sale banners; engagement was near zero. The team defined four pillars — technique tutorials, artist spotlights, materials explained, and offers — at roughly 50/20/20/10 across 20 monthly posts. Tutorials were saved and shared, spotlights brought community comments, and offer posts finally converted, with simulated monthly orders from social rising from 18 to 57 in a quarter. The products had not changed; the feed finally gave people reasons to stay between purchases, and the ratio was reviewed each month against actual orders.'),
 'practice': [
  mcq('How many content pillars suit most small brands?',
      ['One', 'Three to five', 'Fifteen', 'As many as products'],
      1, 'Three to five themes are memorable yet varied enough for months of content.', S, 'easy'),
  matching('Match each post to its pillar type.',
      [('How to store spices so they stay fresh', 'Value / education'),
       ('Customer\u2019s kitchen makeover story', 'Proof'),
       ('Poll: which flavour should return?', 'Community'),
       ('Weekend offer: 20% off thalis', 'Promotion')],
      'Classifying posts by type makes the ratio visible and auditable.', S, 'easy'),
  scenario('A fictional feed is 18 offers out of 20 posts and engagement is falling. The diagnosis is:',
      ['Posting is too consistent', 'Too much value content', 'Promotional imbalance; followers are being sold to constantly', 'Pillars are too clear'],
      2, 'Offer-heavy feeds train audiences to ignore or leave; rebalance toward value and proof.', S, 'medium'),
  mcq('A good pillar must connect to:',
      ['An audience need and, ultimately, an offer', 'Whatever is trending', 'The founder’s hobbies only', 'Only internal departments'],
      0, 'Pillars serve the audience while supporting what the business sells.', S, 'medium')],
 'challenge': [
  scenario('Simulated plan: 20 posts with 10 value, 4 community, 4 proof, 2 offers. The promotional share is:',
      ['20%', '50%', '2%', '10%'], 3,
      '2 ÷ 20 = 10%. Ratios keep promotion a minority of the feed.', S, 'medium'),
  ordering('Order building a pillar system.',
      ['List audience questions and needs', 'Group them into three to five themes',
       'Set a starting ratio across post types', 'Create repeatable formats per pillar',
       'Audit the feed monthly and rebalance'],
      'Needs become themes, themes get proportions and formats, and audits keep balance.', S, 'medium'),
  mcq('Repeatable formats mainly help by:',
      ['Avoiding all creativity', 'Guaranteeing virality', 'Making planning fast and giving followers recognisable rituals', 'Replacing pillars'],
      2, 'Formats are reusable containers; the ideas inside still vary.', S, 'easy'),
  scenario('Fictional brand\u2019s value posts get saves but offers never convert. A likely missing pillar is:',
      ['More memes', 'Proof — results, reviews and demonstrations that build buying confidence', 'Company history', 'Holiday greetings'],
      1, 'Attention without proof rarely converts; evidence bridges interest and purchase.', S, 'hard'),
  mcq('Which pillar set fits a dental clinic best?',
      ['Only discount posts', 'Staff birthdays only', 'Celebrity news, sports, weather, offers', 'Oral-health tips, patient stories, treatment explainers, clinic life and offers'],
      3, 'The set serves patient needs, builds proof and still leaves room for offers.', S, 'medium'),
  mcq('When should the starting ratio change?',
      ['When results show a type consistently earns or wastes its share', 'Every day randomly', 'Only when followers demand it', 'Never'],
      0, 'Ratios are hypotheses; enquiry and engagement data should tune them.', S, 'hard')],
},

(5, 'Reels and Short Video'): {
 'objectives': [
  'Open a short video with a hook that earns the next three seconds',
  'Structure for retention: promise, payoff pacing, loop or rewatch value',
  'Use captions, on-screen text and sound choices for silent viewers',
  'Judge videos by watch time, saves, shares and enquiries — not views alone'],
 'concept': (
  'Short video is won or lost in the first seconds. The hook — spoken, visual or on-screen text — must name a problem, result or curiosity gap immediately: "Your dosa batter is sour because of this" beats a logo animation. Viewers decide instantly, and platforms notice whether they stay.\n\n'
  'Retention is structure. Promise one clear payoff, deliver value in quick beats, cut pauses, and put the best moment early rather than saving everything for the end. A satisfying ending that loops back to the start, or a checklist worth saving, earns rewatches and saves — signals that the video was useful, not merely seen.\n\n'
  'Most viewing starts muted, so captions and bold on-screen text are not decoration; they carry the message. Keep one idea per video, film vertically with the subject large in frame, use trending audio only when it fits, and end with a single next step: save this, comment your city, or book via the profile link.'),
 'definitions': [
  ('Hook', 'The opening seconds that give a viewer a reason to keep watching.'),
  ('Retention', 'How much of a video viewers actually watch before leaving.'),
  ('Captions', 'On-screen text of speech, essential for muted viewing.'),
  ('Save/share signal', 'Viewers keeping or forwarding a video, indicating real usefulness.')],
 'key_points': [
  'Hook in the first 2–3 seconds: problem, result or curiosity, no logo intro.',
  'One idea per video; quick beats, no dead air.',
  'Captions and on-screen text carry the message for muted viewers.',
  'Design for saves and shares: checklists, fixes, before/after.',
  'End with one next step, not three.'],
 'example': (
  'Simulated example: fictional "ShineCar Detailing" posted two videos. Video A opened with its logo and reached 2,100 views with 18% average watch-through. Video B opened "3 scratches you can fix at home — and 1 you cannot", captioned throughout; simulated results were 38,000 views, 61% watch-through, 1,240 saves and 27 booking enquiries at ₹1,499 average ticket. The hook and captions, not production cost, drove the difference.'),
 'mistakes': [
  'Starting with a logo, greeting or long introduction.',
  'No captions, so muted viewers understand nothing.',
  'Cramming five ideas into 40 seconds.',
  'Chasing trends that have nothing to do with the business.'],
 'takeaways': [
  'Hook fast, one idea, payoff paced for retention.',
  'Captions are the message for most viewers.',
  'Saves, shares and enquiries outrank raw views.'],
 'case_study': (
  'Fictional case study (simulated numbers): "Ananya Dance Academy", an invented Indore studio, posted full recital recordings that few finished. The teacher switched to 30-second videos: a hook naming one mistake ("Your turn wobbles because of your spot"), a quick demonstration, captions, and a save-worthy practice drill. Simulated average watch-through rose from 15% to 58%, saves grew tenfold, and trial-class enquiries attributed to video rose from 4 to 23 a month. Short, specific teaching outperformed long showcases because it respected how people actually watch, and parents could judge the teaching quality within seconds.'),
 'practice': [
  mcq('Which opening is the strongest hook for a plumber\u2019s video?',
      ['"Welcome to our company, established 2009"', '"This ₹50 washer stops most tap leaks"', 'A 5-second logo animation', '"Please watch till the end"'],
      1, 'It names a problem, a cheap fix and a reason to stay — immediately.', S, 'easy'),
  matching('Match each element to its job.',
      [('Hook', 'Earns the first seconds of attention'),
       ('Captions', 'Carry the message for muted viewers'),
       ('Checklist ending', 'Earns saves and rewatches'),
       ('Single call to action', 'Tells viewers the one next step')],
      'Each element has a distinct retention or conversion job.', S, 'easy'),
  scenario('A fictional video has 50,000 views but 9% watch-through and no enquiries. The likely issue is:',
      ['Views are too high', 'Too many captions', 'A misleading or weak hook and slow payoff; viewers leave', 'The video is too useful'],
      2, 'Views without retention mean the opening promised what the video did not quickly deliver.', S, 'medium'),
  mcq('Why are captions essential?',
      ['Most viewing starts muted; text carries the message', 'Captions improve camera quality', 'They replace the hook', 'Platforms ban uncaptioned video'],
      0, 'Muted autoplay is the default; captions keep the message intelligible.', S, 'easy')],
 'challenge': [
  ordering('Order a retention-friendly short video.',
      ['Hook naming problem or result', 'Quick demonstration or value beats',
       'Payoff or before/after reveal', 'Save-worthy summary or checklist',
       'One call to action'],
      'Promise, deliver in beats, reveal, summarise for saves, then ask once.', S, 'medium'),
  scenario('Simulated: Video B got 38,000 views and 27 enquiries. Enquiries per 1,000 views are about:',
      ['7.1', '27', '0.07', '0.71'], 3,
      '27 ÷ 38 ≈ 0.71 enquiries per 1,000 views — a fairer comparison than raw views.', S, 'hard'),
  mcq('A loop ending helps mainly by:',
      ['Making captions unnecessary', 'Confusing viewers', 'Encouraging rewatches, which signal value to the platform', 'Hiding the call to action'],
      2, 'Seamless loops raise watch time honestly when the content rewards rewatching.', S, 'medium'),
  scenario('Fictional brand copies a dance trend unrelated to its product; views spike, followers and sales do not. Lesson:',
      ['Trends always work', 'Borrowed attention without audience or offer fit rarely converts', 'Post more trends', 'Delete the account'],
      1, 'Trend formats must be bent toward your buyer and product to be worth making.', S, 'medium'),
  mcq('Which metric set best judges a business short video?',
      ['Likes from friends', 'Video length', 'Views only', 'Watch-through, saves, shares and enquiries'],
      3, 'Retention and action metrics show usefulness and business value.', S, 'easy'),
  mcq('Putting the best moment early rather than only at the end:',
      ['Rewards staying and proves the hook’s promise quickly', 'Is against platform rules', 'Removes the need for captions', 'Spoils every video'],
      0, 'Early payoff builds trust that the rest is worth watching.', S, 'hard')],
},

(5, 'Engagement and Community'): {
 'objectives': [
  'Reply to comments and messages in ways that build trust and sales',
  'Handle criticism, complaints and trolling with a moderation policy',
  'Turn followers into a community with rituals and recognition',
  'Measure engagement quality, not just comment counts'],
 'concept': (
  'Engagement is conversation with commercial consequences. Fast, helpful replies to comments and messages answer buying questions in public, where silent readers also learn. A reply that adds information — price, timings, how to book — outperforms a bare emoji, and asking a follow-up question keeps the thread, and the relationship, alive.\n\n'
  'Community is engagement with memory: recurring rituals such as a weekly question, recognising regulars, featuring customer photos with permission, and remembering what people asked last time. People return to places where they are known, and communities defend brands they feel part of.\n\n'
  'Moderation protects that space. Publish simple rules, hide or remove abuse and spam, never argue with trolls, and move genuine complaints to a private channel quickly while acknowledging them publicly. A calm, fair response to criticism often persuades onlookers more than praise does.'),
 'definitions': [
  ('Engagement', 'Meaningful interaction: comments, shares, saves, messages and replies.'),
  ('Community', 'An audience with shared identity, rituals and mutual recognition.'),
  ('Moderation', 'Applying published rules to keep discussion safe and useful.'),
  ('Social listening', 'Monitoring mentions and conversations to learn and respond.')],
 'key_points': [
  'Reply fast and helpfully; public answers sell to silent readers too.',
  'Ask follow-up questions instead of closing conversations.',
  'Rituals and recognition turn followers into community.',
  'Moderate by published rules: remove abuse, never feed trolls.',
  'Acknowledge complaints publicly, resolve them privately.'],
 'example': (
  'Simulated example: fictional "BookNest Café" began replying to every comment within an hour during opening times, answering price and seating questions and asking one follow-up. In simulated results over two months, comment volume rose 3×, profile visits doubled, and weekend table bookings mentioning social rose from 11 to 29. The content calendar barely changed; the conversation around it did the work.'),
 'mistakes': [
  'Ignoring comments and messages for days.',
  'Deleting every critical comment, which looks like hiding faults.',
  'Arguing publicly with trolls or unhappy customers.',
  'Running engagement-bait ("tag 10 friends") that attracts non-buyers.'],
 'takeaways': [
  'Helpful speed turns comments into customers.',
  'Rituals and recognition build community.',
  'Calm moderation protects trust, especially under criticism.'],
 'case_study': (
  'Fictional case study (simulated numbers): "TrailTots", an invented kids\u2019 outdoor-gear shop, faced a public complaint about a delayed delivery. Instead of deleting it, the owner replied within 30 minutes, apologised, explained the courier issue and moved details to messages; the replacement arrived in two days and the customer updated the thread positively. Simulated follow-on enquiries that week were the highest of the quarter. Onlookers later cited the response as why they ordered. Handled well, a complaint became the most persuasive post on the page, and delivery-status updates were added to prevent a repeat.'),
 'practice': [
  mcq('A comment asks your price. The best reply is:',
      ['Ignore it; prices are secret', 'Answer the price helpfully and ask a relevant follow-up', 'Reply with only an emoji', 'Delete the comment'],
      1, 'Public, helpful answers serve the asker and every silent reader with the same question.', S, 'easy'),
  matching('Match each situation to the right response.',
      [('Genuine complaint', 'Acknowledge publicly, resolve privately'),
       ('Abusive spam', 'Remove under published rules'),
       ('Happy customer photo', 'Thank them and ask permission to feature it'),
       ('Repeated product question', 'Answer, then pin or save it as a highlight/FAQ')],
      'Each situation has a proportionate, trust-building response.', S, 'medium'),
  scenario('A fictional brand deletes all critical comments. The likely effect is:',
      ['Better moderation', 'Higher trust', 'Onlookers suspect hidden faults and trust falls', 'More sales'],
      2, 'Removing fair criticism looks like concealment; calm responses persuade onlookers.', S, 'medium'),
  mcq('Which activity builds community rather than just engagement?',
      ['A weekly ritual where regulars are recognised by name', 'Buying comments', 'Posting and logging off', 'Engagement bait'],
      0, 'Rituals and recognition create belonging and return visits.', S, 'easy')],
 'challenge': [
  ordering('Order handling a public complaint well.',
      ['Acknowledge and apologise publicly, fast', 'Move personal details to a private channel',
       'Fix the underlying problem', 'Follow up and invite the customer to update the thread',
       'Log the cause so it does not repeat'],
      'Public acknowledgement, private resolution, real fix, follow-up and learning.', S, 'medium'),
  scenario('Simulated: bookings mentioning social rose from 11 to 29 after reply habits changed. The increase is:',
      ['18 bookings, 18% up', '29 bookings, 11% up', 'No increase', '18 bookings, about 164% up'],
      3, '29 − 11 = 18; 18 ÷ 11 ≈ 164%. Always state both the absolute and percentage change.', S, 'hard'),
  mcq('Why avoid engagement bait such as "tag 10 friends to win"?',
      ['It improves targeting', 'It is always illegal', 'It attracts prize-hunters, not buyers, and can breach platform rules', 'Comments are bad'],
      2, 'Bait inflates counts with the wrong audience and may violate platform policies.', S, 'medium'),
  scenario('A troll posts insults repeatedly. Best practice is:',
      ['Insult them back', 'Apply published rules: hide/remove, restrict if needed, do not argue', 'Delete the whole page', 'Offer them a discount publicly'],
      1, 'Moderation by rule, without public argument, protects the community.', S, 'medium'),
  mcq('Engagement quality is best judged by:',
      ['Follower growth alone', 'Posting frequency', 'Raw comment count', 'Questions answered, saves/shares, repeat commenters and enquiries'],
      3, 'Quality signals show real interest from potential buyers.', S, 'easy'),
  mcq('Featuring customer content requires:',
      ['The customer’s permission and credit', 'Paying the platform', 'Deleting the original', 'Nothing; it is public'],
      0, 'Permission and credit are ethical basics and keep customers willing to share.', S, 'hard')],
},
})

TOPICS.update({
# ================= Module 6: Google Ads & Paid Search =================
(6, 'How Google Ads Works'): {
 'objectives': [
  'Explain the ad auction in plain language, without jargon',
  'Describe Ad Rank and Quality Score and what influences them',
  'Distinguish impressions, clicks, CTR, CPC and conversions',
  'Explain why the highest bidder does not always win or pay most'],
 'concept': (
  'Google Ads shows ads when people search, and every search triggers a fast auction among advertisers whose keywords match. You do not simply buy the top spot. Google combines your bid with the quality and relevance of your ad and landing page into an Ad Rank, and Ad Rank decides position. A relevant advertiser can outrank a richer but sloppier rival, and often pays less per click for the same position.\n\n'
  'Quality Score is Google\u2019s diagnostic of that relevance: expected click-through rate, ad relevance to the search, and landing-page experience. It is a guide, not a target to chase directly — improving the match between search, ad and page is what actually helps.\n\n'
  'You generally pay when someone clicks, not when the ad is merely shown. That makes the chain — impressions, clicks, click-through rate, cost per click, conversions — the basic language for judging whether search advertising is working.'),
 'definitions': [
  ('Ad auction', 'The per-search competition deciding which ads show and in what order.'),
  ('Ad Rank', 'The score, from bid and quality signals, that determines ad position.'),
  ('Quality Score', 'A 1–10 diagnostic of expected CTR, ad relevance and landing-page experience.'),
  ('CPC (cost per click)', 'What you actually pay when someone clicks your ad.')],
 'key_points': [
  'Position comes from Ad Rank: bid plus quality and relevance, not bid alone.',
  'Better relevance can mean higher position at a lower CPC.',
  'Quality Score diagnoses relevance; fix search–ad–page match, not the number.',
  'You pay per click in search ads, not per impression.',
  'Impressions → clicks (CTR) → conversions is the core measurement chain.'],
 'example': (
  'Simulated example: fictional "CitySmile Dental" bids ₹80 for "dentist near me" with a tightly matched ad and page; a rival bids ₹120 with a generic ad. In this simulation CitySmile ranks above and pays ₹64 per click, while the rival pays more for a lower slot. At ₹20,000 over 30 days (about ₹667/day), roughly 10 such clicks a day is the affordable pace, which is why daily caps matter.'),
 'mistakes': [
  'Assuming the highest bid always wins the top position.',
  'Sending every ad to the homepage instead of a matched landing page.',
  'Judging ads by impressions while ignoring clicks and conversions.',
  'Chasing Quality Score as a vanity number instead of fixing relevance.'],
 'takeaways': [
  'Auction = bid × quality, decided fresh at every search.',
  'Relevance is a discount: better match, better position, lower CPC.',
  'Pay per click; judge by conversions.'],
 'case_study': (
  'Fictional case study (simulated numbers): "RapidRepair AC Services", an invented Hyderabad firm, bid aggressively on broad terms with one generic ad pointing to its homepage. Clicks cost about ₹95 each and few became calls. The team split campaigns by service, wrote ads naming each service and area, and built matched landing pages with call buttons. Simulated average CPC fell to ₹61 while call rate per click doubled. They had not outbid anyone; they had become more relevant, and the auction rewarded it with cheaper, better traffic that converted into booked jobs at a sustainable cost.'),
 'practice': [
  mcq('In Google Ads search, ad position is mainly decided by:',
      ['Who bid the most money, always', 'Ad Rank: bid combined with quality and relevance signals', 'Who registered first', 'Alphabetical order'],
      1, 'Ad Rank blends bid with relevance, so quality can beat raw spending.', G, 'easy'),
  matching('Match each term to its meaning.',
      [('Impression', 'Your ad was shown once'),
       ('Click', 'Someone tapped or clicked your ad'),
       ('CTR', 'Clicks divided by impressions'),
       ('Conversion', 'A valued action, such as a purchase or enquiry')],
      'These four terms describe the funnel from showing to selling.', G, 'easy'),
  scenario('Fictional advertiser A bids ₹80 with a highly relevant ad; B bids ₹120 with a generic ad. A ranks higher. Why?',
      ['Bids do not matter at all', 'A registered earlier', 'A’s quality signals raised its Ad Rank above B’s despite the lower bid', 'Google favours small businesses'],
      2, 'Relevance can outweigh a higher bid in Ad Rank — that is the auction\u2019s design.', G, 'medium'),
  mcq('Quality Score is best used as:',
      ['A diagnostic pointing at CTR, ad relevance and landing-page experience', 'A guarantee of sales', 'A replacement for conversion tracking', 'A grade to chase for its own sake'],
      0, 'Fix the underlying relevance the score diagnoses; do not optimise the number itself.', G, 'medium')],
 'challenge': [
  scenario('Simulated: 2,000 impressions produced 90 clicks. The CTR is:',
      ['45%', '22.2%', '0.45%', '4.5%'], 3,
      '90 ÷ 2,000 = 4.5%. CTR is clicks divided by impressions.', G, 'medium'),
  ordering('Order what happens at a search.',
      ['User types a query', 'Matching advertisers enter the auction',
       'Ad Rank orders the ads', 'User clicks an ad and the advertiser pays CPC',
       'A conversion is recorded if the user acts'],
      'Query, auction, ranking, paid click, then measurable outcome.', G, 'medium'),
  scenario('Budget is ₹20,000 over 30 days and average CPC is ₹64. Roughly how many clicks can the budget buy in total?',
      ['Unlimited', 'About 31', 'About 312', 'About 3,125'], 2,
      '₹20,000 ÷ ₹64 ≈ 312 clicks. Budget divided by CPC estimates affordable traffic.', G, 'hard'),
  mcq('Which change most directly improves landing-page experience?',
      ['More pop-ups', 'A fast page whose headline matches the ad and search, with a clear next step', 'A longer homepage', 'Hiding prices and contact details'],
      1, 'Match, speed and clarity are what landing-page experience rewards.', G, 'medium'),
  mcq('You generally pay for search ads when:',
      ['A competitor bids', 'The month ends', 'The ad is shown', 'Someone clicks the ad'],
      3, 'Search ads are pay-per-click; impressions alone do not charge you.', G, 'easy'),
  mcq('A high CTR with almost no conversions most likely signals:',
      ['The ad attracts clicks the landing page or offer fails to convert', 'Quality Score is broken', 'Budget is too large', 'Perfect targeting'],
      0, 'Clicks without actions point to a page, price or intent mismatch after the click.', G, 'hard')],
},

(6, 'Keywords and Match Types'): {
 'objectives': [
  'Choose keywords by buyer intent, not just search volume',
  'Use exact, phrase and broad match deliberately, knowing their reach',
  'Build negative keyword lists to stop wasteful clicks',
  'Organise keywords into tightly themed ad groups'],
 'concept': (
  'Keywords are the searches you volunteer to pay for, so intent matters more than volume. "Running shoes" is research; "buy running shoes size 9 online" is a wallet opening. Grouping keywords by theme — one product, one intent per ad group — lets the ad and landing page match each search closely, which the auction rewards.\n\n'
  'Match types control how far Google may stretch your keyword. Exact match is the tightest, covering the same meaning. Phrase match keeps the meaning with words around it. Broad match is the widest, using signals to find related searches; it can discover new converting queries but can also spend on irrelevant ones, so it demands strong conversion tracking and watchful negatives.\n\n'
  'Negative keywords are the brakes: terms that block your ad, such as "free", "jobs" or "DIY" when you sell a paid service. Reviewing the actual search terms report and adding negatives is routine hygiene that protects every rupee.'),
 'definitions': [
  ('Exact match', 'Tightest match type: ads show for searches with the same meaning as the keyword.'),
  ('Phrase match', 'Ads show for searches including the keyword\u2019s meaning, with words before or after.'),
  ('Broad match', 'Widest match type: related searches based on intent signals, needing close supervision.'),
  ('Negative keyword', 'A term that prevents your ad showing for searches containing it.')],
 'key_points': [
  'Buy intent: transactional searches usually convert better than vague ones.',
  'Exact = control, phrase = balance, broad = discovery with supervision.',
  'One theme per ad group keeps ads and pages tightly matched.',
  'Negative lists stop paying for free-seekers, job-hunters and DIY traffic.',
  'Mine the search terms report weekly; promote winners, block waste.'],
 'example': (
  'Simulated example: fictional "SoleMate Shoes" sells trainers at ₹1,499. It starts with exact and phrase keywords like "buy running shoes online" and negatives: free, second hand, jobs, repair. On a simulated ₹20,000 monthly budget, clicks average ₹25, giving about 800 clicks; at a 5% conversion rate that is 40 orders, ₹59,960 revenue and a CPA of ₹500. Broad match is tested later, in a separate campaign, only after conversion tracking proves itself.'),
 'mistakes': [
  'Starting with broad match and no negatives, then blaming the platform for waste.',
  'One giant ad group mixing shoes, sandals and socks with one generic ad.',
  'Choosing keywords by volume while ignoring buying intent.',
  'Never reading the search terms report.'],
 'takeaways': [
  'Match type is a risk dial: exact for control, broad for supervised discovery.',
  'Negatives protect the budget as surely as keywords spend it.',
  'Tight themes make relevant ads possible.'],
 'case_study': (
  'Fictional case study (simulated numbers): "ProPlumb Services", an invented Mumbai plumbing firm, ran broad match on "plumber" and paid for clicks from people seeking jobs, training courses and free advice. A search-terms review added 60 negatives — jobs, salary, course, DIY, free — and split keywords into emergency, bathroom and kitchen ad groups with matched ads. Simulated wasted clicks fell by about 40%, and cost per booked job dropped from ₹1,150 to ₹690 on the same budget. The keywords did not change much; the brakes and structure did, and a weekly search-terms review kept new waste from creeping back.'),
 'practice': [
  mcq('Which keyword shows the strongest buying intent?',
      ['"history of running shoes"', '"buy running shoes size 9 online"', '"shoe pictures"', '"shoes"'],
      1, 'Transactional wording signals readiness to purchase, unlike research or image searches.', G, 'easy'),
  matching('Match each match type to its behaviour.',
      [('Exact match', 'Same meaning as the keyword; tightest control'),
       ('Phrase match', 'Keyword meaning with words around it'),
       ('Broad match', 'Related searches by intent; widest reach'),
       ('Negative keyword', 'Blocks ads for searches containing the term')],
      'Match types form a control-to-discovery spectrum; negatives are the brakes.', G, 'easy'),
  scenario('A fictional paid course keeps getting clicks from "free course download" searches. The fix is:',
      ['Pause conversion tracking', 'Raise bids', 'Add "free" and "download" as negative keywords', 'Switch everything to broad match'],
      2, 'Negative keywords stop paying for traffic that will not buy.', G, 'medium'),
  mcq('Why keep one theme per ad group?',
      ['Ads and landing pages can match each search closely, improving relevance', 'Google charges less for tidiness', 'It removes the need for negatives', 'It looks tidy'],
      0, 'Tight themes enable specific ads, which the auction and users reward.', G, 'medium')],
 'challenge': [
  scenario('Simulated: ₹20,000 budget, ₹25 average CPC, 5% conversion rate, ₹1,499 average order. Expected orders and CPA are:',
      ['80 orders, CPA ₹250', '40 orders, CPA ₹25', '20 orders, CPA ₹1,000', '40 orders, CPA ₹500'], 3, '₹20,000 ÷ ₹25 = 800 clicks; 5% = 40 orders; ₹20,000 ÷ 40 = ₹500 CPA.', G, 'hard'),
  ordering('Order a safe keyword launch.',
      ['Research intent-led keywords by theme', 'Build tight ad groups with matched ads',
       'Add starter negative lists', 'Launch exact/phrase and read search terms',
       'Test broad separately once tracking is proven'],
      'Structure and brakes first; wider match only with evidence and supervision.', G, 'medium'),
  mcq('Broad match is safest when:',
      ['Nobody will check search terms', 'There is no conversion tracking', 'Conversion tracking works, budget is capped and negatives are reviewed often', 'The landing page is unfinished'],
      2, 'Broad match needs measurement and supervision to separate discovery from waste.', G, 'hard'),
  scenario('Search terms show "running shoes for marathon training plan" converting well but no keyword covers it. You should:',
      ['Ignore it', 'Add it as an exact keyword in a relevant ad group with a matched ad', 'Add it as a negative', 'Raise all bids'],
      1, 'Promoting proven search terms into controlled keywords is core account hygiene.', G, 'medium'),
  mcq('Which negative list suits a premium paid service?',
      ['best, top, review', 'online, order, book', 'buy, price, near me', 'free, jobs, salary, DIY, cheap download'],
      3, 'Block non-buyer intent while keeping transactional terms eligible.', G, 'easy'),
  mcq('Two keywords with equal volume: "AC repair" vs "how AC works". For a repair firm, prefer:',
      ['"AC repair" — service intent closer to booking', 'Neither; volume is all that matters', 'Both in one ad group with one ad', '"How AC works" — more educational'],
      0, 'Intent proximity to the transaction usually beats raw volume.', G, 'medium')],
},

(6, 'Writing Search Ads'): {
 'objectives': [
  'Write responsive search ad headlines that match intent and differentiate',
  'Write descriptions with benefits, proof and a clear call to action',
  'Use assets (extensions) to add sitelinks, callouts and structured information',
  'Keep ad, keyword and landing page telling the same story'],
 'concept': (
  'A responsive search ad (RSA) is a set of headlines and descriptions that Google combines to fit each search. Your job is to supply strong, varied ingredients: headlines that mirror the searcher\u2019s words, state the offer and price where helpful, name a differentiator, and include a call to action. Because combinations are assembled automatically, every headline must make sense beside any other — avoid fragments that only work in one order.\n\n'
  'Descriptions carry the supporting argument: benefit, proof and next step in plain language. "Same-day AC repair in Andheri. 90-day service warranty. Book a technician today." beats adjective soup. Specifics — areas served, prices from, ratings you can substantiate — earn the click from the right person and repel the wrong one, which is also valuable.\n\n'
  'Assets extend the ad: sitelinks to key pages, callouts for trust points, structured snippets for services, call assets for phone-led businesses. They add information and space without extra click cost, and they work best when the landing page keeps every promise the ad made.'),
 'definitions': [
  ('Responsive search ad (RSA)', 'An ad built from multiple headlines/descriptions Google combines per search.'),
  ('Headline', 'The prominent text lines of the ad; RSAs accept many, shown in combination.'),
  ('Asset (extension)', 'Extra ad elements such as sitelinks, callouts or a call button.'),
  ('Ad strength', 'Google\u2019s feedback on RSA variety and relevance; a guide, not a guarantee.')],
 'key_points': [
  'Headlines: mirror intent, state offer/differentiator, include a call to action.',
  'Every RSA headline must work in any combination.',
  'Descriptions: benefit + proof + next step, with honest specifics.',
  'Assets add sitelinks, callouts and calls at no extra click cost.',
  'Ad promises must match the landing page exactly.'],
 'example': (
  'Simulated example: fictional "SoleMate Shoes" writes an RSA for "buy running shoes online": headlines include "Running Shoes from ₹1,499", "Free Size Exchange", "Ships in 24 Hours", "4.6★ from 2,300 Reviews" (simulated) and "Order Online Today". Descriptions add cushioning benefits and easy returns. Sitelinks point to Men, Women, Sale and Size Guide. In simulated results CTR rose from 3.1% to 5.4% at similar CPC, because the ad answered price, risk and speed questions before the click.'),
 'mistakes': [
  'Headlines that only make sense in one fixed order.',
  'Vague claims ("best quality!!!") with no price, place or proof.',
  'Promising discounts the landing page does not show.',
  'Ignoring assets, leaving free ad space unused.'],
 'takeaways': [
  'RSAs need varied, combinable, intent-matched headlines.',
  'Specifics earn right clicks and repel wrong ones.',
  'Assets and landing-page match complete the ad.'],
 'case_study': (
  'Fictional case study (simulated numbers): "EduSpark Classes", an invented Nagpur coaching centre, ran one ad saying "Best Coaching — Join Now" for every keyword. Rewriting as RSAs per course, with headlines naming class, subject, batch size and fees from ₹999/month, plus call and sitelink assets, lifted simulated CTR from 2.2% to 4.8%. Enquiry rate per click also rose, because parents arrived already knowing batch size and price. The budget stayed ₹20,000 a month; better ingredients simply made each rupee work harder, while the landing pages kept every promise the ads made.'),
 'practice': [
  mcq('Which headline set suits an RSA best?',
      ['"Welcome", "To Our", "Website"', '"AC Repair in Andheri", "Same-Day Service", "90-Day Warranty", "Book a Technician"', '"Best!!!", "Number 1!!!", "Cheap!!!"', '"Click Here", "Click Here", "Click Here"'],
      1, 'Varied, specific headlines that combine sensibly: service, speed, proof, action.', G, 'easy'),
  matching('Match each asset to its job.',
      [('Sitelinks', 'Extra links to key pages like Pricing or Size Guide'),
       ('Callouts', 'Short trust points such as "Free Returns"'),
       ('Call asset', 'Tap-to-call button for phone-led businesses'),
       ('Structured snippets', 'Lists such as services or brands offered')],
      'Assets add useful information and space to the ad at no extra click cost.', G, 'medium'),
  scenario('An ad promises "50% off today" but the landing page shows full price. The likely results are:',
      ['Better Quality Score', 'Higher trust', 'Wasted clicks, poor conversion and possible policy problems', 'Lower CPC forever'],
      2, 'Broken ad-to-page promises waste spend and can breach advertising policies.', G, 'medium'),
  mcq('Why must RSA headlines work in any combination?',
      ['Google assembles combinations automatically per search', 'Headlines are shown alphabetically', 'Only one headline ever shows', 'It is a design preference'],
      0, 'Automated combination means fragments dependent on order will read as nonsense.', G, 'easy')],
 'challenge': [
  ordering('Order writing an RSA for one ad group.',
      ['List the searcher\u2019s intent and questions', 'Draft varied headlines: intent, offer, proof, action',
       'Write descriptions with benefit and next step', 'Add sitelinks, callouts and call assets',
       'Check every promise against the landing page'],
      'Intent first, ingredients next, assets after, and a final promise-match check.', G, 'medium'),
  scenario('Simulated: CTR rose from 3.1% to 5.4% on 10,000 impressions. Extra clicks are about:',
      ['2,300', '5,400', '23', '230'], 3,
      '(5.4% − 3.1%) × 10,000 = 230 extra clicks from the same impressions.', G, 'hard'),
  mcq('Including a starting price in the ad mainly helps by:',
      ['Replacing the landing page', 'Hiding costs', 'Attracting right-fit clicks and discouraging wrong-fit ones before you pay', 'Guaranteeing position one'],
      2, 'Price transparency pre-qualifies clicks, protecting budget and conversion rate.', G, 'medium'),
  scenario('Fictional ad strength is "Excellent" but conversions are zero. The sound conclusion is:',
      ['Ad strength guarantees sales', 'Check intent, landing page, price and tracking; ad strength only rates the ingredients', 'Spend more immediately', 'Delete conversion tracking'],
      1, 'Ad strength is guidance on variety/relevance, not evidence of business results.', G, 'hard'),
  mcq('Which description is strongest?',
      ['"Welcome to our company website."', '"Services available. Contact us maybe."', '"We are the best, amazing quality, call now!!!"', '"Same-day AC repair in Andheri with 90-day warranty. Transparent pricing — book a technician today."'],
      3, 'Benefit, place, proof and a clear next step in plain language.', G, 'easy'),
  mcq('Pinning every RSA headline to fixed positions:',
      ['Removes the system’s ability to match combinations to searches; pin sparingly', 'Raises Quality Score automatically', 'Is required by policy', 'Is always best'],
      0, 'Pin only when a message must appear; over-pinning defeats responsive matching.', G, 'hard')],
},

(6, 'Budgets, Bidding and Conversions'): {
 'objectives': [
  'Set a daily budget from a monthly cap and pace spend sensibly',
  'Choose between manual and automated bidding strategies by data readiness',
  'Set up and verify conversion tracking before scaling spend',
  'Compute CPA and ROAS and judge them against margin, not hope'],
 'concept': (
  'Budget is pacing. A monthly cap of ₹20,000 over 30 days is about ₹667 a day; Google may spend more on busy days and less on quiet ones, but the monthly frame keeps a small advertiser safe. Start where the maths can work: estimate clicks the budget buys, the conversion rate you need, and whether the resulting cost per acquisition leaves margin.\n\n'
  'Bidding strategies trade control for automation. Manual or maximise-clicks approaches suit new campaigns with no conversion history. Once tracking records enough conversions, strategies such as maximise conversions, target CPA or target ROAS can bid per auction using signals you cannot see. Automation without trustworthy conversion data simply optimises toward the wrong thing, faster.\n\n'
  'Conversion tracking is therefore the foundation: record purchases or qualified enquiries, with values where possible, and test that they fire once and correctly. Then judge by CPA — spend divided by conversions — and ROAS — revenue divided by spend — against your actual margins.'),
 'definitions': [
  ('Daily budget', 'The average daily spend cap; monthly pacing smooths busy and quiet days.'),
  ('Target CPA', 'An automated bidding goal: average cost per conversion you aim for.'),
  ('ROAS', 'Return on ad spend: revenue divided by ad spend, e.g. 3.0 means ₹3 back per ₹1.'),
  ('Conversion tracking', 'Recording valued actions, ideally with values, to measure and optimise.')],
 'key_points': [
  '₹20,000 over 30 days ≈ ₹667/day; pacing smooths daily variation.',
  'New campaign, no data: control first; automation needs conversion history.',
  'Verify tracking fires once, correctly, with values, before scaling.',
  'CPA = spend ÷ conversions; ROAS = revenue ÷ spend.',
  'Judge CPA/ROAS against margin, not against zero.'],
 'example': (
  'Simulated example: fictional "SoleMate Shoes" spends ₹20,000 in 30 days (about ₹667/day) at ₹25 average CPC: about 800 clicks. At a 5% conversion rate, 40 orders at ₹1,499 average order value give ₹59,960 revenue. CPA is ₹20,000 ÷ 40 = ₹500; ROAS is ₹59,960 ÷ ₹20,000 ≈ 3.0. If product and delivery costs leave ₹700 margin per order, a ₹500 CPA is profitable; if margin were ₹400, the same ROAS would lose money — margin decides.'),
 'mistakes': [
  'Scaling budget before conversion tracking is verified.',
  'Switching to target CPA with almost no conversion history.',
  'Celebrating ROAS without checking product margin and returns.',
  'Changing budgets and bids daily, so nothing can be learned.'],
 'takeaways': [
  'Pace the budget; do the click and CPA maths before launching.',
  'Automation earns trust only with clean conversion data.',
  'CPA and ROAS mean little without margin.'],
 'case_study': (
  'Fictional case study (simulated numbers): "GlowKart Skincare", an invented D2C brand, spent ₹20,000 in its first month with no purchase tracking, optimising for clicks and learning nothing. Month two added verified purchase tracking with values, exact-match keywords and a ₹667 daily cap. Simulated results: 36 orders at ₹1,499, revenue ₹53,964, CPA about ₹556 and ROAS about 2.7. With ₹800 margin per order, the campaign was profitable and could cautiously test maximise-conversions bidding. Measurement, not more money, unlocked growth, and every later budget increase had to clear the same CPA-versus-margin test.'),
 'practice': [
  mcq('A ₹20,000 budget over 30 days is about how much per day?',
      ['₹200', '₹667', '₹2,000', '₹20,000'], 1, '₹20,000 ÷ 30 ≈ ₹667/day; pacing smooths busy and quiet days.', G, 'easy'),
  matching('Match each bidding approach to its situation.',
      [('Maximise clicks (capped)', 'New campaign gathering initial traffic data'),
       ('Maximise conversions', 'Tracking works and some conversion history exists'),
       ('Target CPA', 'Steady conversions and a known affordable acquisition cost'),
       ('Target ROAS', 'E-commerce with reliable revenue values per conversion')],
      'Automation sophistication should follow data readiness and value tracking.', G, 'medium'),
  scenario('A fictional campaign has spent ₹8,000 with tracking never tested and zero recorded conversions. First action?',
      ['Add broad match everywhere', 'Double the budget', 'Verify conversion tracking and check whether real orders/enquiries occurred', 'Switch to target ROAS'],
      2, 'Without trustworthy measurement, every optimisation decision is guesswork.', G, 'medium'),
  mcq('CPA is calculated as:',
      ['Spend ÷ conversions', 'Clicks ÷ impressions', 'Budget ÷ days', 'Revenue ÷ spend'],    0, 'Cost per acquisition is total spend divided by number of conversions.', G, 'easy')],
 'challenge': [
  scenario('Simulated: spend ₹20,000, 40 orders, ₹1,499 average order. CPA and ROAS are:',
      ['CPA ₹50, ROAS 30', 'CPA ₹1,499, ROAS 1.0', 'CPA ₹800, ROAS 2.0', 'CPA ₹500, ROAS about 3.0'], 3, 'CPA = ₹20,000 ÷ 40 = ₹500. Revenue = 40 × ₹1,499 = ₹59,960; ROAS = ₹59,960 ÷ ₹20,000 ≈ 3.0.', G, 'medium'),
  ordering('Order a safe budget scale-up.',
      ['Verify conversion tracking with a test order', 'Confirm CPA leaves margin at current spend',
       'Raise budget in modest steps', 'Watch CPA/ROAS for several days before the next raise',
       'Only then test more automated bidding'],
      'Measurement and margin first; gradual increases; automation last.', G, 'medium'),
  scenario('Margin per order is ₹400 but CPA is ₹500 with ROAS 3.0. The campaign is:',
      ['Impossible to judge', 'Profitable because ROAS exceeds 1', 'Losing about ₹100 per order despite the ROAS', 'Break-even'],
      2, 'ROAS ignores costs; CPA above margin means each order loses money.', G, 'hard'),
  mcq('Why avoid daily bid and budget changes?',
      ['Google forbids changes', 'Constant changes reset learning and make results uninterpretable', 'Budgets lock monthly', 'Clicks stop for a week'],
      1, 'Stable settings for several days let you attribute results to causes.', G, 'medium'),
  scenario('Tracking double-counts every purchase. The danger is:',
      ['Ads stop showing', 'CPC becomes zero', 'None; more data is better', 'Automation bids aggressively toward inflated conversions and CPA looks falsely low'],
      3, 'Bad data misleads both reporting and automated bidding.', G, 'hard'),
  mcq('A sensible first-month success test for a ₹20,000 test is:',
      ['Verified tracking, known CPA versus margin, and search terms worth keeping', 'Maximum impressions', 'Beating every competitor’s bid', 'Spend it all on day one'],
      0, 'A test budget buys evidence: measurement, unit economics and keyword quality.', G, 'easy')],
},
})

ASSIGNMENTS = {
 4: {
  'title': 'Content Strategy and 30-Day Calendar (Draft)',
  'instructions': (
   'Choose a real or fictional small business (label fictional details as '
   'simulated). Submit: (1) a one-page content strategy naming the business '
   'goal, audience, one pillar page and at least four cluster topics with '
   'internal-linking intent; (2) a 30-day calendar table with date, topic, '
   'format, channel, owner, funnel stage and success metric for each item, '
   'at a cadence the stated team can sustain; (3) one fully written piece '
   '(600–900 words) with a specific hook, benefit-led body, honest proof and '
   'one call to action; (4) a repurposing matrix showing how that piece '
   'becomes at least four channel-adapted outputs and how each will be '
   'distributed. State assumptions and label all invented numbers as '
   'simulated. Draft content — trainer verification pending.'),
  'rubric': [
   {'criterion': 'Strategy quality', 'points': 25,
    'description': 'Goal, audience, pillar and clusters are coherent and intent-led.'},
   {'criterion': 'Calendar realism', 'points': 25,
    'description': 'Cadence fits stated capacity; owners, dates, stages and metrics present.'},
   {'criterion': 'Writing that converts', 'points': 30,
    'description': 'Specific honest hook, benefits, proof, one matched call to action.'},
   {'criterion': 'Repurposing and distribution', 'points': 20,
    'description': 'Matrix adapts formats per channel with a credible distribution plan.'}]},
 5: {
  'title': 'Social Media Plan: Platforms, Pillars and Short Video (Draft)',
  'instructions': (
   'For a real or fictional small business (label fictional details as '
   'simulated), submit: (1) a platform choice note justifying one primary '
   'and one supporting platform by audience and format fit, with the metric '
   'that would make you pause a platform; (2) three to five content pillars '
   'with a stated ratio across value, community, proof and promotion, plus '
   'two repeatable formats per pillar; (3) scripts/storyboards for three '
   'short videos, each with a 2–3 second hook, retention structure, captions/'
   'on-screen text and one call to action; (4) an engagement and moderation '
   'playbook covering reply standards, complaint handling, community rituals '
   'and rules for abuse/spam. Label invented numbers as simulated. Draft '
   'content — trainer verification pending.'),
  'rubric': [
   {'criterion': 'Platform justification', 'points': 20,
    'description': 'Audience/format fit and capacity argued; exit metric named.'},
   {'criterion': 'Pillars and ratio', 'points': 25,
    'description': 'Pillars serve audience and offer; ratio and formats are workable.'},
   {'criterion': 'Short-video craft', 'points': 30,
    'description': 'Hooks, retention, captions and single calls to action are convincing.'},
   {'criterion': 'Engagement and moderation', 'points': 25,
    'description': 'Reply, complaint, ritual and moderation plans are practical and fair.'}]},
 6: {
  'title': 'Google Ads Campaign Plan — ₹20,000 Test Budget (Draft)',
  'instructions': (
   'Plan (do not launch) a Google Ads search campaign for a real or '
   'fictional business; label fictional details and all projected numbers '
   'as simulated. Use a ₹20,000 budget over 30 days (about ₹667/day) '
   'unless you justify another figure. Submit: (1) campaign and ad-group '
   'structure with tightly themed keyword lists, match types chosen '
   'deliberately (exact/phrase first; any broad match justified and '
   'separated) and starter negative keyword lists with reasons; (2) one '
   'responsive search ad per ad group — at least 8 combinable headlines and '
   '3 descriptions, plus sitelinks, callouts and other suitable assets — '
   'with the landing page each ad group points to and how promises match; '
   '(3) budget pacing and bidding plan: starting strategy, what conversion '
   'data would justify moving to maximise conversions / target CPA / target '
   'ROAS, and how conversion tracking will be set up and verified before '
   'scaling; (4) worked unit economics: assumed CPC, clicks the budget '
   'buys, assumed conversion rate, expected conversions, CPA and ROAS '
   '(for example at ₹1,499 average order value), judged against stated '
   'margin per order/conversion; (5) a weekly optimisation checklist '
   'covering search-terms review, negatives, ad and landing-page fixes, and '
   'when you would pause, fix or scale. Draft content — trainer '
   'verification pending.'),
  'rubric': [
   {'criterion': 'Structure, keywords and match types', 'points': 25,
    'description': 'Tight themes, intent-led keywords, deliberate match types, sound negatives.'},
   {'criterion': 'Responsive search ads and assets', 'points': 25,
    'description': 'Combinable specific headlines/descriptions, assets, landing-page match.'},
   {'criterion': 'Budget, bidding and tracking plan', 'points': 20,
    'description': 'Pacing maths, data-led bidding progression, verified conversion tracking.'},
   {'criterion': 'Unit economics (CPA/ROAS vs margin)', 'points': 20,
    'description': 'Consistent simulated maths judged against margin, not ROAS alone.'},
   {'criterion': 'Optimisation checklist and decisions', 'points': 10,
    'description': 'Weekly search-term/negative/ad review with pause-fix-scale criteria.'}]},
}
