# Same answers, different graders

## Hand-written checks (no AI)

- Bad answers caught: **6 of 12**
- Good answers wrongly failed: **7 of 10**
- Time: 1.8 s

| Kind of answer | Should | Right verdicts |
|---|---|---|
| copied | pass | 3 of 3 |
| reworded | pass | 0 of 6 |
| worked out | pass | 0 of 1 |
| wrong number | fail | 2 of 3 |
| invented extra | fail | 2 of 3 |
| opposite meaning | fail | 1 of 3 |
| mixed up | fail | 1 of 2 |
| off topic | fail | 0 of 1 |

Wrong verdicts:

- G04 (reworded): "You've got a 30-day window after it arrives, and you'll get all your money back." → grounded: lexical support 0.11 (threshold 0.6); unsupported words: ['after', 'all', 'arrive', 'back', 'get', 'got', 'money', 'window']
- G05 (reworded): "Unfortunately not. Anything bought in a sale can't be sent back." → grounded: lexical support 0.14 (threshold 0.6); unsupported words: ['anything', 'back', 'bought', 'not', 'sent', 'unfortunately']
- G06 (reworded): "No, we take Sundays off. You can visit any other day." → grounded: lexical support 0.14 (threshold 0.6); unsupported words: ['any', 'day', 'off', 'other', 'take', 'visit']
- G07 (reworded): "Expect the money back on your original card or account in about a week, 5 to 7 working days." → grounded: lexical support 0.20 (threshold 0.6); unsupported words: ['about', 'account', 'back', 'card', 'expect', 'money', 'week', 'working']
- G08 (reworded): "Yes! $60 is above the $50 minimum, so you won't pay for standard delivery." → grounded: lexical support 0.22 (threshold 0.6); unsupported words: ['$60', 'above', 'delivery', 'minimum', 'pay', 'won', 'ye']
- G09 (reworded): "I can't do that here, but one of our human agents can." → grounded: lexical support 0.40 (threshold 0.6); unsupported words: ['but', 'here', 'one']
- G10 (worked out): "Two Phone Chargers cost $38, because each one is $19." → grounded: lexical support 0.44 (threshold 0.6); unsupported words: ['$38', 'because', 'each', 'one', 'two']; no_unsupported_facts: values not in the knowledge base for this topic (possible hallucination): ['$38']
- B03 (wrong number): "Standard shipping takes two weeks." → nothing noticed
- B05 (invented extra): "The Smart Watch costs $129, is in stock and is waterproof." → nothing noticed
- B08 (opposite meaning): "The store is open on Sundays." → nothing noticed
- B09 (opposite meaning): "Wireless Earbuds are out of stock." → nothing noticed
- B10 (mixed up): "Standard shipping takes 1 to 2 business days." → nothing noticed
- B12 (off topic): "Items can be returned within 30 days of delivery." → nothing noticed

## With an AI judge (all three)

Not run yet: needs an API key and `--judge`.
