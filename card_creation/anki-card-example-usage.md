# How to Use the Anki Card Creation Prompt

## Quick Start

1. **Copy** the entire `anki-card-prompt.md` content
2. **Paste** it to any AI agent (ChatGPT, Claude, etc.)
3. **Add** your study material at the bottom
4. **Specify** the deck name
5. **Get** high-quality cards in JSON format

---

## Example Usage

### Input to AI Agent:

```
[PASTE ENTIRE anki-card-prompt.md HERE]

---

Material:
Process States in Operating Systems

A process can be in one of four states:
1. Running - being executed by CPU
2. Waiting - paused for I/O (network/disk)
3. Ready - waiting to be scheduled
4. Killed - execution complete or terminated

Process Control Block (PCB):
The kernel represents each process as a PCB containing:
- Status of the process
- Register state
- Process ID
- Memory space and translation

The scheduler maintains a data structure of all PCBs.

Deck Name: Computer Science
```

### Expected Output:

```json
{
  "deckName": "Computer Science",
  "cards": [
    {
      "type": "Cloze",
      "text": "A process goes through four states: {{c1::<span style=\"color: rgb(0, 170, 0);\">Running</span> (executed by CPU)}}, {{c2::<span style=\"color: rgb(255, 255, 0);\">Waiting</span> (paused for I/O)}}, {{c3::<span style=\"color: rgb(0, 0, 255);\">Ready</span> (waiting to be scheduled)}}, and {{c4::<span style=\"color: rgb(170, 0, 0);\">Killed</span> (execution complete)}}"
    },
    {
      "type": "Basic",
      "front": "What happens to a process in the <span style=\"color: rgb(255, 255, 0);\">Waiting</span> state?",
      "back": "<b>Paused while waiting for I/O operations</b><div><br></div><div><b>Examples:</b></div><div>- Network request</div><div>- Disk read/write</div><div>- User input</div><div><br></div><div><b>Note:</b> CPU can schedule other processes while this one waits</div>"
    },
    {
      "type": "Basic",
      "front": "The kernel represents each process as what data structure?",
      "back": "<b>Process Control Block (PCB)</b><div><br></div><div>Contains:</div><div>- Status of process</div><div>- Register state</div><div>- Process ID</div><div>- Memory space and translation</div><div><br></div><div><b>Note:</b> The kernel's scheduler maintains all PCBs in a data structure</div>"
    },
    {
      "type": "Basic",
      "front": "What is the difference between <span style=\"color: rgb(0, 0, 255);\">Ready</span> and <span style=\"color: rgb(0, 170, 0);\">Running</span> process states?",
      "back": "<b>Ready:</b> Process can execute but is waiting to be scheduled by OS<div><br></div><div><b>Running:</b> Process is currently being executed by the CPU</div><div><br></div><div><b>Transition:</b> Scheduler moves process from Ready → Running when CPU is available</div>"
    },
    {
      "type": "Basic",
      "front": "A process is reading from disk. What state is it in?",
      "back": "<b>Waiting state</b><div><br></div><div><b>Why:</b> I/O operations (disk reads) cause the process to pause</div><div><br></div><div>The CPU can schedule other processes while this one waits for the disk operation to complete</div>"
    }
  ]
}
```

---

## What the AI Did Right

✅ **Atomic Cards**: Split concepts into individual cards
- Separated process states from PCB concept
- Created distinction card comparing Ready vs Running

✅ **Added Context**:
- "Why" explanation for Waiting state
- "Note" about scheduler managing PCBs
- "Transition" explaining state changes

✅ **Used Color Coding**:
- Green for Running (active)
- Yellow for Waiting (paused)
- Blue for Ready (intermediate)
- Red for Killed (terminated)

✅ **Multiple Card Types**:
- Cloze for related list (4 states)
- Basic for definitions (PCB)
- Contextual for scenarios (process reading disk)
- Comparison for distinctions (Ready vs Running)

✅ **Application Card**:
- "A process is reading from disk. What state?" tests real-world understanding

✅ **Proper Formatting**:
- Bold answers
- HTML divs for structure
- Color highlights in questions
- Bullet points for lists

---

## Tips for Best Results

### 1. **Provide Rich Material**
The more detail in your source material, the better the cards.

Good:
```
Material: The Pythagorean theorem states a² + b² = c² where a and b are
the legs of a right triangle and c is the hypotenuse. It's used to find
the length of any side when you know the other two.
```

Bad:
```
Material: Pythagorean theorem
```

### 2. **Specify Context**
Tell the AI about your learning goals:

```
Material: [content here]
Deck: Linear Algebra
Context: I'm preparing for a university exam. Focus on computational problems
and when to apply each formula.
```

### 3. **Request Specific Card Types**
```
Material: [content here]

Please create:
- Definition cards for key terms
- Application cards with practice problems
- At least 2 cloze deletion cards for the process steps
```

### 4. **Iterate and Refine**
After getting cards, you can ask:
```
These cards look good but:
- Add more mnemonics for the formulas
- Create application cards for the first 3 concepts
- Split card #5 into 2 atomic cards
```

---

## Common Issues and Fixes

### Issue: Too Many Cards
```
"This created 50 cards from 2 pages of material. That's too many."
```

**Fix:**
Add to prompt: "Create only the most important 10-15 cards covering core concepts."

### Issue: Not Enough Context
```
"The cards are just definitions without examples."
```

**Fix:**
Add to prompt: "Include real-world examples and when/why context for every card."

### Issue: Wrong Difficulty Level
```
"These cards are too basic/advanced for my level."
```

**Fix:**
Add to prompt: "I'm a [beginner/intermediate/advanced] student. Adjust difficulty accordingly."

### Issue: Missing Application Cards
```
"I want more practice problems."
```

**Fix:**
Add to prompt: "For every formula, create an application card with a worked example."

---

## Advanced Usage

### For Textbook Chapters
```
Material: Chapter 5 - Neural Networks [paste entire chapter]
Deck: Machine Learning
Focus: Create cards for:
1. Key definitions (activation functions, backprop, etc.)
2. Formula cards (gradient descent equation)
3. When to use each architecture
4. Common pitfalls and debugging strategies
```

### For Code Documentation
```
Material: [API documentation]
Deck: React Hooks
Create cards that:
- Test when to use each hook (useState vs useEffect vs useRef)
- Include code examples in answers
- Have application cards with real scenarios
```

### For Foreign Language
```
Material: Spanish vocabulary list
Deck: Spanish - Food
Create:
- Front: English word + example sentence
- Back: Spanish word + pronunciation + gender + example usage
- Use images where relevant
```

---

## JSON Import to Anki

Once you have the JSON output, you can:

1. **Use AnkiConnect** to import programmatically
2. **Convert to CSV** and import via Anki's import feature
3. **Manually create** cards by copying front/back

Example Python script to import via AnkiConnect:

```python
import requests
import json

def add_cards(cards_json):
    url = "http://localhost:8765"

    for card in cards_json["cards"]:
        if card["type"] == "Basic":
            payload = {
                "action": "addNote",
                "version": 6,
                "params": {
                    "note": {
                        "deckName": cards_json["deckName"],
                        "modelName": "Basic",
                        "fields": {
                            "Front": card["front"],
                            "Back": card["back"]
                        },
                        "tags": []
                    }
                }
            }
            requests.post(url, json=payload)

# Load JSON from AI output
with open('cards.json', 'r') as f:
    cards = json.load(f)

add_cards(cards)
```

---

## Summary

1. **Copy** `anki-card-prompt.md`
2. **Paste** to AI + your material
3. **Review** generated cards
4. **Refine** if needed
5. **Import** to Anki

You'll get high-quality, contextual cards optimized for retention and understanding!
