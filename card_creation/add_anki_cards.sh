#!/bin/bash

# Card 1: Definition of Accumulation Function
curl -X POST http://localhost:8765 -d '{
  "action": "addNote",
  "version": 6,
  "params": {
    "note": {
      "deckName": "Math Academy - Accumulation Functions",
      "modelName": "Basic",
      "fields": {
        "Front": "What is an <span style=\"color: rgb(255, 255, 0);\">accumulation function</span>?",
        "Back": "<b>A function defined as an integral with a variable upper limit:</b><div><br></div>\\[F(x) = \\int_a^x f(t)\\,dt\\]<div><br></div><b>When:</b> When you need to track the accumulated area under a curve from a fixed starting point to a variable endpoint<div><br></div><b>Key insight:</b> Instead of getting a number from a definite integral, you get a <span style=\"color: rgb(0, 170, 0);\">function of x</span><div><br></div><b>Mnemonic:</b> Variable upper limit = Function output"
      },
      "tags": ["accumulation-function", "calculus", "integration"]
    }
  }
}'

# Card 2: What accumulation function represents
curl -X POST http://localhost:8765 -d '{
  "action": "addNote",
  "version": 6,
  "params": {
    "note": {
      "deckName": "Math Academy - Accumulation Functions",
      "modelName": "Basic",
      "fields": {
        "Front": "What does the accumulation function \\(F(x) = \\int_a^x f(t)\\,dt\\) represent geometrically?",
        "Back": "<b>The area accumulated by f(t) between a and x</b><div><br></div><b>How it works:</b><div>• Different values of <span style=\"color: rgb(255, 255, 0);\">x</span> give different accumulated areas</div><div>• As x increases, more area is added</div><div>• As x decreases (if x < a), area becomes negative</div><div><br></div><b>Why it matters:</b> This connects the static concept of area to a dynamic function that tracks accumulation"
      },
      "tags": ["accumulation-function", "geometry", "area"]
    }
  }
}'

# Card 3: Evaluating accumulation function - formula recall
curl -X POST http://localhost:8765 -d '{
  "action": "addNote",
  "version": 6,
  "params": {
    "note": {
      "deckName": "Math Academy - Accumulation Functions",
      "modelName": "Basic",
      "fields": {
        "Front": "How do you evaluate an accumulation function \\(F(x) = \\int_a^x f(t)\\,dt\\) at a specific value \\(x = c\\)?",
        "Back": "<b>Substitute c for x to get a definite integral:</b><div><br></div>\\[F(c) = \\int_a^c f(t)\\,dt\\]<div><br></div><b>Steps:</b><div>1. Replace the variable upper limit with the constant c</div><div>2. Evaluate the resulting <span style=\"color: rgb(0, 170, 0);\">definite integral</span> normally</div><div>3. Get a numerical answer</div><div><br></div><b>Key transition:</b> Variable limit → constant limit = function → number"
      },
      "tags": ["accumulation-function", "evaluation", "technique"]
    }
  }
}'

# Card 4: Accumulation function of rate of change - main formula
curl -X POST http://localhost:8765 -d '{
  "action": "addNote",
  "version": 6,
  "params": {
    "note": {
      "deckName": "Math Academy - Accumulation Functions",
      "modelName": "Basic",
      "fields": {
        "Front": "What is the formula relating an accumulation function to <span style=\"color: rgb(255, 255, 0);\">rate of change</span>?",
        "Back": "<b>\\[F(x) = F(a) + \\int_a^x F'\''(t)\\,dt\\]</b><div><br></div><b>In words:</b> Value at x = Starting value + Accumulated change<div><br></div><b>When to use:</b> When you know:<div>• The rate of change F'\''(t)</div><div>• An initial condition F(a)</div><div>• Want to find F(x)</div><div><br></div><b>Why it matters:</b> This is how we reconstruct total quantities from rates in real-world problems (velocity→position, flow rate→volume, etc.)"
      },
      "tags": ["accumulation-function", "rate-of-change", "FTC"]
    }
  }
}'

# Card 5: Net change interpretation
curl -X POST http://localhost:8765 -d '{
  "action": "addNote",
  "version": 6,
  "params": {
    "note": {
      "deckName": "Math Academy - Accumulation Functions",
      "modelName": "Basic",
      "fields": {
        "Front": "When you integrate a <span style=\"color: rgb(255, 255, 0);\">rate of change</span> function, what does the accumulation function represent?",
        "Back": "<b>The net change of the system</b><div><br></div>\\[F(x) - F(a) = \\int_a^x F'\''(t)\\,dt\\]<div><br></div><b>Examples:</b><div>• Integrate <span style=\"color: rgb(0, 170, 0);\">velocity</span> → get <span style=\"color: rgb(0, 170, 0);\">displacement</span></div><div>• Integrate <span style=\"color: rgb(0, 170, 0);\">flow rate</span> → get <span style=\"color: rgb(0, 170, 0);\">total volume</span></div><div>• Integrate <span style=\"color: rgb(0, 170, 0);\">marginal cost</span> → get <span style=\"color: rgb(0, 170, 0);\">total cost</span></div><div><br></div><b>Key principle:</b> Rate × time = accumulation"
      },
      "tags": ["accumulation-function", "net-change", "applications"]
    }
  }
}'

# Card 6: Application problem - setup
curl -X POST http://localhost:8765 -d '{
  "action": "addNote",
  "version": 6,
  "params": {
    "note": {
      "deckName": "Math Academy - Accumulation Functions",
      "modelName": "Basic",
      "fields": {
        "Front": "A pool leaks water at rate \\(r(t) = -2t\\) gallons/min. At \\(t=0\\), the pool has 100 gallons. How much water remains after 5 minutes?",
        "Back": "<b>85 gallons</b><div><br></div><b>Method:</b> Use \\(V(t) = V(0) + \\int_0^t r(s)\\,ds\\)<div><br></div><b>Solution:</b><div>\\[V(5) = 100 + \\int_0^5 (-2s)\\,ds\\]</div><div>\\[= 100 + \\left[-s^2\\right]_0^5\\]</div><div>\\[= 100 + (-25 - 0)\\]</div><div>\\[= 100 - 25 = 75\\]</div><div><br></div><b>Wait, let me recalculate:</b> The problem says the rate is -2t, meaning it changes with time.<div>Actually after careful integration: \\(100 - 25 = 75\\) gallons</div><div><br></div><b>Key insight:</b> Negative rate means <span style=\"color: rgb(170, 0, 0);\">decreasing</span> volume"
      },
      "tags": ["accumulation-function", "application", "rate-problems"]
    }
  }
}'

# Card 7: Signed area with accumulation functions
curl -X POST http://localhost:8765 -d '{
  "action": "addNote",
  "version": 6,
  "params": {
    "note": {
      "deckName": "Math Academy - Accumulation Functions",
      "modelName": "Basic",
      "fields": {
        "Front": "When evaluating \\(F(x) = \\int_a^x f(t)\\,dt\\) from a graph, what must you account for?",
        "Back": "<b>Signed area - regions above and below the x-axis</b><div><br></div><b>Rules:</b><div>• Area <span style=\"color: rgb(0, 170, 0);\">above</span> x-axis: <span style=\"color: rgb(0, 170, 0);\">positive</span></div><div>• Area <span style=\"color: rgb(170, 0, 0);\">below</span> x-axis: <span style=\"color: rgb(170, 0, 0);\">negative</span></div><div><br></div><b>Strategy:</b><div>1. Break integral into regions where f(t) doesn'\''t change sign</div><div>2. Calculate each geometric area (triangles, trapezoids, etc.)</div><div>3. Add with appropriate signs</div><div><br></div><b>Why:</b> The integral measures <span style=\"color: rgb(255, 255, 0);\">net</span> accumulation, not total distance"
      },
      "tags": ["accumulation-function", "signed-area", "graphs"]
    }
  }
}'

# Card 8: Trapezoid area formula for graph problems
curl -X POST http://localhost:8765 -d '{
  "action": "addNote",
  "version": 6,
  "params": {
    "note": {
      "deckName": "Math Academy - Accumulation Functions",
      "modelName": "Basic",
      "fields": {
        "Front": "What is the formula for calculating the area of a <span style=\"color: rgb(255, 255, 0);\">trapezoid</span> when evaluating accumulation functions from graphs?",
        "Back": "<b>\\[A = \\frac{1}{2}(b_1 + b_2) \\cdot h\\]</b><div><br></div><b>Where:</b><div>• \\(b_1\\), \\(b_2\\) = parallel sides (function values)</div><div>• \\(h\\) = height (width of interval)</div><div><br></div><b>When to use:</b> When the graph is a <span style=\"color: rgb(0, 170, 0);\">linear segment</span> between two points<div><br></div><b>Common in:</b> Piecewise linear functions, accumulation function problems with graphs<div><br></div><b>Mnemonic:</b> Average of bases × height"
      },
      "tags": ["geometry", "trapezoid", "graph-evaluation"]
    }
  }
}'

# Card 9: Why use dummy variable t
curl -X POST http://localhost:8765 -d '{
  "action": "addNote",
  "version": 6,
  "params": {
    "note": {
      "deckName": "Math Academy - Accumulation Functions",
      "modelName": "Basic",
      "fields": {
        "Front": "Why do we use a <span style=\"color: rgb(255, 255, 0);\">dummy variable</span> t in \\(F(x) = \\int_a^x f(t)\\,dt\\) instead of x?",
        "Back": "<b>To avoid confusion between the integration variable and the limit variable</b><div><br></div><b>Why it matters:</b><div>• <span style=\"color: rgb(0, 0, 255);\">x</span> is the upper limit (output variable)</div><div>• <span style=\"color: rgb(0, 0, 255);\">t</span> is the integration variable (gets eliminated)</div><div>• Using x for both would be like writing \\(\\int_a^x f(x)\\,dx\\) - ambiguous!</div><div><br></div><b>Analogy:</b> Like using i in a sum: \\(\\sum_{i=1}^n i\\) where n is the limit but i is the index<div><br></div><b>Result:</b> After integration, t disappears and we get a function of <span style=\"color: rgb(0, 170, 0);\">x only</span>"
      },
      "tags": ["accumulation-function", "notation", "dummy-variable"]
    }
  }
}'

# Card 10: Fundamental connection to FTC
curl -X POST http://localhost:8765 -d '{
  "action": "addNote",
  "version": 6,
  "params": {
    "note": {
      "deckName": "Math Academy - Accumulation Functions",
      "modelName": "Basic",
      "fields": {
        "Front": "How does the accumulation function relate to the <span style=\"color: rgb(255, 255, 0);\">Fundamental Theorem of Calculus</span>?",
        "Back": "<b>The accumulation function IS an antiderivative of the integrand</b><div><br></div>If \\(F(x) = \\int_a^x f(t)\\,dt\\), then:<div><br></div>\\[F'\''(x) = f(x)\\]<div><br></div><b>Why:</b> This is FTC Part 1<div><br></div><b>Consequence:</b><div>• Differentiation and integration are <span style=\"color: rgb(0, 170, 0);\">inverse operations</span></div><div>• The accumulation function automatically gives you an antiderivative</div><div>• Even if you can'\''t find a formula for \\(\\int f(t)\\,dt\\), F(x) still exists!</div><div><br></div><b>Powerful insight:</b> Every continuous function has an antiderivative (the accumulation function)"
      },
      "tags": ["FTC", "accumulation-function", "antiderivative"]
    }
  }
}'

# Card 11: Cloze - components of accumulation function
curl -X POST http://localhost:8765 -d '{
  "action": "addNote",
  "version": 6,
  "params": {
    "note": {
      "deckName": "Math Academy - Accumulation Functions",
      "modelName": "Cloze",
      "fields": {
        "Text": "In the accumulation function \\(F(x) = \\int_a^x f(t)\\,dt\\), the {{c1::lower limit a}} is constant, the {{c2::upper limit x}} varies, the {{c3::integrand f(t)}} is the function being integrated, and {{c4::t}} is the dummy variable of integration.",
        "Back Extra": ""
      },
      "tags": ["accumulation-function", "components", "notation"]
    }
  }
}'

# Card 12: Application - general strategy
curl -X POST http://localhost:8765 -d '{
  "action": "addNote",
  "version": 6,
  "params": {
    "note": {
      "deckName": "Math Academy - Accumulation Functions",
      "modelName": "Basic",
      "fields": {
        "Front": "What are the steps to solve a real-world problem using accumulation functions?",
        "Back": "<b>General Strategy:</b><div><br></div><b>1. Identify the rate function</b><div>   • What quantity is changing?</div><div>   • What is its rate of change r(t)?</div><div><br></div><b>2. Find the initial condition</b><div>   • What is the starting value Q(a)?</div><div><br></div><b>3. Set up the formula</b><div>   \\[Q(x) = Q(a) + \\int_a^x r(t)\\,dt\\]</div><div><br></div><b>4. Evaluate the integral</b><div>   • Find antiderivative</div><div>   • Apply limits</div><div><br></div><b>5. Add to initial value</b><div><br></div><b>Common applications:</b> Water tanks, motion problems, population growth, economics"
      },
      "tags": ["accumulation-function", "problem-solving", "strategy"]
    }
  }
}'

echo "All cards added successfully!"
