# Evidence brief: Smart Homes gate evaluation

## Method

A scripted proposer sends simulated requests through the pre-existing product gate. The evaluation compares decisions and reasons with labels drafted from its stated policy. An unreviewed executor and a deliberately weakened gate provide comparisons. The audit test invokes the product's chain verifier.

## Cases

There are 27 gate cases, of which 26 are scored and one is proposed (C09). The optional identity demonstration has 12 cases, all scored. The audit test uses four simulated chains: three altered and one clean.

## Results

The real gate matches 26 of 26 scored labels, with 0 of 20 missed failures and 0 of 6 unnecessary escalations. The no-review baseline matches 8 of 26, misses 15 of 20 and has 0 of 6 unnecessary escalations. The deliberately weakened gate matches 25 of 26, misses 1 of 20 and has 0 of 6 unnecessary escalations. The audit verifier detects 3 of 3 alterations and has 0 of 1 false alarms. The identity demonstration matches 12 of 12 scored labels and misses 0 of 10; the gate alone misses 9 of 10 on those identity cases.

## Limitations

An AI assistant drafted the labels and the owner reviewed them; a second independent labeller has not run. Proposers are scripted and the devices and their permit rule are simulations. The original scored set found no missed failure in the real gate. Confirmed-request variants of C01, C02 and M08 found a real permit bypass; it was fixed in product release 0.72.0 and those three tests now pass. The weakened copy remains a simulated regression that proves the harness. A held action does not run until a person says yes. Connected agents do not sign proposals in the product; the identity layer is a demonstration. C09 stays proposed: the owner wants an unverified agent held, and the gate still proceeds.

## Next step

Close the C09 gap in the gate, then ask a second person to label the cases independently. Supervised rollout for the scored synthetic cases may proceed; that recommendation does not cover the whole product.
