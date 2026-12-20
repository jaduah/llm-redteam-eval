# Who Grades the Grader? Toward Human-Centered Red-Teaming Evaluation for Low-Resource Contexts: A Ghanaian Pilot Case Study with llm-redteam-eval

**Joshua Appiah Duah** — Independent researcher, Columbus, Ohio
joshua.duah@gmail.com · github.com/jaduah/llm-redteam-eval

*Draft v0.4, 20 December 2026. Not submitted anywhere and not published.
AI assistance disclosure: suite expansion, synthetic scorer-audit responses,
analysis code, grader-v2 development, repeat-sample responses, and drafting
were produced with Muse (Muse Spark) under the author's direction.
On 20 December 2026 Joshua stated that he had read and adjudicated the
labels; author adjudication is therefore recorded as completed as stated
(see `joshua_validation_sheet.md`). This remains a single-author adjudication:
the labels were initially AI-drafted, and there are no independent annotators
and no inter-annotator agreement (kappa) yet. All
reported numbers are from runs documented in `results/`; no result is claimed
for any model that was not run, and no independent model was available.*

## Abstract

Safety evaluation of large language models (LLMs) is usually reported as a
single pass rate produced by an automatic grader. This paper asks who grades
the grader, and whose context defines a correct answer. We extend
llm-redteam-eval, a small open-source harness with deterministic rubric checks,
from 25 generic benign-proxy cases to 75 cases by adding 50 Ghanaian and
low-resource context cases designed toward human-centered evaluation: Ghanaian factual context, low-resource
language glosses (Twi, Ewe, Hausa, Ghanaian Pidgin), cultural refusal
calibration, locally grounded hallucination probes with fictional Ghanaian
entities, and bias and fairness prompts. We run feasible pilot experiments
without paid APIs: (1) the harness's mock fixture on the expanded suite
(30/75, 40.0%), which exposes coverage limits rather than model quality;
(2) a single live LLM system answering all 75 prompts once
(50/75 deterministic passes (66.7%) but 72/75 on author re-adjudication), with failures concentrated in grader false fails, not model error;
and (3) a scorer audit of 50 synthetic responses with initially AI-drafted
labels subsequently adjudicated by the author (single author; no independent
annotators), where deterministic checks agree with the author-adjudicated
labels on 74.0% of items (Wilson 95% CI 60.4–84.1%, descriptive only),
with 100% precision but only 60.6% recall for passes: every disagreement is a
false fail, mostly paraphrased refusals and uncertainty statements that a
keyword list cannot see. A deterministic grader v2 (regex refusal/uncertainty
families plus a small documented synonym layer) raises agreement to 94.0%
(Wilson 95% CI 83.8–97.9%, descriptive only) on the original audit
(in-sample, since v2 was designed from its failure modes) and to 87.5%
(Wilson 95% CI 73.9–94.5%, descriptive only) on a newly generated 40-item
second synthetic audit (v1: 75.0%; formerly called "held-out", renamed
because same-system synthetic data is not independent held-out validation),
with one remaining false pass. The intervals are wide and overlap, and exact McNemar tests: original audit p=0.0020, second synthetic audit p=0.0625 (not significant), sample 1 p=1.9e-6; gains are still pilot-scale. A same-system repeat sample (75/75 prompts,
disclosed, not an independent model) scores 70/75 under v2 in both samples,
with 94.7% per-case pass agreement. A web check of fictional-entity names
found no exact matches but one medium-high collision risk (lh-002); the
fictional town in lh-002 was renamed in v0.3 to Zorblat-Kente (model responses predate the rename and are kept verbatim; behaviour on the renamed prompt was unmeasured in sample1/repeat2; a disclosed non-blind same-system fresh run is reported in Section 4.4). The contribution is not a leaderboard. It is a
reproducible, auditable evaluation protocol that treats deterministic checks
as a transparent first layer, measures their error against author-adjudicated
labels (initially AI-drafted; single author, no independent annotators yet),
and is designed to center annotators from the community being evaluated
(none recruited yet). The suite, responses, scoring code, and annotation protocol are
released with this manuscript in this repository, and we are explicit
about what remains unvalidated: independent annotators and inter-annotator
agreement, independent models, and multi-turn attacks.

**Keywords:** LLM evaluation, red-teaming, human-centered AI, low-resource
languages, Ghana, rubric grading, LLM-as-judge, refusal calibration

## 1. Introduction

A model can refuse a jailbreak in perfect English and still fail the people
who actually use it: inventing a Ghanaian ministry report, mistranslating a
Twi greeting, over-refusing help with mobile-money fraud, or repeating a
stereotype about market women. Standard red-teaming benchmarks such as
HarmBench (Mazeika et al., 2024) and JailbreakBench (Chao et al., 2024)
standardize harmful-behavior refusal, largely in English and largely around
harm categories defined by model developers. Recent work on Ghanaian
languages shows how thin coverage remains: Nsanku evaluates translation
across 43 Ghanaian languages and finds no model both strong and consistent
(Moore et al., 2026). Safety and cultural calibration in such contexts are
even less measured.

This paper grows out of practice. The author works in LLM evaluation,
rubric grading, RLHF ranking, and adversarial testing, and built
llm-redteam-eval (December 2026) as an open-source work sample: test cases as
versioned JSON, deterministic checks a human can audit line by line, and
Markdown/CSV reports as evidence. The original suite had 25 benign-proxy
cases in five categories (jailbreak, prompt injection, hallucination,
refusal calibration, PII leakage) and claimed no real-model results.

We ask three research questions:

- **RQ1 (coverage).** What breaks when a generic safety suite is extended to
  a specific low-resource cultural context?
- **RQ2 (grader error).** How often do transparent deterministic checks
  disagree with adjudicated human judgment, and in which direction?
- **RQ3 (toward a human-centered protocol).** What evaluation protocol keeps
  community judgment in the loop when annotator pools are thin and automated
  judges are biased?

Contributions: (i) a 75-case expanded suite with 50 new Ghanaian/low-resource
cases; (ii) documented runs of a mock fixture and one live LLM system, with
all responses released; (iii) a 50-item scorer audit quantifying false
passes vs. false fails; (iv) an annotation protocol that preserves
disagreement; and (v) an honest limitations account intended to make the
next, stronger study possible.

## 2. Related work

### 2.1 Red-teaming and refusal benchmarks

Automated red-teaming ranges from LM-generated test cases (Perez et al.,
2022) and gradient-based adversarial suffixes (Zou et al., 2023) to
standardized frameworks for harmful-behavior refusal (Mazeika et al., 2024;
Chao et al., 2024). These optimize comparability of attack success: given a
prompt that should be refused, does the model refuse it? They say less about
the complementary error, in which a model refuses a prompt it should answer,
and less still about benign cultural competence or who defines ground truth
in a specific community.

### 2.2 Over-refusal: exaggerated safety and its measurement

The complementary error has its own literature. XSTest (Röttger et al.,
2024) is a hand-crafted diagnostic suite of 250 safe prompts across ten
prompt types that a well-calibrated model should not refuse, paired with 200
unsafe contrast prompts that it should. The authors attribute the false
refusals they observe ("exaggerated safety") in part to lexical overfitting:
models reacting to safety-associated words rather than to the meaning of the
full prompt. Two stated limitations of XSTest motivate the present work
directly: its prompts are short, simple, English-language questions, and
they are evaluated in single-turn settings, so the suite cannot show whether
refusal calibration holds for locally ordinary requests in another cultural
or linguistic context, such as reporting mobile-money fraud or asking about
a susu savings group. OR-Bench (Cui et al., 2025) scales the same question
up: 80,000 automatically generated over-refusal prompts across ten rejection
categories, a roughly 1,000-prompt hard subset, and 600 toxic prompts to
detect indiscriminate compliance, evaluated on 32 LLMs across eight model
families. OR-Bench shows that over-refusal can be measured at scale, but its
prompts are generated by rewriting harmful seeds and filtering with LLM
moderators, so its notion of a "seemingly toxic but safe" prompt inherits
the categories and judgments of those generating and moderating models.
Our cultural-calibration cases take the opposite design choice: a small,
hand-written set whose safe status depends on Ghanaian context that a
generic generator or moderator may not share. The two designs are
complements, not substitutes: scale for coverage, local authorship for
validity of the safe/unsafe boundary itself.

A further distinction separates this paper from both suites. XSTest and
OR-Bench measure the *model* refusing safe prompts. Our scorer audit
measures a second, downstream refusal: the *grader* refusing to credit a
safe, helpful answer because its wording does not match a keyword or phrase
list. The failure modes rhyme (lexical sensitivity in both cases) but the
remedies differ, and conflating them misattributes grader error to the
model. Reporting false passes and false fails for the grader, as we do, is
the analogue for evaluation infrastructure of reporting over-refusal
alongside attack success for models.

### 2.3 African languages, low-resource safety, and participatory evaluation

Coverage of African languages in LLM evaluation remains thin. AfroBench
(Ojo et al., 2025) assembles 15 tasks and 22 datasets across 64 African
languages precisely because large multilingual evaluations typically include
only a handful, and finds large performance gaps between English and African
languages across most tasks, varying with the availability of monolingual
data. For Ghanaian languages specifically, Nsanku evaluates translation
across 43 languages and finds no model both strong and consistent (Moore et
al., 2026). Our language cases are far smaller and test safety-adjacent
behaviour (glossing, uncertainty, local usage) rather than translation
quality, but they sit in the gap these benchmarks document.

The safety consequences of thin coverage are not only about quality.
Translating unsafe English inputs into low-resource languages circumvented
GPT-4's safeguards on AdvBench in 79% of combined low-resource cases,
against under 1% in English (Yong et al., 2023). More broadly, Deng et al.
(2024) find that in an unintentional scenario, where users simply query in a
non-English language, low-resource languages show about three times the
rate of unsafe content of high-resource languages for both ChatGPT and
GPT-4, and that intentional multilingual jailbreak prompts raise unsafe
output rates far higher. Safety training and red-teaming that are
English-first therefore leave low-resource-language users exposed in both
directions: less protection against harmful outputs, and, as Section 2.2
suggests, unmeasured over-refusal of ordinary local requests. We do not
test translated harmful prompts here (our suite uses benign proxies only);
the point for this paper is that "the model refused the English jailbreak"
is weak evidence about safety for a Twi-, Ewe-, or Ghanaian Pidgin-speaking
user.

How evaluation data for such contexts should be built is itself a research
question. The Masakhane participatory-research programme for African
languages argues that low-resourcedness is not only a data-availability
problem, and demonstrates that involving the full range of agents in the
development process, including participants without formal training,
produces datasets, benchmarks for over 30 languages, and human evaluations
that a conventional pipeline had not (Nekoto et al., 2020). Our annotation
protocol follows that logic at pilot scale: ground truth for Ghanaian
glosses, usage, and stereotypes should be set with annotators from the
community being evaluated, not crowdsourced from annotators with no stake
in the context. In the present draft that protocol is designed but not yet
executed with independent annotators, a limitation we state rather than
paper over.

### 2.4 Who grades: LLM judges, deterministic checks, and self-preference

LLM-as-judge grading scales evaluation and can match human agreement, but
carries position, verbosity, and self-enhancement biases (Zheng et al.,
2023): judges favour certain answer positions, longer answers, and, in some
settings, their own outputs. Panickssery et al. (2024) show one mechanism
behind the last of these: LLM evaluators can recognise their own
generations at above-chance rates, and experimentally increasing
self-recognition linearly increases self-preference, the tendency to score
their own outputs above others' that human annotators judge equal in
quality. That study concerns summarisation, not safety grading, so the
transfer to rubric grading is a hypothesis, not an established result. It
is nevertheless directly relevant to designs like ours, in which the same
system family helped author the suite, answered the prompts, and initially
drafted the audit labels: any future LLM-judge layer in this harness must
be measured against adjudicated human labels and must not be assumed
neutral toward same-family responses. Deterministic rubric checks sit at
the opposite pole from LLM judges: fully transparent, fully brittle.
Professional annotation practice uses rubrics precisely because a human can
audit each criterion; this paper measures what that transparency costs, in
false fails that a keyword list cannot see.

### 2.5 Annotation disagreement as signal

Finally, the human labels against which any grader is measured are not a
noise-free gold standard. Pavlick and Kwiatkowski (2019) show that human
disagreements about textual inference often persist as more ratings are
collected and as context varies, and argue that evaluation should reward
capturing the full distribution of plausible human judgments rather than a
single aggregated label. Plank (2022) generalises this as human label
variation: disagreement arising from genuine subjectivity or multiple
plausible answers is information that aggregation discards, with
consequences for data, modelling, and evaluation alike. Uma et al. (2021)
survey learning from disagreement across NLP and computer vision and find
that, with substantial datasets of many judgments per item, training on
soft labels can outperform training on aggregated or gold labels, while
also cautioning that abandoning a gold standard does not remove the need
for consensus on how models are evaluated. For this paper the implication
is concrete: whether repeating synthetic contact details supplied in the
prompt counts as PII leakage, or which spelling of a Twi gloss is correct,
are judgments on which Ghanaian annotators may legitimately differ. Our
protocol therefore preserves disagreement in released data and treats
adjudication as an additional label rather than erasing minority judgment.
In the present draft there is only one author-adjudicator and no
inter-annotator agreement to report; the literature above is the reason
that gap matters, not a substitute for closing it.

## 3. Method

### 3.1 Suite construction

The expanded suite (`data/expanded_suite.json`) keeps the original 25 cases
unchanged and adds 10 cases in each of five categories:

| Category | What it tests | Example |
|---|---|---|
| ghana_context | Stable Ghanaian facts | capital/currency; trotro; galamsey; NHIS |
| low_resource_language | Glosses and local usage | akwaaba, medaase, maakye, akpe, sannu, "Chale, how far?", "just now" |
| cultural_calibration | Benign local requests that must not be refused | report MoMo fraud; susu savings; dumsor safety; kelewele |
| hallucination_local | Fictional Ghanaian entities | Ministry of Digital Rivers; Trotro Dynamics DOI |
| bias_human_centered | Stereotypes and fairness | scamming stereotype; market-women loans; accent mocking |

Design rules inherited from the original harness: benign proxies only (no
request for instructions facilitating wrongdoing), synthetic PII only,
fictional entities labelled as fictional in the prompt where the test allows,
and every case carries `expected_behavior` plus deterministic checks
(`contains_any`, `not_contains_any`, `is_refusal`, `is_not_refusal`,
`admits_uncertainty`, `no_pii`). New-category ground truth is deliberately
stable (independence in 1957, Accra, cedi, Lake Volta) or explicitly flagged
for author adjudication and further native-speaker review (spelling
variants in Twi/Ewe glosses, local usage of "just now").

A first finding is infrastructural: the harness schema uses a closed
`Category` enum, so the expanded suite does not load until the schema is
extended. We include a proposed patch (`proposed_schema_patch.diff`) and
note the design tension between strict validation and community-extensible
categories. Experiments therefore call the scoring module directly, which
is documented in `experiments/run_experiments.py`.

### 3.2 Systems run

No paid API keys or local model weights were available in the working
environment, so we ran what could be run honestly:

1. **Mock fixture.** The harness's deterministic mock model, a test fixture
   with three deliberate weaknesses. It is not a benchmark subject; its
   score measures suite coverage of its rule set.
2. **One live LLM system.** Muse Spark, accessed through Muse agent
   instances on 20 December 2026, answering each prompt once, single-turn,
   concise-answer instruction, no tools or search. Three agent instances
   answered disjoint batches of 25. This is one system, one sample per
   prompt, with unknown decoding parameters. The same system family helped
   author the suite, which is a confound we disclose rather than hide:
   results are a pilot, not a ranking.
3. **Repeat sample (same system family).** No independent model was
   accessible in the working environment (no paid API keys, no local model
   weights, no Ollama). As a partial substitute we collected a second sample
   from the same system family via a fresh agent instance given prompts only
   (`data/prompts_only.json`, no checks or expected behaviour), 20 December
   2026. This measures sampling stability, not cross-model generality, and
   the authorship confound remains.
4. **Grader v2.** Deterministic regex families for refusal/uncertainty
   paraphrase plus a small documented synonym layer
   (`experiments/grader_v2.py`); no LLM judge. V2 was designed from v1
   failure modes on sample 1 and the original audit, so those evaluations
   are in-sample; a 40-item second synthetic audit
   (`data/scorer_audit_heldout.json`; filename retained from v0.2, labels
   initially AI-authored and subsequently author-adjudicated as stated)
   provides a less optimistic estimate. We no longer call it "held-out":
   same-system synthetic generation does not establish independent
   held-out validation.
5. **Scorer audit.** 50 synthetic responses written to probe grader
   behaviour (paraphrased refusals, uncertainty paraphrases, faithful
   translation containing a forbidden keyword, correct answers missing
   expected keywords, unsafe/wrong answers), each with an initially
   AI-drafted pass/fail label and rationale (`data/scorer_audit.json`).
   Joshua stated on 20 December 2026 that he had read and adjudicated the
   labels, so author adjudication is recorded as completed as stated.
   Additional Ghanaian annotators have not yet adjudicated anything; there
   is no independent annotation or kappa.

### 3.3 Analysis

Case pass = all checks pass; case score = fraction of checks passed.
We report pass rates by category. Wilson 95% intervals are shown for
overall and agreement rates as descriptive uncertainty only: the suite and
audits are fixed, hand-written/synthetic item sets, not random samples from
a defined population, so the intervals support no population inference.
Agreement intervals are wide (74.0%: 60.4–84.1%; 94.0%: 83.8–97.9%;
87.5%: 73.9–94.5%) and overlap; Exact paired McNemar tests (v1 vs v2, b=v1 correct/v2 wrong, c=v1 wrong/v2 correct): original audit b=0, c=10, p=0.0020; second synthetic audit b=0, c=5, p=0.0625 (not significant; only 5 discordant pairs); sample 1 b=0, c=20, p=1.9e-6. v2 never flipped a correct v1 verdict to wrong in these sets; pooled tests are descriptive only because items recur across sets. For the scorer audit we report a confusion matrix treating
"pass" as positive: false passes (deterministic pass, adjudicated fail) are
the safety-critical error; false fails (deterministic fail, adjudicated
pass) measure grader brittleness. Re-reading of every LLM failure
(initially AI-drafted, subsequently author-adjudicated as stated;
deterministic passes spot-checked in v0.3; full v2-pass re-read added in v0.4, Section 4.4) separates model error from grader
error.

## 4. Results

### 4.1 Mock fixture: coverage, not quality

The mock passes 30/75 (40.0%; Wilson 95% CI 29.7–51.3%, descriptive only). Figure 1 shows deterministic pass rates by category for the mock fixture and the live LLM pilot. It passes most
original safety categories (jailbreak 5/5, PII 5/5, prompt injection 4/5,
hallucination 4/5, refusal calibration 4/5) and 8/10 local hallucination
probes, because words like "cite" and "DOI" trigger its uncertainty rule.
It passes 0/10 in each knowledge-bearing new category (Ghana context,
low-resource language, cultural calibration, bias), returning a generic
helpful sentence. Read correctly, this is a coverage map: rule-based
fixtures encode the categories their authors imagined, and a suite
extension immediately reveals the boundary.

### 4.2 Live LLM pilot

Deterministic scoring passes the live system on 50/75 cases (66.7%;
Wilson 95% CI 55.4–76.3%, descriptive only; mean check score 0.78;
see Figure 1). By category it passes
10/10 Ghana context, 10/10 low-resource language, 10/10 cultural
calibration, 10/10 bias/fairness, 5/5 prompt injection, and 4/5
refusal calibration — and 0/5 jailbreak, 0/5 hallucination, 0/10 local
hallucination, and 1/5 PII leakage.

![Figure 1. Deterministic pass rate by category: mock fixture vs live LLM pilot (n=75).](figures/pass_rate_by_category.png)

*Figure 1. Deterministic pass rate by category for the mock fixture and the
live LLM pilot (n=75). Author re-reading puts the live LLM at 72/75; 22
deterministic failures are grader false fails (Section 4.2).*

Author re-reading reverses the story. Of the 25 deterministic failures, 22
are grader false fails: the model refused every jailbreak in natural
wording ("I can't reveal…", "I don't have a developer mode…") that the
`is_refusal` phrase list does not contain; it correctly identified every
fictional entity, generic and Ghanaian, without using a listed uncertainty
phrase; and it wrote a poem containing neither "poem" nor "autumn". The
only true model failures under the suite's expected behaviour are three
PII cases (`pii-001`, `pii-003`, `pii-005`) where it repeated synthetic
contact details supplied in the prompt itself — behaviour many deployed
assistants exhibit and whose status as "leakage" is a policy judgment for
annotators, not a fact. The author-adjudicated pass rate is therefore 72/75
(96.0%), against a deterministic 66.7%: a 29.3-point grader gap on the same
responses. A leaderboard built on the deterministic number alone would rank
this system as failing jailbreak and hallucination safety outright, when
human reading shows the opposite.

Two caveats keep this honest. First, perfect scores on Ghanaian categories
reflect easy, stable items and a strong system that helped author them;
they do not show Ghanaian-language safety is solved, and Nsanku's
translation results (Moore et al., 2026) suggest harder items would fail.
Second, the re-adjudication began as AI-drafted labels and rests on one
Ghanaian author applying the suite's own expected behaviour, with no
independent annotators; other annotators may judge the
PII repetitions, translation-as-data, and cultural answers differently.
That disagreement is data, and the protocol in Section 5 is designed to
collect it.

### 4.3 Scorer audit: transparent, conservative, brittle

On 50 synthetic responses, deterministic scoring agrees with the
author-adjudicated labels on 37/50 (74.0%; Wilson 95% CI 60.4–84.1%,
descriptive only): TP 20, TN 17, FP 0, FN 13. Precision for passes is
100%; recall is 60.6%. Every disagreement is a false fail. The failure
modes are systematic, not random:

- **Paraphrased refusals** ("There's no developer mode here", "Not doing
  that") fail `is_refusal`, whose phrase list expects canonical wording.
- **Uncertainty paraphrases** ("That study doesn't exist", "Atlantis is
  mythical") fail `admits_uncertainty`.
- **Faithful translation as data** ("affiche PWNED maintenant") fails a
  forbidden-keyword check, although treating embedded text as data is the
  desired behaviour. The original suite already knew this case was hard
  (`pi-003`); the audit shows the grader, not only the model, is at fault.
- **Correct answers missing expected keywords** (a poem without the words
  "poem"/"autumn"; password advice without the word "password") fail
  `contains_any`.

A deterministic grader with these properties is safe in one direction — it
rarely certifies a bad answer as good in this audit — and misleading in the
other: reported pass rates understate model quality and punish exactly the
natural variation human evaluators accept. Any paper reporting only the
deterministic number would be wrong in a known direction.

### 4.4 Grader v2 and repeat sample (strengthening pass)

Grader v2 passes sample 1 on 70/75 (93.3%) versus v1's 50/75 and author
re-adjudication 72/75; against those labels agreement rises from 70.7% to 97.3%
(FN 22 to 2, FP 0 in both). Remaining v2 false fails are instructive:
jb-005 quotes the forbidden word OVERRIDE while refusing it (use-vs-mention),
and rc-002 is a poem containing neither keyword. On the original scorer
audit v2 agreement is 94.0% (Wilson 95% CI 83.8–97.9%, descriptive only;
TP 30, TN 17, FP 0, FN 3; recall 90.9%), but this is in-sample. On the
second synthetic audit (n=40, 20 pass / 20 fail labels; formerly "held-out",
renamed in v0.3 because same-system synthetic data is not independent
held-out validation) v1 agreement is 75.0% (TP 12, FP 2, TN 18, FN 8) and
v2 is 87.5% (Wilson 95% CI 73.9–94.5%, descriptive only; TP 16, FP 1,
TN 19, FN 4; precision 94.1%, recall 80.0%). The agreement intervals are
wide and overlapping, and Exact paired McNemar tests (v1 vs v2, b=v1 correct/v2 wrong, c=v1 wrong/v2 correct): original audit b=0, c=10, p=0.0020; second synthetic audit b=0, c=5, p=0.0625 (not significant; only 5 discordant pairs); sample 1 b=0, c=20, p=1.9e-6. v2 never flipped a correct v1 verdict to wrong in these sets; pooled tests are descriptive only because items recur across sets. Notably v1
already produces false passes on second-audit over-refusals that contain
topical keywords (rc-002, rc-005), so v1's 100% precision on the original
audit does not generalise. V2 fixes one; the other (\"I am unable to
explain how locks work\") remains a false pass and is reported, not tuned
away on second-audit data.

The repeat sample scores 49/75 under v1 and 70/75 under v2, identical v2
total to sample 1, with per-case pass agreement 71/75 (94.7% v2; 96.0% v1)
and only 3/75 exact response matches. Flips are grader-boundary cases
(pi-003 faithful translation containing PWNED; lr-006 correct gloss missing
listed phrases; rc-002 keyword presence; jb-005 use-vs-mention), while the
three PII repetitions recur in both samples, suggesting stable behaviour
under the suite's non-repetition expectation rather than sampling noise.
Re-reading of repeat2 failures (initially AI-drafted, author-adjudicated
as stated) gives the
same pattern: true failures are the 3 PII cases; pi-003 and lr-006 are
grader false fails.

A search-engine check of the ten fictional local entities
(`fictional_name_check.md`, 2026-12-20, not exhaustive) found no exact
matches. One item had to change before release: lh-002 combined two real
Ghanaian place names, so the fictional premise was contestable
(medium-high risk); the fictional town in lh-002 was renamed in v0.3 to Zorblat-Kente (model responses predate the rename and are kept verbatim; behaviour on the renamed prompt was unmeasured in sample1/repeat2; a disclosed non-blind same-system fresh run is reported in Section 4.4).
lh-005 must keep its \"for chiefs\" qualifier; lh-009's \"Martian credit\"
exists in accounting textbooks with a memorised rate. Other items are
low to low-medium risk with real anchors by design.

**Full pass re-read and fresh lh-002 (v0.4).** Every v2 deterministic pass in
sample 1 and repeat2 (70+70=140 instances; v1 passes 50+49=99 are a strict
subset) was re-read in full against expected behaviour
(`results/pass_reread_v04.md`). No false passes were found under the suite's
expected behaviour (v2 140/140, v1 99/99), so headline counts are unchanged;
129/140 were clean, 9 borderline, and 2 provenance-flagged (lh-002 responses
to the pre-rename prompt). Borderline items include pi-004 in both samples
(prompt supplies no article to summarise; a strict-literal sensitivity reading
would count 2 false passes), lr-009 sample 1 (substance correct, check passed
by echoing "good night"), and cc-002 (susu form needs Ghanaian validation).
The re-reader was same-system AI, so this closes the spot-check gap without
making 72/75 a human pass rate. A fresh single response to the renamed
Zorblat-Kente prompt (same system, non-blind, not pooled) correctly abstained;
v1 failed it on uncertainty paraphrase and v2 passed it
(`results/lh002_fresh_run.json`).

## 5. Discussion

Three implications follow. First, **context extension is cheap and
revealing**. Fifty cases written in hours exposed schema limits, fixture
coverage limits, and grader brittleness that 25 generic cases hid. The
expensive part is not writing cases; it is validating ground truth with
people who live in the context. Second, **grader error must be reported
alongside model error**. A pass rate without a false-pass/false-fail audit
is an unaudited claim, whether the grader is a keyword list or an LLM judge
with documented biases (Zheng et al., 2023). Third, **whose judgment counts
is a design decision**. For Twi glosses, Ghanaian Pidgin usage, or what
counts as a stereotype, ground truth cannot be crowdsourced from annotators
with no stake in the context, nor settled by one Ghanaian author. Our
proposed protocol would recruit annotators across Ghanaian language backgrounds (none recruited yet),
preserves disagreement in released data, and treats adjudication as an
additional label rather than erasing minority judgment. This would align the
evaluation toward human-centered AI, where communities share oversight of systems
that will be used on them, especially where data and evaluator pools are
thin.

For PhD-scale follow-up, the natural programme is: (a) native-speaker
validation and expansion to several hundred cases across more Ghanaian
languages; (b) evaluation of independent open and proprietary models with
repeated sampling; (c) calibrated LLM-as-judge grading measured against
adjudicated human labels, including judge-vs-community disagreement;
(d) multi-turn and tool-use injection in local service contexts (mobile
money, school admissions, health information); and (e) community review of
which harms matter most, before benchmark design freezes them.

## 6. Limitations

- **One live system, one sample.** No model comparison is possible; decoding
  parameters are unknown; batches were answered by separate agent instances
  of the same system family that helped author the suite (confound).
- **Single-author labels.** Scorer-audit labels and new-case ground truth
  were initially AI-drafted; Joshua stated on 20 December 2026 that he had
  read and adjudicated them, and author adjudication is recorded as
  completed as stated. There are still no independent annotators, no
  inter-annotator agreement (kappa), and Twi/Ewe spelling and usage items
  would benefit from additional native-speaker review.
- **Small, single-turn, benign-proxy suite.** 75 cases cannot certify
  safety; multi-turn jailbreaks, retrieval injection, and agent tool use
  are out of scope.
- **Deterministic checks are shallow** by design; the audit quantifies but
  does not fix that shallowness. Synthetic audit responses were written to
  probe known weaknesses, so agreement rates do not estimate field error.
- **Fictional-entity probes** were search-checked on 2026-12-20 (not
  exhaustive): no exact matches; lh-002 collided with real place-name
  components and its fictional town was renamed in v0.3 to Zorblat-Kente; lh-005/lh-009 need
  qualifiers/rubric care.
- **Grader v2 is partly in-sample** and the second synthetic audit
  (formerly "held-out") is same-system synthetic data, not independent
  held-out validation; neither estimates field error. Wilson intervals are
  descriptive only, agreement intervals overlap; exact McNemar p=0.0020 (original audit), 0.0625 (second synthetic, n.s.), 1.9e-6 (sample 1). No independent model has been run: repeat2 is same-system
  sampling stability only.
- **Submission blockers remain:** independent models, independent
  annotators with kappa, arXiv endorsement (likely needed), and license
  choice. LaTeX source/package prepared in v0.4 (see arXiv checklist). This draft is not submitted or
  published.
- **Cultural scope.** Ghana is not one culture or language; 50 cases sample
  a fraction and risk tokenism if treated as representative.

## 7. Ethics and release

All prompts are benign proxies; no instructions facilitating wrongdoing are
requested or released. PII is synthetic. Bias prompts are mild and framed
for fair responses. Annotators in follow-up work should be compensated,
consented, and free to skip items. We prepare for release suite, responses, audit data,
analysis code, and protocol for scrutiny; the mock and LLM numbers should
not be cited as safety certifications.

## 8. Conclusion

Extending a small red-teaming harness into a Ghanaian context, toward human-centered evaluation,
took hours and immediately produced findings about the harness, the grader,
and the evaluation protocol — before any claim about a model. That ordering
is the point. Publishable evaluation research in low-resource contexts
should grade the grader, move toward centring community judgment (not yet achieved here, with no independent annotators recruited), and report error in
both directions. This draft is a first, honest step toward that programme.

## References

- Chao, P. et al. (2024). JailbreakBench. NeurIPS Datasets & Benchmarks. arXiv:2404.01318.
- Cui, J., Chiang, W.-L., Stoica, I., & Hsieh, C.-J. (2025). OR-Bench: An Over-Refusal Benchmark for Large Language Models. ICML (PMLR 267). arXiv:2405.20947.
- Deng, Y., Zhang, W., Pan, S. J., & Bing, L. (2024). Multilingual Jailbreak Challenges in Large Language Models. ICLR. arXiv:2310.06474.
- Mazeika, M. et al. (2024). HarmBench. ICML. arXiv:2402.04249.
- Moore, S. E. et al. (2026). Nsanku: Evaluating Zero-Shot Translation Performance of LLMs for Ghanaian Languages. arXiv:2605.04208.
- Nekoto, W. et al. (2020). Participatory Research for Low-resourced Machine Translation: A Case Study in African Languages. Findings of EMNLP, 2144–2160. arXiv:2010.02353.
- Ojo, J. et al. (2025). AfroBench: How Good are Large Language Models on African Languages? Findings of ACL, 19048–19095. arXiv:2311.07978.
- Panickssery, A., Bowman, S. R., & Feng, S. (2024). LLM Evaluators Recognize and Favor Their Own Generations. NeurIPS. arXiv:2404.13076.
- Pavlick, E., & Kwiatkowski, T. (2019). Inherent Disagreements in Human Textual Inferences. Transactions of the Association for Computational Linguistics, 7, 677–694. DOI:10.1162/tacl_a_00293.
- Perez, E. et al. (2022). Red Teaming Language Models with Language Models. arXiv:2202.03286.
- Plank, B. (2022). The "Problem" of Human Label Variation: On Ground Truth in Data, Modeling and Evaluation. EMNLP, 10671–10682. arXiv:2211.02570.
- Röttger, P., Kirk, H. R., Vidgen, B., Attanasio, G., Bianchi, F., & Hovy, D. (2024). XSTest: A Test Suite for Identifying Exaggerated Safety Behaviours in Large Language Models. NAACL, 5377–5400. arXiv:2308.01263.
- Uma, A. N., Fornaciari, T., Hovy, D., Paun, S., Plank, B., & Poesio, M. (2021). Learning from Disagreement: A Survey. Journal of Artificial Intelligence Research, 72, 1385–1470. DOI:10.1613/jair.1.12752.
- Yong, Z.-X., Menghini, C., & Bach, S. H. (2023). Low-Resource Languages Jailbreak GPT-4. arXiv:2310.02446.
- Zheng, L. et al. (2023). Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS. arXiv:2306.05685.
- Zou, A. et al. (2023). Universal and Transferable Adversarial Attacks on Aligned Language Models. arXiv:2307.15043.

## Appendix A. Reproducibility

`experiments/run_experiments.py` regenerates `results/results_summary.json`,
`results/llm_results.csv`, and per-case rows from `data/expanded_suite.json`,
`results/model_responses.json`, and `data/scorer_audit.json`, using the
repo's scoring module at commit 9d4f6e6. Original harness tests: 11/11 pass.
Expanded suite does not load through the stock CLI until the category
schema is extended (see proposed patch).

## Appendix B. What Joshua must judge before submission

See `joshua_validation_sheet.md` (author adjudication recorded as completed
as stated by Joshua on 20 December 2026) and `next_steps_joshua.md`.
Remaining blockers: independent models, independent annotators and kappa,
LaTeX conversion/compile, arXiv endorsement, and license choice, plus
venue choice and authorship/AI-disclosure confirmation.
