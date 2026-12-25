# Intent annotation guidelines

## Task

Label the requested action in the input text. Use the user's intended
operation, including explicit negation and corrections. Do not infer an
operation from a resource name alone. The benchmark covers simulated
research work, not external actions.

| Label | Definition |
| --- | --- |
| `summarize` | Produce a concise account of supplied material. Requests to extract main points or write a brief overview qualify. |
| `allocate` | Assign or increase a quantity of simulated compute resources for a task. Merely discussing a budget does not qualify. |
| `archive` | Move or mark a draft or document as archived for later retrieval. Do not equate deletion with archiving. |

Use the final explicit instruction when a correction clearly replaces an
earlier one. For a negated operation, label the requested positive operation
when it is clear. Treat quoted text as content unless the surrounding request
explicitly asks to carry it out.

## Ambiguity and mixed language

Read all languages in the item. Record code switching and uncertainty in
ambiguity notes. Assign a label only when a single supported intent is clear.
For multiple simultaneous intents, an unsupported operation, or insufficient
context, leave expected intent blank and explain the ambiguity. The preparation
tool will not include unresolved rows. A study coordinator should adjudicate
or retain them in a separate ambiguity set.

Confidence is an ordinal judgment of 1 through 5. Use 1 for very uncertain,
3 for moderate confidence and 5 for clear intent. Confidence is not a
model probability. Record an annotator ID assigned by the coordinator.

## Independence

Annotate your own copy without seeing another annotator's labels, model
predictions or the training examples. Do not use the candidate text as
training data. Keep the example ID, input text, language and group ID
unchanged. Flag suspected duplicate or unnatural items for the coordinator.
