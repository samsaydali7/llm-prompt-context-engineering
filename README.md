# prompt-lab

The main topic here is **prompting & context engineering** — how you shape
a prompt and structure the context you hand a model changes reliability
and cost, independent of the model itself. This project is intended as a
**prompt cost/efficiency analysis playground**: run the same task through
different prompting techniques and see the token, latency, and reliability
tradeoffs as numbers instead of opinions. See
[REQUIREMENTS.md](REQUIREMENTS.md) and [SPEC.md](SPEC.md) for the full
design, and [docs/index.md](docs/index.md) for what each component does.

## What this measures

The same lesson-generation task, run three ways:

1. **naive** — one free-text prompt, no schema.
2. **structured** — same prompt, response constrained to a `Lesson`
   Pydantic schema, validated, with one retry on failure.
3. **chained** — 4 sequential schema-constrained calls (outline → dialogue
   → quiz → self-check), each call's output feeding the next.

Every run logs the same 5 numbers regardless of variant — **input tokens,
output tokens, wall-clock latency, schema-validation pass/fail, and
whether a retry happened** — to `results.jsonl`, then `report.py`
aggregates them into a per-variant comparison table. See
[docs/flows.md](docs/flows.md) for exactly what each variant's call
sequence looks like.

**Examples, briefly:** further down, [Results](#results--real-run-12-samplesvariant-10-topics--2-repeats-llama323b)
has a real 12-run-per-variant comparison table, and
[Example: one topic through all 3 variants](#example-one-topic-through-all-3-variants)
walks the same `"ordering food"` topic through all three variants side by
side — a free-text blob, a validated `Lesson` object, and a 4-step chain —
plus a written takeaway on what the numbers actually mean.

**What to expect, roughly, on a small local model (`llama3.2:3b`):**
structured output costs only ~30% more tokens/latency than naive and buys
close to 100% schema validity with few or no retries — cheap insurance.
Chaining costs far more (~9x the input tokens, ~1.7x the latency) for a
reliability benefit — cross-step consistency — that schema validation
alone doesn't actually prove happened; the self-check step can itself be
confidently wrong. Exact numbers will vary by model and topic, which is
the point of running it yourself rather than trusting these figures.

## Prerequisites

- **Python 3.9+** (the project targets 3.11 in SPEC.md, but the code only
  uses features available since 3.9, so an older system Python works fine).
- **[Ollama](https://ollama.com)** installed and running locally, with a
  model pulled. Default is `llama3.2:3b` (small, low-RAM):
  ```bash
  ollama pull llama3.2:3b
  ```
  Check it's actually running before you set up anything else:
  ```bash
  curl http://localhost:11434/api/tags
  ```
- No API key, no cloud account, no database — everything runs locally.
  (An Anthropic API key is only relevant to the optional stretch goal in
  [SPEC.md](SPEC.md#6-tech-stack) — not needed to run this project.)

## Setup

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Install this project and its dependencies
pip install -e .

# 3. Copy the env file — defaults already point at local Ollama
cp .env.example .env
```

`.env` holds two settings you can override if you use a different model or
a non-default Ollama host:

```
OLLAMA_HOST=http://localhost:11434
PROMPT_LAB_MODEL=llama3.2:3b
```

## Running the 3 variants

Each variant can be run alone (against one topic) or as part of the full
experiment. All calls run strictly sequentially — one Ollama call at a
time, never in parallel — so only one local model is ever resident in RAM
(see [docs/prompt_lab/client.md](docs/prompt_lab/client.md)).

**One topic, one variant at a time** — useful for a quick check of each
mode individually:

```bash
prompt-lab run --topic "ordering food" --level A2 --variant naive
prompt-lab run --topic "ordering food" --level A2 --variant structured
prompt-lab run --topic "ordering food" --level A2 --variant chained
```

**One topic, all 3 variants** — the naive/structured/chained comparison
for a single topic:

```bash
prompt-lab run --topic "ordering food" --level A2
```

**The full experiment** — 10 topics x 3 variants (~30+ calls; expect this
to take a few minutes since every call runs one after another):

```bash
prompt-lab run --all
```

`--level` accepts any CEFR level, `A1`–`C1`. Run `prompt-lab run --help`
for the full option list.

## Checking the results

Every run — from any of the commands above — appends one JSON line to
`results/results.jsonl`. Nothing is overwritten between runs, so results
accumulate across sessions.

**Comparison table across everything logged so far:**

```bash
python report.py
```

This prints avg input/output tokens, avg latency, schema-validity %, and
retry count per variant — see [docs/report.md](docs/report.md) for exactly
what each column means and what values to expect.

**Inspecting raw output for one run** (e.g. to eyeball a lesson or debug a
schema failure):

```bash
python3 -c "
import json
with open('results/results.jsonl') as f:
    rows = [json.loads(l) for l in f]
print(rows[-1]['raw_output'])   # last row logged
"
```

**Starting over** — delete the results file; the next run recreates it:

```bash
rm -f results/results.jsonl
```

## Results — real run, 12 samples/variant (10 topics + 2 repeats), `llama3.2:3b`

```
variant    | runs | avg_input_tokens | avg_output_tokens | avg_latency_s | schema_validity_pct | retries
-----------+------+------------------+-------------------+---------------+---------------------+--------
naive      | 12   | 62.8             | 505.3             | 19.51         | n/a                 | 0
structured | 12   | 81.8             | 665.1             | 25.13         | 100.0               | 0
chained    | 12   | 724.1            | 799.5             | 33.84         | 100.0               | 0
```

## Example: one topic through all 3 variants

Topic: `"ordering food"`, level `A2`.

**The model is held constant below — only the prompting technique
changes.** All three variants call the same local model (`llama3.2:3b` by
default, via Ollama). This project isn't comparing models against each
other; it's answering "given one fixed model, which of these three ways of
prompting it should I use for this kind of task?" — a question about
prompt engineering, not model choice. If you swap `PROMPT_LAB_MODEL` for a
different one, re-run all three variants on it before comparing numbers —
a naive-on-model-A vs. chained-on-model-B comparison isn't measuring what
this project measures.

The exact prompt text sent to the model for each variant lives right in
the code — `PROMPT` in [prompt_lab/variants/naive.py](prompt_lab/variants/naive.py),
`PROMPT` in [prompt_lab/variants/structured.py](prompt_lab/variants/structured.py),
and the 4 per-step prompts in
[prompt_lab/variants/chained.py](prompt_lab/variants/chained.py) — with
the reasoning behind each documented alongside in
[docs/prompt_lab/variants/](docs/prompt_lab/variants/). If you point this
project at a different model, those prompt templates are the first thing
worth re-tuning: a larger model may need much less hand-holding to hit
the schema on the first try, a smaller one may need more explicit
instructions or examples in the prompt itself.

### Naive

Free text — has to be eyeballed for whether it even has vocab/dialogue/quiz:

```
**Lesson: Ordering Food**

**Vocabulary:**
1. **Menu** - a list of food options available in a restaurant
2. **Beverage** - a drink, such as water, juice, or tea
...

**Dialogue:**
Sarah: "I'd like to order, please."
Waiter: "What can I get for you tonight?"
...

**Quiz:**
1. What is a list of food options available in a restaurant called?
a) Menu  b) Table  c) Price
Answer: a) Menu
...

**Practice Exercise:**
Imagine you are sitting at a table in a restaurant...
```

Readable, but there's a bonus unrequested "Practice Exercise" section, headings are markdown bold text rather than a fixed field, and nothing here is guaranteed to be the same shape next time you run it — `lesson.vocab` isn't a thing you can do against this output.

### Structured

Same prompt, `format=Lesson.model_json_schema()`. Validated against `Lesson` on the first try (0 retries needed, across all 12 runs):

```json
{
  "title": "Ordering Food",
  "vocab": [
    {"word": "menu", "translation": "menu", "example": "Look at the menu."},
    {"word": "tea", "translation": "tea", "example": "I'll have a cup of tea."},
    {"word": "tip", "translation": "tip", "example": "Can I leave a tip?"}
  ],
  "dialogue": [
    {"speaker": "Waiter", "text": "Welcome to our restaurant. Can I take your order?"},
    {"speaker": "Customer", "text": "Yes, I'll have the burger and fries."}
  ],
  "quiz": [
    {"question": "What do you call the list of food options?", "options": ["menu", "bill", "tip"], "answer": "menu"}
  ]
}
```

(abridged — full response has 10 vocab words, 9 dialogue turns, 5 quiz questions.) `lesson.vocab[0].word` works, every time.

### Chained

4 sequential calls (outline → dialogue → quiz → self-check), each schema-constrained. Final assembled `Lesson`:

```json
{
  "title": "Ordering Food",
  "vocab": [
    {"word": "salad", "translation": "a mixture of vegetables...", "example": "I'd like a side salad with my burger."},
    {"word": "soup", "translation": "a liquid food...", "example": "Can I get a bowl of tomato soup, please?"},
    {"word": "chips", "translation": "thin slices of fried potato...", "example": "I'll have a bag of crispy chips."},
    {"word": "milkshake", "translation": "a sweet drink...", "example": "Would you like to try our strawberry milkshake?"},
    {"word": "bill", "translation": "the total cost...", "example": "Here's the bill, that'll be £15 please."}
  ],
  "quiz": [
    {"question": "What is a common side dish in a meal?", "options": ["chips", "milkshake", "salad", "bill"], "answer": "salad"},
    {"question": "A popular snack food made from fried potato slices", "options": ["salad", "soup", "chips", "milkshake"], "answer": "chips"},
    {"question": "A sweet drink made from milk and ice cream", "options": ["soup", "milkshake", "bill", "salad"], "answer": "milkshake"},
    {"question": "The total cost of a meal, usually found on a piece of paper", "options": ["chips", "milkshake", "salad", "bill"], "answer": "bill"}
  ]
}
```

Self-check step's verdict (logged, not enforced): *"All quiz questions remain within the specified vocabulary list, ensuring that the quiz only tests knowledge of the provided words."*

That verdict is actually wrong — the quiz only covers 4 of the 5 vocab words; `"soup"` never gets quizzed. The self-check rubber-stamped it anyway. More on why that matters below.

### Takeaway

**Structure is close to a free lunch; decomposition is not.** Structured output cost ~30% more input tokens and ~30% more latency than naive (82 vs. 63 tokens, 25s vs. 20s) and bought 100% machine-parseable validity with zero retries needed, across all 12 runs — that's a trade worth making almost by default. Chaining is a different story: ~9x the input tokens and ~1.7x the latency of naive, for a benefit — cross-step consistency between the vocab list and the quiz — that the numbers alone don't actually prove happened. In this run the self-check step *said* the quiz stayed grounded in the vocab, but it was wrong: one of five words was silently dropped. Schema-valid JSON only guarantees *shape*; it says nothing about *correctness*, and a self-check call is itself just another LLM call that can be confidently wrong. The real lesson isn't "chaining is better" — it's that chaining moves the reliability problem from parsing (which schemas solve well) to semantic grounding (which they don't solve at all, and which you still have to verify some other way — a stronger self-check model, a rule-based check, or manual review).
