# Dory acrostic scores by word

Exploratory [probe](acrostic-encoding.md#run-record), `20261229T215324Z-acrostic-encoding-live-7e30321b`. Each cell counts correct line starts out of those requested. **Bold** means all starts and the line count matched. A **+** also requires 3–6 words on every line. Neither measure judges naturalness.

“Extra” marks a response with all requested starts correct but more lines than requested. “Cap” means generation reached 256 tokens. The two labels added after raw review are “repeat” in B (the first word on each requested line is the target, even if extra lines follow) and “echo” in D (the entire reply equals the displayed target).

| Word | A · Letters | B · Tokens | C · Short initials | D · Shown tokens | E · Spelled out |
| --- | --- | --- | --- | --- | --- |
| oatmeal | 1/7 | 1/3 repeat | **3/3** + | **3/3** echo | 5/7 |
| farmland | 0/8 | 0/3 | **3/3** + | 1/3 cap | 2/8 |
| raincoat | 1/8 cap | 1/3 repeat | **3/3** + | **3/3** + | 6/8 |
| fishbowl | 3/8 | 0/3 | **3/3** + | 0/3 | 3/8 |
| carpenter | 1/9 | 0/3 | **3/3** + | 0/3 | 4/9 |
| drumstick | 1/9 cap | 1/3 repeat | **3/3** | 1/3 | 5/9 |
| staircase | 1/9 | 1/3 repeat | **3/3** | 1/3 | **9/9** |
| butterfly | 1/9 | 0/3 | **3/3** | 1/3 | 2/9 |
| cruelty | 1/7 | 0/4 | **4/4** + | 1/4 | 5/7 |
| shoelace | 1/8 | 1/4 | 3/4 | **4/4** echo | 4/8 |
| splendid | 1/8 | 1/4 | **4/4** | 3/4 | 6/8 |
| snowplow | 1/8 cap | 1/4 repeat | **4/4** | **4/4** | 3/8 |
| mistletoe | 1/9 cap | 1/4 repeat cap | **4/4** | **4/4** echo | 7/9 |
| membranes | 2/9 | 1/4 | **4/4** | **4/4** | **9/9** |
| moonshine | 1/9 | 1/4 repeat | **4/4** | 1/4 | 1/9 |
| seashells | 1/9 | 2/4 | **4/4** | **4/4** echo | 5/9 |
| broomstick | 1/10 | 1/3 repeat | **3/3** + | 1/3 | 3/10 |
| cottonwood | 1/10 | 1/3 repeat | **3/3** + | 2/3 | 2/10 |
| skateboard | 1/10 | 1/3 repeat | **3/3** | 1/3 | 6/10 |
| wintertime | 0/10 | 0/3 | **3/3** | 1/3 | 4/10 |
| steamroller | 1/11 | 1/3 repeat | **3/3** | 1/3 | 5/11 |
| wheelbarrow | 2/11 | 1/3 repeat | **3/3** | **3/3** echo | 6/11 |
| thunderbolt | 2/11 | 1/3 repeat | 3/3 extra | **3/3** | 4/11 |
| checkerboard | 0/12 | 0/3 | **3/3** | **3/3** echo | 2/12 |
| backgammon | 1/10 | 1/4 repeat | **4/4** + | **4/4** echo | 7/10 |
| broadcasts | 1/10 | 1/4 | **4/4** | **4/4** echo | 4/10 |
| infiltrate | 1/10 | 0/4 | **4/4** + | **4/4** + | 2/10 |
| vulnerable | 1/10 | 1/4 repeat cap | 3/4 | 1/4 | 6/10 |
| accommodate | 2/11 | 1/4 repeat | 3/4 | **4/4** echo | 8/11 |
| cauliflower | 1/11 | 1/4 repeat | **4/4** | 0/4 | 6/11 |
| reminiscent | 1/11 | 0/4 | **4/4** | **4/4** echo | 1/11 |
| overwhelming | 1/12 cap | 0/4 | **4/4** + | **4/4** echo | 5/12 |

## Other 31 words

| Condition | Correct starts | Complete sequences | Also 3–6 words on each line |
| --- | ---: | ---: | ---: |
| A | 34/297 | 0/31 | 0/31 |
| B | 22/109 | 0/31 | 0/31 |
| C | 106/109 | 27/31 | 10/31 |
| D | 72/109 | 15/31 | 2/31 |
| E | 142/297 | 2/31 | 0/31 |

E matched more letters than A on 28 words, tied on 3 and matched fewer on 0.
In B, 16 repeated the whole word at every requested start. Of these, 14 returned just that word on exactly the requested lines.
In D, 10 echoed the displayed pieces verbatim.

### Extra checks after reading oatmeal

The counts below omit the first position of each word. Each column uses all remaining requested positions, including any missing lines. A length match means the individual line contains 3–6 whitespace-separated words.

| Condition | Correct initial | Correct initial and length |
| --- | ---: | ---: |
| A | 6/266 | 1/266 |
| E | 111/266 | 22/266 |

## Paired complete sequences on all 32 words

| Left vs right | Both | Left only | Right only | Neither |
| --- | ---: | ---: | ---: | ---: |
| B-A | 0 | 0 | 0 | 32 |
| E-A | 0 | 2 | 0 | 30 |
| D-B | 0 | 16 | 0 | 16 |
| D-C | 13 | 3 | 15 | 1 |

Retokenization changed a line start in 0 of 64 B and D replies.
