# llm-cost-sheet

Independent demo, not affiliated with Jobgether (cliente não diz).

A small Python script that turns a scenario file (users, messages per day, prompt size, retrieved chunks, prices) into a monthly cost for an LLM assistant. It shows which part of each message costs the most and what happens if you change one setting.

I wrote it after reading an AI Solutions Architect posting that asks for the ability to "estimate, monitor, and optimize cloud infrastructure and LLM costs". The posting does not give user numbers, so the example file uses invented ones.

## Run it

Python 3.10 or newer, standard library only.

```
PYTHONPATH=src python3 -m llm_cost_sheet examples/frontline-assistant.json
```

To run the tests:

```
pip install pytest
python -m pytest -q
```

Copy `examples/frontline-assistant.json`, change the numbers to yours, and run it again. Put real prices from your provider's price page in the file. The ones in the example are made up.

## What it prints

Using the example file (invented numbers: 200,000 users, 40% active, 3 messages a day, 8 retrieved chunks of 400 tokens):

- about 7.2 million messages a month
- about USD 155,700 a month
- retrieved context is 44% of the cost, output 24%, history 21%, system prompt 10%
- halving the retrieved chunks saves 22%; raising the prompt cache hit rate from 80% to 95% saves 5%

In this example, trimming retrieval beats tuning the cache, because the cached system prompt is already a small part of the bill. With other numbers the order can change, so run your own.

## What was tested

- 11 offline tests (pytest) run in CI: a hand-computed total, the cache discount, output priced apart from input, shares adding up to 1, rejection of bad input (rate above 1, cached price above normal price, unknown field, missing file), and the command-line output.
- One test checks the claim above: in the example file, retrieved context is the largest input part.

## What was not tested

- The prices and traffic are invented. Nothing was compared with a real bill.
- The model has one flat input price per token. It ignores tiered pricing, batch discounts, cache write fees, tool-call tokens, retries and embedding costs.
- Conversation history is one fixed number, not a growing one.
- Only Python 3.12 in CI and 3.15 on my machine. No Windows run.
