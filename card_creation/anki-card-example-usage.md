# Worked drafts

Use the [card standard](../CARD_STANDARD.md) to decide which examples serve a real need. These independent examples share a file for offline checks. The quadrant fixes the sign, the table supports one comparison, and the Python indentation survives HTML rendering.

```json
{
  "deckName": "AI Staging",
  "cards": [
    {
      "type": "Basic",
      "front": "Given \\(\\sin\\theta=3/5\\) and \\(90^\\circ &lt; \\theta &lt; 180^\\circ\\), find \\(\\cos\\theta\\).",
      "back": "\\(-\\frac45\\). The Pythagorean identity gives \\(\\cos^2\\theta=16/25\\). Cosine is negative in quadrant II.",
      "tags": ["trigonometry"]
    },
    {
      "type": "Basic",
      "front": "In a simple scheduling model, what separates a ready process from a running process?",
      "back": "Only the running process is executing on a CPU.<table style=\"margin:auto;max-width:100%;border-collapse:collapse;text-align:center\"><tr><th style=\"padding:0.5em\">State</th><th style=\"padding:0.5em\">CPU use</th></tr><tr><td style=\"padding:0.5em\">Ready</td><td style=\"padding:0.5em\">Awaiting dispatch</td></tr><tr><td style=\"padding:0.5em\">Running</td><td style=\"padding:0.5em\">Executing</td></tr></table>",
      "tags": ["scheduling"]
    },
    {
      "type": "Basic",
      "front": "Write a Python function square(x) that returns the square of an integer using multiplication.",
      "back": "<pre style=\"white-space:pre-wrap;font-family:monospace\"><code>def square(x):\n    return x * x</code></pre>",
      "tags": ["python"]
    }
  ]
}
```

## A graph that explains cancellation

For a learner who treats all areas as positive, ask for the integral of `f(t) = t − 1` from 0 to 2. Answer **zero**. The triangles on either side of the crossing at 1 have equal area and opposite signs.

<img src="signed-area.svg" alt="On [0,2], the line f(t) = t − 1 crosses at 1. The left triangle contributes −½ and the right contributes +½." width="320" style="max-width:100%;height:auto">

This is a back illustration for human review. The CLI rejects media. Keep the image with the draft for a separately authorized media-capable workflow. Check labels, scale and contrast on the actual devices.

## Another useful distinction

A process **blocked** on a synchronous disk read is waiting for I/O. A process that merely issued an asynchronous read may still be running. State the blocking condition if it determines the answer.

See [accumulation.json](accumulation.json) for worked calculus drafts and the [root commands](../README.md) for offline validation.
