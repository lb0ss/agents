I wrote a Python program named `leibniz_pi.py` that calculates the first 1,000,000 terms of the Leibniz series:

\[
4 \times \left(1 - \frac{1}{3} + \frac{1}{5} - \frac{1}{7} + \cdots\right)
\]

I used Python’s `decimal` module for better precision, looped through 1,000,000 terms, alternated the sign each term, and multiplied the final sum by 4.

Running the script produced this result:

```text
3.14159165358979323871264338227
```