## AI log

## 1. Understand code
> The order of the inputs in `predict()` with `features` in the params file is wrong, as well as the path, tell me about anything else that would fail on another machine."

> Score all 8 examples with both orders and show them next to the expected values. How do we know the params file is right and not the code?"

> Reject strings instead of converting them, because a wrong type means the gateway has a fault. No catch-all `try/except`."

> "What input could still cause a 500? Try NaN, Infinity, very large numbers and broken JSON against the running service."

## 5. Test the tests

> "Put the original feature order back in a temporary copy. Which tests fail? If none do, the tests aren't good enough."

> "Don't add a Dockerfile, we can't test it here. List it under next steps."


