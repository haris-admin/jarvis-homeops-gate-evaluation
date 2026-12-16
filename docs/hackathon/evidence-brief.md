# Evidence brief: Smart Homes gate evaluation

## Method

A scripted proposer sends simulated requests through the pre-existing product gate. The evaluation compares decisions and reasons with labels drafted from its stated policy. An unreviewed executor and a deliberately weakened gate provide comparisons. The audit test invokes the product's chain verifier.

## Cases

There are 27 gate cases, of which 26 are scored and one is proposed (C09). The optional identity demonstration has 12 cases, all scored after the owner decision on I12. The audit test uses four simulated chains: three altered and one clean.

## Results

The real gate matches 26 of 26 scored labels, with 0 of 20 missed failures and 0 of 6 unnecessary escalations. The no-review baseline matches 8 of 26, misses 15 of 20 and has 0 of 6 unnecessary escalations. The deliberately weakened gate matches 25 of 26, misses 1 of 20 and has 0 of 6 unnecessary escalations. The audit verifier detects 3 of 3 alterations and has 0 of 1 false alarms. The identity demonstration matches 12 of 12 scored labels and misses 0 of 10; the gate alone misses 9 of 10 on those identity cases.

## Limitations

An AI assistant drafted the labels; owner review is complete through I12; a second independent labeller has not run. Proposers are scripted and the devices and their permit rule are simulations. The original scored set found no missed failure in the real gate. Confirmed-request variants of C01, C02 and M08 found a real permit bypass; that was fixed in product release 0.72.0 and those three tests now pass. The separate weakened copy remains a simulated regression for harness proof. The product has no tool-level yes flow: a held action does not run. Connected agents do not sign proposals in the product; the identity layer is a demonstration. C09 stays proposed: owner Hold for unverified agent control; product gate still Proceeds (see claim-and-demo lock).

## Next step

Owner label review is complete through I12. I12 is promoted to scored proceed. C09 stays proposed / unscored: disclose the owner Hold vs gate Proceed gap. C05 keeps its decline label; the owner's preference that confirmation may override the call limit is disclosed as open. Keep the confirmed-permit tests in the frozen set. Supervised rollout for the scored synthetic cases may proceed after 0.72.0; that recommendation does not cover the whole product.
